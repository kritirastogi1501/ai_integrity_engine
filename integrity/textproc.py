"""Text cleaning, sentence segmentation and overlapping chunking."""
from __future__ import annotations

import re
import unicodedata
from typing import Iterable, List, Tuple

from .config import Config
from .models import Chunk, Sentence

_ABBREV = {"vs", "e.g", "i.e", "etc", "approx", "fig", "figs", "no", "inc", "ltd", "co", "dr",
           "mr", "mrs", "ms", "st", "u.s", "u.k", "eur", "cf", "al", "est", "avg", "q1", "q2", "q3", "q4"}
_LIGATURES = {"\ufb01": "fi", "\ufb02": "fl", "\ufb00": "ff", "\ufb03": "ffi", "\ufb04": "ffl"}
_QUOTES = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": " - ",
           "\u00a0": " ", "\u2022": " ", "\u00ad": ""}
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def normalize_text(text: str) -> str:
    """Unicode/whitespace normalisation (keeps line structure for reflow)."""
    text = unicodedata.normalize("NFKC", text or "")
    for k, v in {**_LIGATURES, **_QUOTES}.items():
        text = text.replace(k, v)
    text = _CTRL.sub(" ", text)
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)          # de-hyphenate line wraps
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def words_of(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+(?:[.'][a-z0-9]+)*", text.lower())


def canon(text: str) -> str:
    """Canonical lower-case alnum string used for hashing / lexical comparison."""
    return " ".join(words_of(text))


def split_sentences(text: str) -> List[str]:
    """Rule-based sentence splitter: handles abbreviations, decimals, headings."""
    text = normalize_text(text)
    out: List[str] = []
    for para in re.split(r"\n\s*\n", text):
        para = re.sub(r"\s*\n\s*", " ", para).strip()
        if not para:
            continue
        # candidate boundaries: terminal punctuation + whitespace + capital/digit/quote
        pieces, start = [], 0
        for m in re.finditer(r"[.!?]+[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])", para):
            end = m.end()
            before = para[start:m.start() + 1]
            last = re.findall(r"([A-Za-z.]+)\.$", before)
            if last and last[-1].lower().rstrip(".") in _ABBREV:
                continue
            if re.search(r"(?:^|\s)[A-Z]\.$", before):      # initials "J. Smith"
                continue
            if re.fullmatch(r"\(?\d{1,2}[.)]", before.strip()):     # list/section number "1. Market"
                continue
            pieces.append(para[start:end].strip())
            start = end
        tail = para[start:].strip()
        if tail:
            pieces.append(tail)
        out.extend(pieces)
    return [s for s in out if re.search(r"[A-Za-z0-9]", s)]


def split_long(text: str, max_words: int = 45) -> List[str]:
    """Break run-on text (e.g. unpunctuated ASR output) into ~max_words pieces."""
    w = text.split()
    if len(w) <= max_words:
        return [text]
    n = -(-len(w) // max_words)
    size = -(-len(w) // n)
    return [" ".join(w[i:i + size]) for i in range(0, len(w), size)]


def build_chunks(doc_id: str, sents: List[Sentence], cfg: Config) -> List[Chunk]:
    """Sentence-aligned sliding window of ~chunk_tokens words with overlap."""
    chunks: List[Chunk] = []
    n = len(sents)
    if n == 0:
        return chunks
    i = 0
    while i < n:
        j, words = i, 0
        while j < n and (words < cfg.chunk_tokens or j == i):
            words += sents[j].n_words
            j += 1
        chunks.append(_mk_chunk(len(chunks), doc_id, sents, i, j - 1))
        if j >= n:
            break
        # step back to create overlap (>= overlap words, but always advance)
        k, back = j, 0
        while k > i + 1 and back < cfg.chunk_overlap:
            k -= 1
            back += sents[k].n_words
        i = max(k, i + 1)
    # merge a tiny trailing chunk into its predecessor
    if len(chunks) > 1 and chunks[-1].n_words < cfg.min_chunk_tokens:
        last = chunks.pop()
        chunks[-1] = _mk_chunk(chunks[-1].cid, doc_id, sents, chunks[-1].sent_start, last.sent_end)
    return chunks


def _mk_chunk(cid: int, doc_id: str, sents: List[Sentence], a: int, b: int) -> Chunk:
    seg = sents[a:b + 1]
    pages = [s.page for s in seg if s.page is not None]
    t0 = [s.t_start for s in seg if s.t_start is not None]
    t1 = [s.t_end for s in seg if s.t_end is not None]
    return Chunk(cid=cid, doc_id=doc_id, text=" ".join(s.text for s in seg), sent_start=a, sent_end=b,
                 page_start=min(pages) if pages else None, page_end=max(pages) if pages else None,
                 t_start=min(t0) if t0 else None, t_end=max(t1) if t1 else None)


def sentences_from_pages(doc_id: str, pages: Iterable[Tuple[int, str]]) -> List[Sentence]:
    sents: List[Sentence] = []
    for page_no, text in pages:
        for s in split_sentences(text):
            heading = (not re.search(r"[.!?][\"')\]]*$", s.strip())) and len(s.split()) < 12
            sents.append(Sentence(sid=len(sents), doc_id=doc_id, text=s, page=page_no, is_heading=heading))
    return sents


def sentences_from_timed(doc_id: str, segments: List[Tuple[float, float, str]],
                         max_words: int = 40) -> List[Sentence]:
    """Split ASR segments into sentences, interpolating timestamps by character offset."""
    sents: List[Sentence] = []
    for t0, t1, text in segments:
        text = normalize_text(text)
        if not text:
            continue
        parts: List[str] = []
        for s in split_sentences(text):
            parts.extend(split_long(s, max_words))
        total = max(1, sum(len(p) for p in parts))
        acc = 0
        for p in parts:
            a = t0 + (t1 - t0) * acc / total
            acc += len(p)
            b = t0 + (t1 - t0) * acc / total
            sents.append(Sentence(sid=len(sents), doc_id=doc_id, text=p, t_start=a, t_end=b))
    return sents
