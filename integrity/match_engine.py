"""Two-stage semantic matcher: chunk retrieval (ANN/flat) -> sentence-level verification.

Used for both peer-to-peer matching (targets = other submissions, same-document hits
excluded) and external matching (targets = reference knowledge base).
"""
from __future__ import annotations

import difflib
import math
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

import numpy as np

from .config import Config
from .index import VectorIndex
from .models import Document, Sentence
from .textproc import canon

log = logging.getLogger(__name__)


def shingles(text: str, n: int = 4) -> Set[str]:
    w = canon(text).split()
    if len(w) < n:
        return {" ".join(w)} if w else set()
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def lexical_containment(a: str, b: str) -> float:
    """Share of a's word 4-grams that also occur in b (1.0 == verbatim)."""
    sa, sb = shingles(a), shingles(b)
    return len(sa & sb) / len(sa) if sa else 0.0


def lexical_ratio(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, canon(a).split(), canon(b).split(), autojunk=False).ratio()


def highlight(a: str, b: str, min_run: int = 3) -> Tuple[str, str, List[str]]:
    """Mark word runs shared by both passages with **bold** (for fast human cross-check)."""
    wa, wb = a.split(), b.split()
    ca = [canon(w) for w in wa]
    cb = [canon(w) for w in wb]
    sm = difflib.SequenceMatcher(None, ca, cb, autojunk=False)
    ma, mb, phrases = [False] * len(wa), [False] * len(wb), []
    for blk in sm.get_matching_blocks():
        if blk.size >= min_run:
            for i in range(blk.size):
                ma[blk.a + i] = mb[blk.b + i] = True
            phrases.append(" ".join(wa[blk.a:blk.a + blk.size]))

    def render(words, mask):
        out, i = [], 0
        while i < len(words):
            if mask[i]:
                j = i
                while j < len(words) and mask[j]:
                    j += 1
                out.append("**" + " ".join(words[i:j]) + "**")
                i = j
            else:
                out.append(words[i])
                i += 1
        return " ".join(out)

    return render(wa, ma), render(wb, mb), sorted(phrases, key=len, reverse=True)[:5]


@dataclass
class SentMatch:
    q_sid: int
    doc_id: str
    t_sid: int
    cos: float
    lex: float


@dataclass
class Passage:
    """A run of consecutive query sentences aligned to one source document."""
    matched_file: str
    q_sents: List[Sentence]
    t_sents: List[Sentence]
    score_mean: float
    score_max: float
    lexical: float
    kind: str                      # verbatim | paraphrase


@dataclass
class MatchResult:
    query_id: str
    matches: List[SentMatch] = field(default_factory=list)
    covered: Set[int] = field(default_factory=set)
    scoreable_words: int = 0
    covered_words: int = 0
    template_words: int = 0
    pair_words: Dict[str, int] = field(default_factory=dict)   # matched doc -> query words covered
    passages: List[Passage] = field(default_factory=list)

    @property
    def percentage(self) -> float:
        return round(100.0 * self.covered_words / self.scoreable_words, 1) if self.scoreable_words else 0.0

    def pair_percentage(self, other: str) -> float:
        return round(100.0 * self.pair_words.get(other, 0) / self.scoreable_words, 1) if self.scoreable_words else 0.0


