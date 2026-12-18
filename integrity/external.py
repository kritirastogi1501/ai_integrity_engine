"""External / web-reference similarity.

Offline default: a local reference knowledge base (``reference_corpus/*.txt``) searched with the same
two-stage engine as peer matching. ``SearchAPISource`` documents how a live search API (e.g. Brave,
SerpAPI, Bing) plugs in: query with the document's most distinctive sentences, fetch the snippets as
reference Documents and pass them to MatchEngine. It is intentionally disabled (no network/keys).
"""
from __future__ import annotations

import glob
import logging
import os
from typing import List

from .config import Config
from .extractors import extract
from .match_engine import MatchEngine
from .models import Document

log = logging.getLogger(__name__)


def load_reference_docs(ref_dir: str, cfg: Config) -> List[Document]:
    docs = []
    for p in sorted(glob.glob(os.path.join(ref_dir, "*.txt")) + glob.glob(os.path.join(ref_dir, "*.md"))):
        d = extract(p, cfg, asr_getter=lambda: None, modality_override="reference")
        if d.ok:
            docs.append(d)
        else:
            log.warning("Reference file skipped: %s %s", p, d.warnings)
    return docs


def build_external_engine(ref_dir: str, embedder, cfg: Config):
    refs = load_reference_docs(ref_dir, cfg) if os.path.isdir(ref_dir) else []
    if not refs:
        log.warning("No reference corpus at '%s': external similarity will be 0%% (unavailable)", ref_dir)
        return None, 0
    return MatchEngine(refs, embedder, cfg, exclude_same_doc=False), len(refs)


class SearchAPISource:  # pragma: no cover - documented extension point
    """Sketch: replace LocalReference with live web search (rate-limited, cached, fallback to local KB)."""

    def __init__(self, api_key: str | None = None):
        self.enabled = bool(api_key)

    def fetch_references(self, doc: Document) -> List[Document]:
        return []
