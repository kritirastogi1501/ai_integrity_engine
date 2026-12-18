"""Format-specific text extraction. Never raises: failures become Document.status."""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import tempfile
import wave
from collections import Counter
from typing import Dict, List, Optional, Tuple

import numpy as np

from .asr import ASRUnavailable
from .config import Config
from .models import Document
from .textproc import (build_chunks, normalize_text, sentences_from_pages, sentences_from_timed)

log = logging.getLogger(__name__)

PDF_EXT, DOCX_EXT = {".pdf"}, {".docx"}
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4a", ".mp3", ".wav"}
TEXT_EXT = {".txt", ".md"}
SUPPORTED = PDF_EXT | DOCX_EXT | VIDEO_EXT | TEXT_EXT


# --------------------------------------------------------------------------- PDF
def _rows(words: List[dict], tol: float = 3.0) -> List[List[dict]]:
    rows: List[List[dict]] = []
    for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        if rows and abs(rows[-1][0]["top"] - w["top"]) <= tol:
            rows[-1].append(w)
        else:
            rows.append([w])
    return [sorted(r, key=lambda w: w["x0"]) for r in rows]


def _row_text(row: List[dict]) -> str:
    return " ".join(w["text"] for w in row)


def _find_gutter(words: List[dict], width: float) -> Optional[Tuple[float, float, float]]:
    """Detect a two-column region. Returns (gutter_x0, gutter_x1, y_start) or None.

    Scans downwards from the top of the page for the earliest row from which a vertical whitespace
    band (>= 6pt, nothing straddling it) separates two substantial groups of words. Everything above
    ``y_start`` (title, prompt, abstract) is full width and is emitted in normal row order.
    """
    if len(words) < 60:
        return None
    x0 = np.array([w["x0"] for w in words]); x1 = np.array([w["x1"] for w in words])
    top = np.array([w["top"] for w in words])
    xs = np.arange(0.30 * width, 0.70 * width, 2.0)
    for yt in sorted({round(float(t)) for t in top}):
        m = top >= yt - 1
        n = int(m.sum())
        if n < max(40, 0.25 * len(words)):
            break
        a, b = x0[m][:, None], x1[m][:, None]
        straddle = ((a < xs) & (b > xs)).sum(0)
        left, right = (b <= xs).sum(0), (a >= xs).sum(0)
        ok = (straddle <= int(0.005 * n)) & (left >= 0.2 * n) & (right >= 0.2 * n)
        if not ok.any():
            continue
        idx = np.flatnonzero(ok)
        runs, st, pv = [], idx[0], idx[0]
        for i in idx[1:]:
            if i != pv + 1:
                runs.append((st, pv)); st = i
            pv = i
        runs.append((st, pv))
        st, en = max(runs, key=lambda r: r[1] - r[0])
        if xs[en] - xs[st] >= 6:
            return float(xs[st]), float(xs[en]), float(yt)
    return None


def _is_heading_row(row: List[dict], med: float) -> bool:
    bold = all("bold" in str(w.get("fontname", "")).lower() for w in row)
    big = min(w.get("size", med) for w in row) > 1.12 * med
    return (bold or big) and len(row) <= 14


def _body_text(words: List[dict], width: float) -> str:
    """Reading-order text for the page body: column aware, headings and paragraphs separated."""
    if not words:
        return ""
    med = float(np.median([w.get("size", 10.0) for w in words]))
    gutter = _find_gutter(words, width)
    lines: List[Tuple[float, str, bool]] = []           # (top, text, is_heading)
    mk = lambda r: (r[0]["top"], _row_text(r), _is_heading_row(r, med))
    if gutter is None:
        lines = [mk(r) for r in _rows(words)]
    else:
        mid = (gutter[0] + gutter[1]) / 2
        y_start = gutter[2]
        left_blk: List[Tuple[float, str, bool]] = []
        right_blk: List[Tuple[float, str, bool]] = []

        def flush():
            lines.extend(left_blk)
            lines.extend(right_blk)
            left_blk.clear()
            right_blk.clear()

        for r in _rows(words):
            l = [w for w in r if w["x1"] <= mid]
            rt = [w for w in r if w["x0"] >= mid]
            straddles = any(w["x0"] < mid < w["x1"] for w in r) or r[0]["top"] < y_start - 1
            if straddles:                        # full-width row (above the columns): emit in row order
                flush()
                lines.append(mk(r))
                continue
            if l:
                left_blk.append(mk(l))
            if rt:
                right_blk.append(mk(rt))
        flush()
    if not lines:
        return ""
    gaps = [b[0] - a[0] for a, b in zip(lines, lines[1:]) if b[0] > a[0]]
    base = float(np.median(gaps)) if gaps else 12.0
    out = [lines[0][1]]
    for a_, b_ in zip(lines, lines[1:]):
        gap = b_[0] - a_[0]
        sep = "\n\n" if (gap > 1.7 * base or a_[2] or b_[2]) else "\n"
        out.append(sep + b_[1])
    return "".join(out)


