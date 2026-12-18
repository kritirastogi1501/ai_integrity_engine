"""Central configuration: thresholds, chunking and model choices."""
from dataclasses import dataclass, field
from typing import Dict


@dataclass
class Config:
    # ---- chunking (tokens ~= whitespace words) ----
    chunk_tokens: int = 120          # target words per chunk (PDF/DOCX)
    chunk_overlap: int = 20          # words of overlap between chunks
    min_chunk_tokens: int = 12       # drop smaller fragments
    # ---- models ----
    embedder: str = "auto"           # auto | sbert | glove | tfidf
    sbert_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    asr: str = "auto"                # auto | faster-whisper | whisper | pocketsphinx
    whisper_model: str = "tiny"
    ai_detector: str = "auto"        # auto | hf | heuristic
    hf_ai_model: str = "openai-community/roberta-base-openai-detector"
    # ---- matching ----
    top_k: int = 5
    boilerplate_df_ratio: float = 0.5   # sentence shared by >= max(min_docs, ratio*N) docs => template
    boilerplate_min_docs: int = 3
    min_overlap_chars: int = 25
    # per-backend cosine thresholds (calibrated, see EVALUATION.md)
    thresholds: Dict[str, float] = field(default_factory=lambda: {
        "sbert": 0.80, "glove": 0.42, "tfidf": 0.45})
    # first-stage (chunk retrieval) cosine cut-off, deliberately lower than the sentence threshold
    cand_thresholds: Dict[str, float] = field(default_factory=lambda: {
        "sbert": 0.45, "glove": 0.25, "tfidf": 0.12})
    min_sentence_words: int = 6
    lexical_match: float = 0.80         # >= this share of shared word 4-grams => verbatim match
    ai_discount: float = 0.5            # AI score is weak evidence: halve it in the combined risk
    # lexical confirmation: a semantic hit is "verbatim" if lexical sim above this
    verbatim_lexical: float = 0.85
    # risk bands on the combined score (0-100)
    risk_high: float = 50.0
    risk_medium: float = 20.0
    reference_dir: str = "reference_corpus"
