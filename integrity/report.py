"""Explainable JSON + Markdown audit reports and the batch summary."""
from __future__ import annotations

import csv
import json
import os
from typing import Dict, List, Optional

from .config import Config
from .match_engine import MatchResult, Passage, highlight
from .models import Document, location_of

UNVERIFIABLE = {"EMPTY", "CORRUPT", "NO_AUDIO_TRACK", "SILENT", "NO_SPEECH", "NO_TEXT", "UNSUPPORTED",
                "ASR_UNAVAILABLE"}


def _loc(sents, prefix: str) -> dict:
    loc = location_of(sents)
    out = {}
    if "page" in loc:
        out[f"{prefix}_page"] = loc["page"]
    if "timestamp" in loc:
        out[f"{prefix}_timestamp"] = loc["timestamp"]
    return out


def _passage_dict(p: Passage, query: Document, target: Document, include_hl: bool = True) -> dict:
    qt, tt = " ".join(s.text for s in p.q_sents), " ".join(s.text for s in p.t_sents)
    qh, th, shared = highlight(qt, tt)
    d = {
        "matched_file": p.matched_file,
        "matched_modality": target.modality,
        "match_type": p.kind,
        "similarity_score": round(p.score_mean, 3),
        "max_sentence_similarity": round(p.score_max, 3),
        "lexical_overlap": round(p.lexical, 3),
        "n_sentences": len(p.q_sents),
        "query_passage": qt,
        "matched_passage": tt,
        "query_passage_highlighted": qh,
        "matched_passage_highlighted": th,
        "shared_phrases": shared,
        "location": {**_loc(p.q_sents, "query"), **_loc(p.t_sents, "matched")},
    }
    if target.meta.get("page_is_estimate"):
        d["location"]["note"] = "matched DOCX page is estimated (~450 words/page; no fixed pagination)"
    if query.meta.get("page_is_estimate"):
        d["location"]["note_query"] = "query DOCX page is estimated"
    return d


def risk_level(peer: float, ext: float, ai: float, cfg: Config) -> (str, float):
    """Noisy-OR combination. AI evidence is discounted and can never raise risk above MEDIUM on its own."""
    base = 1 - (1 - peer / 100) * (1 - ext / 100)
    combined = 100 * (1 - (1 - base) * (1 - cfg.ai_discount * ai / 100))
    if peer >= 40 or ext >= 40 or 100 * base >= cfg.risk_high:
        lvl = "HIGH"
    elif peer >= 15 or ext >= 15 or combined >= cfg.risk_medium:
        lvl = "MEDIUM"
    else:
        lvl = "LOW"
    return lvl, round(combined, 1)


def _explain(doc, peer: MatchResult, ext: Optional[MatchResult], ai: dict, risk: str, combined: float,
             docs: Dict[str, Document]) -> str:
    parts = []
    if peer.scoreable_words == 0:
        parts.append("Too little original (non-template) text to compute peer similarity.")
    elif peer.covered_words == 0:
        parts.append("No passages matched any other submission above the similarity threshold.")
    else:
        top = sorted(peer.pair_words.items(), key=lambda kv: -kv[1])[:3]
        desc = ", ".join(f"{f} ({peer.pair_percentage(f)}% of this document; "
                         f"{docs[f].modality.upper()})" for f, _ in top)
        kinds = {p.kind for p in peer.passages}
        parts.append(f"{peer.percentage}% of this document's original text overlaps other submissions - "
                     f"main sources: {desc}. Match types: {', '.join(sorted(kinds))}. "
                     f"Cross-modal overlaps (document <-> video) are listed under 'multimodal_matches'.")
    if ext is not None and ext.covered_words:
        srcs = ", ".join(sorted(ext.pair_words))
        parts.append(f"{ext.percentage}% overlaps the external reference knowledge base ({srcs}).")
    if peer.template_words:
        parts.append(f"{peer.template_words} words of shared template/boilerplate (e.g. the case prompt) "
                     f"were excluded from scoring, so they do not count as copying.")
    if ai.get("confidence") == "insufficient_text":
        parts.append("AI-likelihood not assessed (text too short).")
    else:
        f = ai.get("features") or {}
        ev = []
        if f:
            ev = [f"sentence-length variation {f.get('burstiness_cv')}", f"{f.get('llm_phrase_per_100w')} LLM-typical phrases/100 words",
                  f"{round(100 * f.get('transition_start_ratio', 0))}% sentences open with a stock transition"]
        parts.append(f"AI-generated likelihood {round(100 * ai['probability'], 1)}% "
                     f"({ai['detector']}, confidence: {ai['confidence']}; " + "; ".join(ev) + "). "
                     "This is a probabilistic indicator, not proof.")
    parts.append(f"Overall risk {risk} (combined score {combined}/100).")
    return " ".join(parts)