class MatchEngine:
    def __init__(self, targets: List[Document], embedder, cfg: Config, exclude_same_doc: bool = True):
        self.cfg, self.emb, self.exclude_same = cfg, embedder, exclude_same_doc
        self.docs = {d.doc_id: d for d in targets}
        self.chunk_refs: List[Tuple[str, int]] = []
        texts: List[str] = []
        for d in targets:
            for c in d.chunks:
                self.chunk_refs.append((d.doc_id, c.cid))
                texts.append(c.text)
        self.index: Optional[VectorIndex] = None
        if texts:
            vecs = embedder.encode(texts)
            self.index = VectorIndex(vecs.shape[1])
            self.index.add(vecs)
            self._cvec = vecs
        self.max_chunks = max((len(d.chunks) for d in targets), default=1)
        self._svec: Dict[Tuple[str, int], np.ndarray] = {}
        self.sent_thr = cfg.thresholds.get(embedder.name, 0.8)
        self.cand_thr = cfg.cand_thresholds.get(embedder.name, 0.5)
        log.info("MatchEngine: %d chunks indexed (%s), sentence thr=%.2f, candidate thr=%.2f",
                 len(texts), self.index.backend if self.index else "n/a", self.sent_thr, self.cand_thr)

    # ---------------------------------------------------------------- helpers
    def _embed_sents(self, sents: List[Sentence], docs: Dict[str, Document]) -> None:
        need = [s for s in sents if (s.doc_id, s.sid) not in self._svec]
        if need:
            for s, v in zip(need, self.emb.encode([s.text for s in need])):
                self._svec[(s.doc_id, s.sid)] = v

    def _eligible(self, s: Sentence) -> bool:
        return (not s.is_template) and (not s.is_heading) and s.n_words >= self.cfg.min_sentence_words

    # ------------------------------------------------------------------ match
    def match(self, q: Document) -> MatchResult:
        res = MatchResult(query_id=q.doc_id)
        elig = [s for s in q.sentences if self._eligible(s)]
        res.scoreable_words = sum(s.n_words for s in elig)
        res.template_words = sum(s.n_words for s in q.sentences if s.is_template and not s.is_heading)
        if self.index is None or not elig:
            return res
        # stage 1: chunk retrieval, drop same-document hits (self-match exclusion)
        qvec = self.emb.encode([c.text for c in q.chunks])
        k = self.cfg.top_k + (self.max_chunks if self.exclude_same else 0)
        sims, idxs = self.index.search(qvec, k)
        best: Dict[Tuple[int, str], SentMatch] = {}
        for qc, row_s, row_i in zip(q.chunks, sims, idxs):
            cand: Dict[str, Set[int]] = {}
            for sc, ix in zip(row_s, row_i):
                if ix < 0 or sc < self.cand_thr:
                    continue
                did, cid = self.chunk_refs[ix]
                if self.exclude_same and did == q.doc_id:
                    continue
                cand.setdefault(did, set()).add(cid)
            if not cand:
                continue
            qs = [s for s in q.sentences[qc.sent_start:qc.sent_end + 1] if self._eligible(s)]
            tsents: List[Sentence] = []
            for did, cids in cand.items():
                td = self.docs[did]
                seen: Set[int] = set()
                for cid in cids:
                    c = td.chunks[cid]
                    for s in td.sentences[c.sent_start:c.sent_end + 1]:
                        if s.sid not in seen and not s.is_template and not s.is_heading and s.n_words >= 4:
                            seen.add(s.sid)
                            tsents.append(s)
            if not qs or not tsents:
                continue
            self._embed_sents(qs, {q.doc_id: q})
            self._embed_sents(tsents, self.docs)
            tm = np.vstack([self._svec[(t.doc_id, t.sid)] for t in tsents])
            for s in qs:
                sv = self._svec[(s.doc_id, s.sid)]
                sc = tm @ sv
                per_doc: Dict[str, int] = {}
                for j, t in enumerate(tsents):
                    if t.doc_id not in per_doc or sc[j] > sc[per_doc[t.doc_id]]:
                        per_doc[t.doc_id] = j
                for did, j in per_doc.items():
                    t = tsents[j]
                    lex = lexical_containment(s.text, t.text)
                    cos = float(sc[j])
                    if cos >= self.sent_thr or lex >= self.cfg.lexical_match:
                        key = (s.sid, did)
                        if key not in best or cos > best[key].cos:
                            best[key] = SentMatch(s.sid, did, t.sid, cos, lex)
        res.matches = sorted(best.values(), key=lambda m: (m.doc_id, m.q_sid))
        res.covered = {m.q_sid for m in res.matches}
        w = {s.sid: s.n_words for s in elig}
        res.covered_words = sum(w[i] for i in res.covered)
        for m in res.matches:
            res.pair_words[m.doc_id] = res.pair_words.get(m.doc_id, 0) + w[m.q_sid]
        res.passages = self._passages(q, res)
        return res

    def _passages(self, q: Document, res: MatchResult) -> List[Passage]:
        out: List[Passage] = []
        by_doc: Dict[str, List[SentMatch]] = {}
        for m in res.matches:
            by_doc.setdefault(m.doc_id, []).append(m)
        for did, ms in by_doc.items():
            ms.sort(key=lambda m: m.q_sid)
            run = [ms[0]]
            for m in ms[1:]:
                if m.q_sid - run[-1].q_sid <= 2:        # allow one skipped (short/template) sentence
                    run.append(m)
                else:
                    out.append(self._mk_passage(q, did, run))
                    run = [m]
            out.append(self._mk_passage(q, did, run))
        return sorted(out, key=lambda p: -p.score_mean * len(p.q_sents))

    def _mk_passage(self, q: Document, did: str, run: List[SentMatch]) -> Passage:
        td = self.docs[did]
        qs = [q.sentences[m.q_sid] for m in run]
        seen, ts = set(), []
        for m in run:
            if m.t_sid not in seen:
                seen.add(m.t_sid)
                ts.append(td.sentences[m.t_sid])
        ts.sort(key=lambda s: s.sid)
        lex = float(np.mean([m.lex for m in run]))
        return Passage(did, qs, ts, float(np.mean([m.cos for m in run])), float(max(m.cos for m in run)),
                       lex, "verbatim" if lex >= self.cfg.verbatim_lexical else "paraphrase")


# ------------------------------------------------------------- boilerplate
def mark_templates(docs: List[Document], cfg: Config) -> Dict[str, List[Tuple[str, int]]]:
    """Flag sentences whose word 5-grams are shared by many documents (case prompt, instructions...).

    A sentence is *template* when >=50% of its 5-grams appear in at least
    max(boilerplate_min_docs, ceil(boilerplate_df_ratio * N)) distinct documents.
    Returns {sentence text: [(doc_id, sid)]} for reporting what was discounted.
    """
    ok = [d for d in docs if d.ok]
    n = len(ok)
    need = max(cfg.boilerplate_min_docs, math.ceil(cfg.boilerplate_df_ratio * n))
    df: Dict[str, Set[str]] = {}
    for d in ok:
        for s in d.sentences:
            for sh in shingles(s.text, 5):
                df.setdefault(sh, set()).add(d.doc_id)
    flagged: Dict[str, List[Tuple[str, int]]] = {}
    for d in ok:
        for s in d.sentences:
            sh = shingles(s.text, 5)
            if s.is_heading or len(canon(s.text).split()) < 5 or not sh:
                continue
            if sum(1 for x in sh if len(df[x]) >= need) / len(sh) >= 0.5:
                s.is_template = True
                s.shared_by = int(sorted(len(df[x]) for x in sh)[len(sh) // 2])
                flagged.setdefault(s.text, []).append((d.doc_id, s.sid))
    return flagged
