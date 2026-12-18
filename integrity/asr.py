"""Speech-to-text backends with automatic fallback.

Priority (``asr: auto``): faster-whisper -> openai-whisper -> PocketSphinx.
Every backend returns ``[(t_start, t_end, text), ...]`` in seconds.
"""
from __future__ import annotations

import logging
import re
from typing import List, Tuple

log = logging.getLogger(__name__)
Segments = List[Tuple[float, float, str]]


class ASRUnavailable(RuntimeError):
    pass


class FasterWhisperASR:
    name = "faster-whisper"
    max_words = 40

    def __init__(self, size: str = "tiny"):
        from faster_whisper import WhisperModel  # may raise ImportError / network error
        self.model = WhisperModel(size, device="cpu", compute_type="int8")
        self.name = f"faster-whisper-{size}"

    def transcribe(self, wav: str) -> Segments:
        segs, _ = self.model.transcribe(wav, language="en", vad_filter=True, beam_size=1)
        return [(s.start, s.end, s.text.strip()) for s in segs if s.text.strip()]


class OpenAIWhisperASR:
    name = "whisper"
    max_words = 40

    def __init__(self, size: str = "tiny"):
        import whisper  # type: ignore
        self.model = whisper.load_model(size)
        self.name = f"openai-whisper-{size}"

    def transcribe(self, wav: str) -> Segments:
        res = self.model.transcribe(wav, language="en", fp16=False)
        return [(s["start"], s["end"], s["text"].strip()) for s in res["segments"] if s["text"].strip()]


class PocketSphinxASR:
    """Fully offline fallback (acoustic/LM model ships inside the pip wheel).

    Lower accuracy than Whisper and emits no punctuation, so the downstream
    sentence builder chops its output into ~22-word pseudo-sentences.
    """
    name = "pocketsphinx"
    max_words = 22
    _SKIP = {"<s>", "</s>", "<sil>", "[SPEECH]", "[NOISE]"}

    def __init__(self):
        from pocketsphinx import AudioFile  # noqa: F401
        self._AudioFile = AudioFile

    def transcribe(self, wav: str) -> Segments:
        out: Segments = []
        for phrase in self._AudioFile(audio_file=wav):
            words = []
            for w, _p, s, e in phrase.segments(detailed=True):
                if w in self._SKIP or w.startswith("++") or w.startswith("<"):
                    continue
                words.append((re.sub(r"\(\d+\)$", "", w), s / 100.0, e / 100.0))
            if words:
                out.append((words[0][1], words[-1][2], " ".join(w[0] for w in words)))
        return out


def get_asr(kind: str = "auto", whisper_size: str = "tiny"):
    """Return the first working ASR backend, or raise ASRUnavailable."""
    order = {"auto": ["faster-whisper", "whisper", "pocketsphinx"]}.get(kind, [kind])
    errors = []
    for name in order:
        try:
            if name == "faster-whisper":
                return FasterWhisperASR(whisper_size)
            if name == "whisper":
                return OpenAIWhisperASR(whisper_size)
            if name == "pocketsphinx":
                return PocketSphinxASR()
            errors.append(f"{name}: unknown backend")
        except Exception as exc:  # ImportError, download/network failure, etc.
            errors.append(f"{name}: {type(exc).__name__}: {str(exc)[:120]}")
            log.info("ASR backend %s unavailable (%s)", name, exc)
    raise ASRUnavailable("; ".join(errors))