def _trim(t: str, n: int = 700) -> str:
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " ..."


def _loc_str(loc: dict) -> str:
    q = loc.get("query_page") or loc.get("query_timestamp") or "?"
    m = loc.get("matched_page") or loc.get("matched_timestamp") or "?"
    qk = "p." if "query_page" in loc else "t="
    mk = "p." if "matched_page" in loc else "t="
    return f"query {qk}{q}  <->  source {mk}{m}"


def render_md(rep: dict) -> str:
    sc = rep["scores"]
    L = [f"# Integrity report - `{rep['document_id']}`", "",
         f"**Overall risk: {rep['total_integrity_risk']}**  (combined score {rep.get('combined_score', 'n/a')}/100)  "
         f"| modality: {rep.get('modality')} | status: {rep['status']}", ""]
    if rep["warnings"]:
        L += ["> **Warnings**", *[f"> - {w}" for w in rep["warnings"]], ""]
    if rep["status"] != "OK":
        L += ["This file could not be analysed and is flagged for **manual review**. "
              "All other submissions were processed normally.", ""]
        return "\n".join(L)
    L += ["| Signal | Value |", "|---|---|",
          f"| Internal peer similarity | **{sc['peer_similarity_percentage']}%** |",
          f"| External (reference KB) similarity | **{sc['external_similarity_percentage']}%** |",
          f"| AI-generated probability | **{sc['ai_generated_probability']}%** |", "",
          "## Why", rep["explanations"], ""]

    def cards(title, items, empty):
        out = [f"## {title}"]
        if not items:
            return out + [empty, ""]
        for i, m in enumerate(items, 1):
            out += [f"### {i}. `{m['matched_file']}` - {m['match_type']} (similarity {m['similarity_score']}, "
                    f"lexical overlap {m['lexical_overlap']})",
                    f"*Location:* {_loc_str(m['location'])}" + (f"  \n*Note:* {m['location']['note']}" if 'note' in m['location'] else ""),
                    "", "| This submission | Matching source |", "|---|---|",
                    f"| {_trim(m['query_passage_highlighted']).replace('|', '/')} | {_trim(m['matched_passage_highlighted']).replace('|', '/')} |",
                    "", "**Bold** = words shared by both passages.", ""]
        return out

    L += cards("Peer matches (document <-> document)", rep["peer_matches"], "None.")
    L += cards("Multimodal matches (document <-> video transcript)", rep["multimodal_matches"], "None.")
    L += cards("External reference matches", rep["external_matches"], "None.")
    if rep["template_content_discounted"]["words"]:
        t = rep["template_content_discounted"]
        L += ["## Discounted template / boilerplate",
              f"{t['words']} words ({t['sentences']} sentences) shared by many submissions were ignored. Example:",
              f"> {_trim(t['examples'][0]['text'], 300)}  _(appears in {t['examples'][0]['shared_by_docs']} documents)_", ""]
    L += ["---", f"_Engine: {rep['engine']['embedder']}, index {rep['engine']['vector_index']}, "
                 f"ASR {rep['engine']['asr']}, AI detector {rep['engine']['ai_detector']}_"]
    return "\n".join(L)


