"""Orchestration: extract -> chunk -> template discount -> index -> peer/external/AI -> reports."""
from __future__ import annotations

import logging
import os
import time
from typing import Dict, List, Optional

from . import __version__
from .ai_detect import get_detector
from .asr import ASRUnavailable, get_asr
from .config import Config
from .embedder import get_embedder
from .external import build_external_engine
from .extractors import extract
from .match_engine import MatchEngine, mark_templates
from .models import Document
from .report import write_reports

log = logging.getLogger(__name__)


def _group(doc: Document) -> str:
    return "video" if doc.is_video else "document"


class IntegrityPipeline:
    def __init__(self, cfg: Optional[Config] = None, models_dir: str = "models", reference_dir: Optional[str] = None):
        self.cfg = cfg or Config()
        self.models_dir = models_dir
        self.reference_dir = reference_dir or self.cfg.reference_dir
        self._asr, self._asr_err = None, None

    # lazily load ASR (only if a video is present), cache failure
    def _asr_getter(self):
        if self._asr is None and self._asr_err is None:
            try:
                self._asr = get_asr(self.cfg.asr, self.cfg.whisper_model)
                log.info("ASR backend: %s", self._asr.name)
            except ASRUnavailable as exc:
                self._asr_err = exc
        if self._asr_err:
            raise self._asr_err
        return self._asr

    # ------------------------------------------------------------------ run
    def run(self, input_dir: str, output_dir: str) -> Dict:
        t0 = time.time()
        files = sorted(os.path.join(input_dir, f) for f in os.listdir(input_dir)
                       if os.path.isfile(os.path.join(input_dir, f)) and not f.startswith("."))
        files = [f for f in files if os.path.basename(f) not in ("dataset_manifest.json", "README.md")]
        log.info("Found %d files in %s", len(files), input_dir)
        docs: List[Document] = []
        for f in files:
            d = extract(f, self.cfg, self._asr_getter)
            lvl = logging.INFO if d.status == "OK" else logging.WARNING
            log.log(lvl, "%-42s %-16s %s", d.doc_id, d.status,
                    f"{len(d.sentences)} sentences / {len(d.chunks)} chunks" if d.ok else "; ".join(d.warnings))
            docs.append(d)
        good = [d for d in docs if d.ok]
        if not good:
            log.error("No readable documents - nothing to compare")
        embedder = get_embedder(self.cfg, self.models_dir)
        detector = get_detector(self.cfg)
        templates = mark_templates(docs, self.cfg)
        n_t = sum(len(v) for v in templates.values())
        log.info("Template/boilerplate sentences discounted: %d occurrences (%d distinct)", n_t, len(templates))
        if hasattr(embedder, "fit"):   # corpus-level statistics for the offline embedder
            refs_for_fit = []
            if os.path.isdir(self.reference_dir):
                from .external import load_reference_docs
                refs_for_fit = load_reference_docs(self.reference_dir, self.cfg)
            embedder.fit([s.text for d in good + refs_for_fit for s in d.sentences if not s.is_template and not s.is_heading])
        peer_engine = MatchEngine(good, embedder, self.cfg, exclude_same_doc=True) if good else None
        ext_engine, n_ref = build_external_engine(self.reference_dir, embedder, self.cfg)

        results: Dict[str, Dict] = {}
        for d in docs:
            r: Dict = {"doc": d, "peer": None, "ext": None, "ai": None}
            if d.ok:
                r["peer"] = peer_engine.match(d)
                r["ext"] = ext_engine.match(d) if ext_engine else None
                body = " ".join(s.text for s in d.sentences if not s.is_template)
                r["ai"] = detector.score(body)
            results[d.doc_id] = r

        engine_info = {
            "version": __version__, "embedder": f"{embedder.name} ({getattr(embedder, 'label', '')})",
            "vector_index": peer_engine.index.backend if peer_engine and peer_engine.index else "n/a",
            "asr": self._asr.name if self._asr else ("unavailable" if self._asr_err else "not needed"),
            "ai_detector": detector.name, "reference_documents": n_ref,
            "sentence_threshold": peer_engine.sent_thr if peer_engine else None,
            "candidate_threshold": peer_engine.cand_thr if peer_engine else None,
            "chunk_tokens": self.cfg.chunk_tokens, "chunk_overlap": self.cfg.chunk_overlap,
        }
        summary = write_reports(docs, results, templates, self.cfg, engine_info, output_dir,
                                elapsed=time.time() - t0,
                                ext_docs=ext_engine.docs if ext_engine else None)
        log.info("Done in %.1fs. Reports -> %s", time.time() - t0, output_dir)
        return summary
