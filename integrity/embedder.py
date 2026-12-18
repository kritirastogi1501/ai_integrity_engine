"""Embedding backends. All return L2-normalised float32 vectors (cosine == dot product).

auto -> sbert (all-MiniLM-L6-v2) -> glove (SIF-weighted average word vectors) -> tfidf (hashing)
"""
from __future__ import annotations

import gzip
import hashlib
import logging
import os
import re
from typing import List

import numpy as np

log = logging.getLogger(__name__)
_TOK = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")


def _l2(x: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return (x / np.maximum(n, 1e-9)).astype(np.float32)


class SBertEmbedder:
    name = "sbert"

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name, device="cpu")
        self.dim = self.model.get_sentence_embedding_dimension()
        self.label = model_name.split("/")[-1]

    def encode(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), np.float32)
        return np.asarray(self.model.encode(texts, batch_size=64, normalize_embeddings=True,
                                            show_progress_bar=False), dtype=np.float32)


_STOP = set("""a an the and or but if of to in on at by for with from as is are was were be been being it its this that these
those we our us you your they their he she his her i my not no do does did have has had will would should could can may might
than then so such also into over under about between across per each both more most less very which who whom whose what when
where how why there here any all some one two three""".split())


def _stem(w: str) -> str:
    for suf in ("ingly", "ing", "edly", "ed", "ly", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


class GloveEmbedder:
    """Offline fallback: hybrid of SIF-weighted GloVe average and hashed stemmed content words.

    dense part : Arora et al. (2017) SIF mean of GloVe vectors, frequency taken from GloVe's
                 frequency-ordered vocabulary; mean and top principal components are removed
                 (fitted on the corpus via ``fit``; vocabulary-level default otherwise).
    lexical part: hashed stems of non-stop-words and numbers (anchors identical figures/entities).
    Output = sqrt(a)*dense (+) sqrt(1-a)*lexical, unit length, so cosine == a*cos_dense + (1-a)*cos_lex.
    """
    name = "glove"
    LEX_DIM = 2048

    def __init__(self, path: str, max_vocab: int = 60000, a: float = 1e-3, alpha: float = 0.65, n_pc: int = 3):
        if not os.path.exists(path):
            raise FileNotFoundError(f"GloVe file not found: {path} (run scripts/download_models.py)")
        words, vecs = [], []
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            next(fh)  # gensim header line "N dim"
            for i, line in enumerate(fh):
                if i >= max_vocab:
                    break
                parts = line.rstrip().split(" ")
                words.append(parts[0])
                vecs.append(np.asarray(parts[1:], dtype=np.float32))
        self.vocab = {w: i for i, w in enumerate(words)}
        self.vecs = np.vstack(vecs)
        self.dense_dim = self.vecs.shape[1]
        self.dim = self.dense_dim + self.LEX_DIM
        h = np.log(len(words)) + 0.577
        prob = 1.0 / ((np.arange(len(words)) + 1.0) * h)           # Zipf estimate
        self.weight = (a / (a + prob)).astype(np.float32)
        self.label = f"{os.path.basename(path)}+lex(alpha={alpha})"
        self.alpha, self.n_pc = alpha, n_pc
        self._oov_scale = float(np.linalg.norm(self.vecs[:2000], axis=1).mean())
        # default (unfitted) common component: 1st PC of SIF-weighted vocabulary sample
        sample = self.vecs[:20000] * self.weight[:20000, None]
        _, _, vt = np.linalg.svd(sample - sample.mean(0), full_matrices=False)
        self.mu, self.pcs = np.zeros(self.dense_dim, np.float32), vt[:1].astype(np.float32)

    def fit(self, texts: List[str]) -> None:
        """Estimate mean + top principal components on the actual corpus (call once per run)."""
        if len(texts) < 20:
            return
        raw = self._raw(texts)
        self.mu = raw.mean(0)
        _, _, vt = np.linalg.svd(raw - self.mu, full_matrices=False)
        self.pcs = vt[: self.n_pc].astype(np.float32)

    def _vec(self, tok: str):
        i = self.vocab.get(tok)
        if i is not None:
            return self.vecs[i], float(self.weight[i])
        seed = int.from_bytes(hashlib.md5(tok.encode()).digest()[:4], "little")
        v = np.random.RandomState(seed).randn(self.dense_dim).astype(np.float32)
        return v / np.linalg.norm(v) * self._oov_scale, 0.9

    def _raw(self, texts) -> np.ndarray:
        rows = []
        for t in texts:
            toks = _TOK.findall(t.lower())
            if not toks:
                rows.append(np.zeros(self.dense_dim, np.float32))
                continue
            acc = np.zeros(self.dense_dim, np.float32)
            for tk in toks:
                v, w = self._vec(tk)
                acc += w * v
            rows.append(acc / len(toks))
        return np.vstack(rows)

    def _lex(self, texts) -> np.ndarray:
        m = np.zeros((len(texts), self.LEX_DIM), np.float32)
        for r, t in enumerate(texts):
            for tk in _TOK.findall(t.lower()):
                if tk in _STOP:
                    continue
                m[r, int.from_bytes(hashlib.md5(_stem(tk).encode()).digest()[:4], "little") % self.LEX_DIM] += 1.0
        m = np.log1p(m)
        return _l2(m)

    def encode(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), np.float32)
        x = self._raw(texts) - self.mu
        x = x - (x @ self.pcs.T) @ self.pcs        # remove common components
        dense = _l2(x)
        return np.hstack([np.sqrt(self.alpha) * dense, np.sqrt(1 - self.alpha) * self._lex(texts)]).astype(np.float32)


class TfidfHashEmbedder:
    """Zero-dependency lexical fallback (hashed word 1-2 grams + char 4-grams, sublinear tf)."""
    name = "tfidf"

    def __init__(self, dim: int = 4096):
        from sklearn.feature_extraction.text import HashingVectorizer
        self.dim = dim
        self.label = f"hashing-{dim}"
        self.w = HashingVectorizer(n_features=dim // 2, ngram_range=(1, 2), alternate_sign=False,
                                   norm=None, stop_words="english")
        self.c = HashingVectorizer(n_features=dim // 2, analyzer="char_wb", ngram_range=(4, 4),
                                   alternate_sign=False, norm=None)

    def encode(self, texts: List[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), np.float32)
        from scipy.sparse import hstack
        m = hstack([self.w.transform(texts), self.c.transform(texts)]).tocsr()
        m.data = 1 + np.log(m.data)
        return _l2(m.toarray())


def get_embedder(cfg, models_dir: str = "models"):
    order = {"auto": ["sbert", "glove", "tfidf"]}.get(cfg.embedder, [cfg.embedder])
    errs = []
    for name in order:
        try:
            if name == "sbert":
                return SBertEmbedder(cfg.sbert_model)
            if name == "glove":
                return GloveEmbedder(os.path.join(models_dir, "glove-wiki-gigaword-100.gz"))
            if name == "tfidf":
                return TfidfHashEmbedder()
        except Exception as exc:
            errs.append(f"{name}: {type(exc).__name__}: {str(exc)[:100]}")
            log.warning("Embedder '%s' unavailable (%s) - trying next fallback", name, exc)
    raise RuntimeError("No embedding backend available: " + "; ".join(errs))