_PAGENO = re.compile(r"^\s*(page\s*)?\d+(\s*(of|/)\s*\d+)?\s*$", re.I)


def _norm_line(t: str) -> str:
    return re.sub(r"\d+", "#", re.sub(r"\s+", " ", t.lower())).strip()


def _strip_repeated(pages: List[Dict[str, list]]) -> Tuple[List[str], int]:
    """Drop running headers/footers: margin lines set smaller than body text, page numbers,
    and (for >=2 pages) margin lines that repeat on >=50% of pages."""
    n = len(pages)
    cnt: Counter = Counter()
    for p in pages:
        for ln in set(_norm_line(t) for t, _ in p["head"] + p["foot"]):
            cnt[ln] += 1
    removed, texts = 0, []
    for p in pages:
        keep_h, keep_f = [], []
        for bucket, keep in ((p["head"], keep_h), (p["foot"], keep_f)):
            for t, small in bucket:
                if small or _PAGENO.match(t) or (n >= 2 and cnt[_norm_line(t)] >= max(2, 0.5 * n)):
                    removed += 1
                else:
                    keep.append(t)
        texts.append("\n".join(keep_h + [p["body"]] + keep_f).strip())
    return texts, removed


def extract_pdf(path: str, doc: Document) -> None:
    pages: List[Dict[str, List[str]]] = []
    try:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            doc.n_pages = len(pdf.pages)
            for pg in pdf.pages:
                words = pg.extract_words(keep_blank_chars=False, use_text_flow=False,
                                         extra_attrs=["size", "fontname"])
                H, W = float(pg.height), float(pg.width)
                med = float(np.median([w["size"] for w in words])) if words else 10.0
                head = [w for w in words if w["bottom"] <= H * 0.08]
                foot = [w for w in words if w["top"] >= H * 0.93]
                hid = {id(w) for w in head} | {id(w) for w in foot}
                body = [w for w in words if id(w) not in hid]
                small = lambda r: float(np.median([w["size"] for w in r])) < 0.92 * med
                pages.append({"head": [(_row_text(r), small(r)) for r in _rows(head)],
                              "foot": [(_row_text(r), small(r)) for r in _rows(foot)],
                              "body": _body_text(body, W)})
        doc.meta["extractor"] = "pdfplumber"
    except Exception as exc:
        log.debug("pdfplumber failed for %s: %s", path, exc)
        try:
            from pypdf import PdfReader
            rd = PdfReader(path, strict=False)
            if rd.is_encrypted:
                rd.decrypt("")
            doc.n_pages = len(rd.pages)
            pages = [{"head": [], "foot": [], "body": pg.extract_text() or ""} for pg in rd.pages]
            doc.meta["extractor"] = "pypdf (fallback)"
            doc.warnings.append(f"pdfplumber failed ({type(exc).__name__}); used pypdf fallback")
        except Exception as exc2:
            doc.status = "CORRUPT"
            doc.warnings.append(f"PDF unreadable: {type(exc2).__name__}: {str(exc2)[:100]}")
            return
    texts, removed = _strip_repeated(pages)
    if removed:
        doc.meta["header_footer_lines_removed"] = removed
    page_texts = [(i + 1, normalize_text(t)) for i, t in enumerate(texts)]
    if not any(t for _, t in page_texts):
        doc.status = "NO_TEXT"
        doc.warnings.append("PDF has no extractable text layer (scanned/image-only?); OCR is not enabled")
        return
    doc.sentences = sentences_from_pages(doc.doc_id, page_texts)


# -------------------------------------------------------------------------- DOCX
def extract_docx(path: str, doc: Document) -> None:
    try:
        import docx
        from docx.oxml.ns import qn
        d = docx.Document(path)
    except Exception as exc:
        doc.status = "CORRUPT"
        doc.warnings.append(f"DOCX unreadable: {type(exc).__name__}: {str(exc)[:100]}")
        return
    paras: List[Tuple[int, str]] = []
    page, explicit = 1, False
    body = d.element.body
    for el in body.iterchildren():
        tag = el.tag.split("}")[1]
        if tag == "p":
            if el.findall(".//" + qn("w:pageBreakBefore")) or el.findall(".//" + qn("w:lastRenderedPageBreak")):
                page, explicit = page + 1, True
            text = "".join(t.text or "" for t in el.iter(qn("w:t")))
            paras.append((page, text))
            for br in el.iter(qn("w:br")):
                if br.get(qn("w:type")) == "page":
                    page, explicit = page + 1, True
        elif tag == "tbl":
            for tr in el.iter(qn("w:tr")):
                cells = ["".join(t.text or "" for t in tc.iter(qn("w:t"))) for tc in tr.iter(qn("w:tc"))]
                paras.append((page, " ".join(c for c in cells if c.strip()) + "."))
    if not any(t.strip() for _, t in paras):
        doc.status = "EMPTY"
        doc.warnings.append("DOCX contains no text")
        return
    if not explicit:   # DOCX has no fixed pagination: estimate ~450 words/page
        doc.meta["page_is_estimate"] = True
        acc, newp = 0, []
        for _, t in paras:
            newp.append(1 + acc // 450)
            acc += len(t.split())
        paras = [(p, t) for p, (_, t) in zip(newp, paras)]
    by_page: Dict[int, List[str]] = {}
    for p, t in paras:
        by_page.setdefault(p, []).append(t)
    doc.n_pages = max(by_page)
    doc.sentences = sentences_from_pages(doc.doc_id, [(p, "\n\n".join(ts)) for p, ts in sorted(by_page.items())])
    doc.meta["extractor"] = "python-docx"


# ------------------------------------------------------------------------- VIDEO
def _probe(path: str) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[:150] or "ffprobe failed")
    return json.loads(r.stdout)