def _summary_md(rows: List[dict], matrix_ids: List[str], pair: Dict[str, Dict[str, float]], engine: dict,
                elapsed: float) -> str:
    L = ["# Batch integrity summary", "",
         f"Files processed: **{len(rows)}** | analysed: **{sum(1 for r in rows if r['status'] == 'OK')}** | "
         f"flagged/unreadable: **{sum(1 for r in rows if r['status'] != 'OK')}** | runtime {elapsed:.1f}s", "",
         f"Engine: embedder `{engine['embedder']}`, index `{engine['vector_index']}`, ASR `{engine['asr']}`, "
         f"AI detector `{engine['ai_detector']}`, reference docs {engine['reference_documents']}.", "",
         "| Document | Type | Status | Peer % | External % | AI % | Risk | Top peer source |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        f = lambda v: "-" if v is None else v
        L.append(f"| {r['document_id']} | {r['modality']} | {r['status']} | {f(r['peer'])} | {f(r['external'])} | "
                 f"{f(r['ai'])} | **{r['risk']}** | {r['top_source'] or '-'} |")
    L += ["", "## Pairwise overlap matrix", "Cell = % of the **row** document's original text matched in the **column** document.", ""]
    short = {d: f"D{i + 1}" for i, d in enumerate(matrix_ids)}
    L += ["| Doc | " + " | ".join(short[d] for d in matrix_ids) + " |", "|---|" + "---|" * len(matrix_ids)]
    for a in matrix_ids:
        L.append(f"| {short[a]} `{a}` | " + " | ".join("" if a == b else (str(pair[a].get(b)) if pair[a].get(b) else ".")
                                                   for b in matrix_ids) + " |")
    return "\n".join(L) + "\n"


def write_reports(docs: List[Document], results: Dict[str, Dict], templates, cfg: Config, engine_info: dict,
                  output_dir: str, elapsed: float, ext_docs: Optional[Dict[str, Document]] = None) -> dict:
    os.makedirs(output_dir, exist_ok=True)
    by_id = {d.doc_id: d for d in docs}
    ext_docs = ext_docs or {}
    rows, pair, reports = [], {d.doc_id: {} for d in docs}, {}
    for d in docs:
        r = results[d.doc_id]
        rep = {"document_id": d.doc_id, "modality": d.modality, "status": d.status, "warnings": d.warnings}
        if not d.ok:
            rep.update(total_integrity_risk="UNVERIFIABLE", combined_score=None,
                       scores={"peer_similarity_percentage": None, "external_similarity_percentage": None,
                               "ai_generated_probability": None},
                       peer_matches=[], multimodal_matches=[], external_matches=[],
                       explanations=f"File not analysed ({d.status}): " + "; ".join(d.warnings) +
                       ". Flagged for manual review; the rest of the batch was unaffected.")
        else:
            peer, ext, ai = r["peer"], r["ext"], r["ai"]
            ai_pct = round(100 * ai["probability"], 1)
            ext_pct = ext.percentage if ext else 0.0
            risk, comb = risk_level(peer.percentage, ext_pct, ai_pct, cfg)
            group = "video" if d.is_video else "document"
            pm, mm = [], []
            for p in peer.passages:
                t = by_id[p.matched_file]
                (mm if ("video" if t.is_video else "document") != group else pm).append(_passage_dict(p, d, t))
            em = [_passage_dict(p, d, ext_docs[p.matched_file]) for p in (ext.passages if ext else [])]
            for k in peer.pair_words:
                pair[d.doc_id][k] = peer.pair_percentage(k)
            tmpl = [{"text": s.text, "shared_by_docs": s.shared_by} for s in d.sentences if s.is_template]
            rep.update(total_integrity_risk=risk, combined_score=comb,
                       scores={"peer_similarity_percentage": peer.percentage,
                               "external_similarity_percentage": ext_pct,
                               "ai_generated_probability": ai_pct},
                       peer_matches=pm, multimodal_matches=mm, external_matches=em,
                       peer_similarity_by_source={k: peer.pair_percentage(k) for k in sorted(peer.pair_words)},
                       ai_evidence=ai,
                       template_content_discounted={"words": peer.template_words, "sentences": len(tmpl),
                                                    "examples": tmpl[:3]},
                       meta={**d.meta, "n_pages": d.n_pages, "duration_s": d.duration_s,
                             "n_sentences": len(d.sentences), "n_chunks": len(d.chunks)})
            rep["explanations"] = _explain(d, peer, ext, ai, risk, comb, by_id)
        rep["explanations"] = rep.pop("explanations")
        rep["engine"] = engine_info
        reports[d.doc_id] = rep
        stem = os.path.splitext(d.doc_id)[0] + "_" + (d.modality if d.modality != "video" else "mp4")
        with open(os.path.join(output_dir, stem + ".json"), "w", encoding="utf-8") as fh:
            json.dump(rep, fh, indent=2, ensure_ascii=False)
        with open(os.path.join(output_dir, stem + ".md"), "w", encoding="utf-8") as fh:
            fh.write(render_md(rep))
        sc = rep["scores"]
        top = max(pair[d.doc_id].items(), key=lambda kv: kv[1])[0] if pair[d.doc_id] else None
        rows.append({"document_id": d.doc_id, "modality": d.modality, "status": d.status,
                     "peer": sc["peer_similarity_percentage"], "external": sc["external_similarity_percentage"],
                     "ai": sc["ai_generated_probability"], "risk": rep["total_integrity_risk"], "top_source": top})
    matrix_ids = [d.doc_id for d in docs if d.ok]
    with open(os.path.join(output_dir, "summary_matrix.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["document"] + matrix_ids)
        for a in matrix_ids:
            w.writerow([a] + [0.0 if a == b else pair[a].get(b, 0.0) for b in matrix_ids])
    summary = {"engine": engine_info, "elapsed_s": round(elapsed, 1), "documents": rows,
               "pairwise_overlap_percent": {a: pair[a] for a in matrix_ids}}
    with open(os.path.join(output_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    with open(os.path.join(output_dir, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write(_summary_md(rows, matrix_ids, pair, engine_info, elapsed))
    summary["reports"] = reports
    return summary
