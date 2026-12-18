#!/usr/bin/env python
"""Fetch model assets. Every step is optional and failure-tolerant (the pipeline falls back gracefully).

1. GloVe-100 (GitHub release, ~130 MB)  -> models/  : offline embedding fallback
2. all-MiniLM-L6-v2 (Hugging Face)      -> HF cache: primary embedder
3. Whisper tiny (faster-whisper / HF)   -> HF cache: primary ASR
"""
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLOVE_URL = "https://github.com/RaRe-Technologies/gensim-data/releases/download/glove-wiki-gigaword-100/glove-wiki-gigaword-100.gz"


def step(name, fn):
    try:
        fn()
        print(f"[ok]   {name}")
    except Exception as exc:  # noqa: BLE001
        print(f"[skip] {name}: {type(exc).__name__}: {str(exc)[:120]}")


def glove():
    dst = os.path.join(ROOT, "models", "glove-wiki-gigaword-100.gz")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst) or os.path.getsize(dst) < 1_000_000:
        urllib.request.urlretrieve(GLOVE_URL, dst)


def sbert():
    from sentence_transformers import SentenceTransformer
    SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def whisper():
    from faster_whisper import WhisperModel
    WhisperModel("tiny", device="cpu", compute_type="int8")


if __name__ == "__main__":
    step("GloVe-100 offline fallback", glove)
    step("all-MiniLM-L6-v2 (sentence-transformers)", sbert)
    step("Whisper-tiny (faster-whisper)", whisper)
    sys.exit(0)
