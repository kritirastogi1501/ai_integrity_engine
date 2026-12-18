"""AI-generated-text likelihood.

Backends
  hf        : (opt-in) Hugging Face text-classification model, combined with the heuristic by max()
  heuristic : transparent stylometric model (burstiness, lexical diversity, LLM-typical
              phrasing/transitions, absence of first-person/contractions). Reproducible, offline.
The heuristic is *weak evidence* by design; the combined risk score discounts it.
"""
from __future__ import annotations

import logging
import math
import re
from typing import Dict, List

from .textproc import canon, split_sentences

log = logging.getLogger(__name__)

LLM_PHRASES = [
    "it is important to note", "it is worth noting", "in today's", "in the realm of", "delve", "tapestry",
    "multifaceted", "holistic", "leverage", "leveraging", "robust", "seamless", "navigate the", "landscape",
    "pivotal", "paramount", "foster", "underscore", "comprehensive", "synergy", "synergies", "streamline",
    "in conclusion", "overall,", "ultimately,", "by doing so", "a testament to", "plays a crucial role",
    "plays a vital role", "stakeholders", "long-term success", "sustainable growth", "cutting-edge",
    "ever-evolving", "key takeaway", "strategic imperative", "optimize", "enhance", "ensure that",
]
TRANSITIONS = ("moreover", "furthermore", "additionally", "in addition", "consequently", "therefore",
               "thus", "overall", "in conclusion", "ultimately", "however", "similarly", "notably")
FIRST_PERSON = re.compile(r"\b(i|my|me|we|our|us|i'm|i've|we've|we're|let's)\b", re.I)
CONTRACTION = re.compile(r"\b\w+'(s|t|re|ve|ll|d|m)\b", re.I)


def _mattr(words: List[str], window: int = 50) -> float:
    if len(words) < window:
        return len(set(words)) / max(1, len(words))
    vals = [len(set(words[i:i + window])) / window for i in range(0, len(words) - window + 1, 10)]
    return sum(vals) / len(vals)


def heuristic_features(text: str) -> Dict[str, float]:
    sents = split_sentences(text)
    words = canon(text).split()
    lens = [len(s.split()) for s in sents if len(s.split()) >= 3]
    mean = sum(lens) / max(1, len(lens))
    sd = math.sqrt(sum((l - mean) ** 2 for l in lens) / max(1, len(lens)))
    low = text.lower()
    n100 = max(1.0, len(words) / 100.0)
    return {
        "n_words": len(words),
        "burstiness_cv": sd / mean if mean else 0.0,
        "mattr": _mattr(words),
        "llm_phrase_per_100w": sum(low.count(p) for p in LLM_PHRASES) / n100,
        "transition_start_ratio": sum(1 for s in sents if s.lower().lstrip().startswith(TRANSITIONS)) / max(1, len(sents)),
        "first_person_per_100w": len(FIRST_PERSON.findall(text)) / n100,
        "contraction_per_100w": len(CONTRACTION.findall(text)) / n100,
    }


def heuristic_probability(f: Dict[str, float]) -> float:
    """Hand-set logistic model; coefficients documented in README (not trained on private data)."""
    z = -2.6
    z += 0.9 * min(f["llm_phrase_per_100w"], 6.0)                      # LLM-typical vocabulary
    z += 4.0 * min(f["transition_start_ratio"], 0.5)                   # formulaic transitions
    z += 3.0 * max(0.0, 0.50 - f["burstiness_cv"])                     # uniform sentence length
    z += 1.5 * max(0.0, 0.62 - f["mattr"])                             # repetitive vocabulary
    z -= 0.35 * min(f["first_person_per_100w"], 4.0)                   # lived-experience voice
    z -= 0.5 * min(f["contraction_per_100w"], 3.0)
    return 1.0 / (1.0 + math.exp(-z))


class HeuristicDetector:
    name = "heuristic-stylometry"

    def score(self, text: str) -> Dict:
        f = heuristic_features(text)
        if f["n_words"] < 80:
            return {"probability": 0.0, "confidence": "insufficient_text", "detector": self.name, "features": f}
        p = heuristic_probability(f)
        return {"probability": p, "confidence": "low", "detector": self.name,
                "features": {k: round(v, 3) for k, v in f.items()}}


class HFDetector:
    def __init__(self, model: str):
        from transformers import pipeline
        self.pipe = pipeline("text-classification", model=model, truncation=True, max_length=512, device=-1)
        self.name = f"hf:{model}"
        self.fallback = HeuristicDetector()

    def score(self, text: str) -> Dict:
        words = text.split()
        if len(words) < 40:
            return {"probability": 0.0, "confidence": "insufficient_text", "detector": self.name}
        parts = [" ".join(words[i:i + 250]) for i in range(0, len(words), 250)]
        probs = []
        for out in self.pipe(parts):
            lab, sc = str(out["label"]).lower(), float(out["score"])
            ai = sc if lab in ("fake", "ai", "label_1", "machine", "generated") else 1 - sc
            probs.append(ai)
        h = self.fallback.score(text)
        hf_p = sum(probs) / len(probs)
        # The default HF model was trained on GPT-2 output and under-detects modern LLM text, so a
        # document is reported as AI-like if EITHER the classifier or the stylometric model fires.
        return {"probability": max(hf_p, h["probability"]), "confidence": "medium", "detector": self.name + "+heuristic(max)",
                "features": h.get("features"), "hf_probability": round(hf_p, 3),
                "heuristic_probability": round(h["probability"], 3)}


def get_detector(cfg):
    """'auto' = reproducible offline heuristic; 'hf' (opt-in) adds a Hugging Face classifier."""
    if cfg.ai_detector == "hf":
        try:
            return HFDetector(cfg.hf_ai_model)
        except Exception as exc:
            log.warning("HF AI detector unavailable (%s); using heuristic", exc)
    return HeuristicDetector()
