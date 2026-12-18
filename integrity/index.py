"""Vector index: FAISS flat inner-product (exact) with a NumPy fallback."""
from __future__ import annotations

import numpy as np

try:
    import faiss  # type: ignore
except Exception:  # pragma: no cover
    faiss = None


class VectorIndex:
    """Exact cosine search (vectors are L2-normalised so inner product == cosine)."""

    def __init__(self, dim: int):
        self.dim = dim
        self._faiss = faiss.IndexFlatIP(dim) if faiss is not None else None
        self._mat = np.zeros((0, dim), np.float32)
        self.backend = "faiss-flat-ip" if faiss is not None else "numpy-dot"

    def add(self, vecs: np.ndarray) -> None:
        vecs = np.ascontiguousarray(vecs, dtype=np.float32)
        if self._faiss is not None:
            self._faiss.add(vecs)
        else:
            self._mat = np.vstack([self._mat, vecs])

    @property
    def ntotal(self) -> int:
        return self._faiss.ntotal if self._faiss is not None else len(self._mat)

    def search(self, q: np.ndarray, k: int):
        k = max(1, min(k, self.ntotal))
        q = np.ascontiguousarray(q, dtype=np.float32)
        if self._faiss is not None:
            return self._faiss.search(q, k)
        sims = q @ self._mat.T
        idx = np.argsort(-sims, axis=1)[:, :k]
        return np.take_along_axis(sims, idx, 1), idx
