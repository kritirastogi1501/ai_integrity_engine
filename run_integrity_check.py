#!/usr/bin/env python
"""CLI: python run_integrity_check.py --input_dir ./sample_submissions --output_dir ./reports"""
import argparse
import logging
import sys

from integrity.config import Config
from integrity.pipeline import IntegrityPipeline


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Multimodal submission integrity & plagiarism check")
    ap.add_argument("--input_dir", required=True, help="folder with .pdf/.docx/.mp4 submissions")
    ap.add_argument("--output_dir", required=True, help="where JSON/MD reports are written")
    ap.add_argument("--reference_dir", default="reference_corpus", help="local external-reference corpus (.txt)")
    ap.add_argument("--embedder", default="auto", choices=["auto", "sbert", "glove", "tfidf"])
    ap.add_argument("--asr", default="auto", choices=["auto", "faster-whisper", "whisper", "pocketsphinx"])
    ap.add_argument("--whisper_model", default="tiny", help="tiny|base (Whisper size)")
    ap.add_argument("--ai_detector", default="auto", choices=["auto", "hf", "heuristic"])
    ap.add_argument("--models_dir", default="models")
    ap.add_argument("--chunk_tokens", type=int, default=None)
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    for noisy in ("pdfminer", "pdfplumber", "PIL", "urllib3", "httpx", "filelock"):
        logging.getLogger(noisy).setLevel(logging.ERROR)
    cfg = Config(embedder=a.embedder, asr=a.asr, whisper_model=a.whisper_model, ai_detector=a.ai_detector,
                 reference_dir=a.reference_dir)
    if a.chunk_tokens:
        cfg.chunk_tokens = a.chunk_tokens
    summary = IntegrityPipeline(cfg, models_dir=a.models_dir, reference_dir=a.reference_dir).run(a.input_dir, a.output_dir)
    for r in summary["documents"]:
        print(f"{r['document_id']:<46} {r['status']:<15} peer={r['peer']} ext={r['external']} ai={r['ai']} -> {r['risk']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