def extract_video(path: str, doc: Document, cfg: Config, asr_getter) -> None:
    try:
        info = _probe(path)
    except Exception as exc:
        doc.status = "CORRUPT"
        doc.warnings.append(f"Media unreadable: {str(exc)[:120]}")
        return
    streams = info.get("streams", [])
    try:
        doc.duration_s = float(info.get("format", {}).get("duration") or 0) or None
    except ValueError:
        pass
    if not any(s.get("codec_type") == "audio" for s in streams):
        doc.status = "NO_AUDIO_TRACK"
        doc.warnings.append("Video has no audio stream; nothing to transcribe")
        return
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "a.wav")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "16000",
                            "-f", "wav", wav], capture_output=True, text=True, timeout=600)
        if r.returncode != 0 or not os.path.exists(wav):
            doc.status = "CORRUPT"
            doc.warnings.append(f"Audio extraction failed: {r.stderr.strip()[:120]}")
            return
        with wave.open(wav) as wf:
            pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        if pcm.size == 0 or float(np.abs(pcm).max()) < 0.01 or float(np.sqrt((pcm ** 2).mean())) < 0.001:
            doc.status = "SILENT"
            doc.warnings.append("Audio track is silent (peak < 1% full scale); no speech to transcribe")
            return
        try:
            asr = asr_getter()
        except ASRUnavailable as exc:
            doc.status = "ASR_UNAVAILABLE"
            doc.warnings.append(f"No ASR backend available: {exc}")
            return
        try:
            segs = asr.transcribe(wav)
        except Exception as exc:
            doc.status = "CORRUPT"
            doc.warnings.append(f"ASR failed: {type(exc).__name__}: {str(exc)[:100]}")
            return
        doc.meta["asr_backend"] = asr.name
    if not segs or sum(len(t.split()) for _, _, t in segs) < 3:
        doc.status = "NO_SPEECH"
        doc.warnings.append("Audio present but no intelligible speech was recognised")
        return
    doc.sentences = sentences_from_timed(doc.doc_id, segs, max_words=getattr(asr, "max_words", 40))
    doc.meta["transcript"] = " ".join(s.text for s in doc.sentences)


# -------------------------------------------------------------------- dispatcher
def extract(path: str, cfg: Config, asr_getter, modality_override: Optional[str] = None) -> Document:
    """Extract + sentence-segment + chunk one file. Always returns a Document."""
    name, ext = os.path.basename(path), os.path.splitext(path)[1].lower()
    modality = modality_override or ("pdf" if ext in PDF_EXT else "docx" if ext in DOCX_EXT else
                                     "video" if ext in VIDEO_EXT else "text" if ext in TEXT_EXT else "unknown")
    doc = Document(doc_id=name, path=path, modality=modality)
    try:
        size = os.path.getsize(path)
        doc.meta["size_bytes"] = size
        if size == 0:
            doc.status = "EMPTY"
            doc.warnings.append("File is zero bytes")
        elif modality == "pdf":
            extract_pdf(path, doc)
        elif modality == "docx":
            extract_docx(path, doc)
        elif modality == "video":
            extract_video(path, doc, cfg, asr_getter)
        elif modality in ("text", "reference"):
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                doc.sentences = sentences_from_pages(name, [(1, normalize_text(fh.read()))])
        else:
            doc.status = "UNSUPPORTED"
            doc.warnings.append(f"Unsupported file type '{ext}'")
        if doc.status == "OK" and not doc.sentences:
            doc.status = "EMPTY"
            doc.warnings.append("No text could be extracted")
        if doc.status == "OK":
            doc.chunks = build_chunks(doc.doc_id, doc.sentences, cfg)
    except Exception as exc:  # last-resort guard: one bad file must never kill the batch
        log.exception("Unexpected failure extracting %s", path)
        doc.status = "CORRUPT"
        doc.warnings.append(f"Unexpected extraction error: {type(exc).__name__}: {str(exc)[:100]}")
    return doc
