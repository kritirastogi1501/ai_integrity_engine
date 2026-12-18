"""Plain data containers shared by all pipeline stages."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Sentence:
    """Smallest addressable unit; carries its own provenance."""
    sid: int                       # index inside the document
    doc_id: str
    text: str
    page: Optional[int] = None     # 1-based page (PDF/DOCX)
    t_start: Optional[float] = None  # seconds (video)
    t_end: Optional[float] = None
    is_template: bool = False      # set by boilerplate detector
    shared_by: int = 0             # number of documents sharing this (template) sentence
    is_heading: bool = False       # title/heading line (no sentence punctuation): never scored

    @property
    def n_words(self) -> int:
        return len(self.text.split())


@dataclass
class Chunk:
    """Retrieval unit (~chunk_tokens words, sentence aligned, overlapping)."""
    cid: int
    doc_id: str
    text: str
    sent_start: int
    sent_end: int                  # inclusive
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    t_start: Optional[float] = None
    t_end: Optional[float] = None

    @property
    def n_words(self) -> int:
        return len(self.text.split())


@dataclass
class Document:
    doc_id: str                    # file name
    path: str
    modality: str                  # pdf | docx | video | text | reference
    status: str = "OK"             # OK | EMPTY | CORRUPT | NO_AUDIO_TRACK | SILENT | NO_SPEECH | NO_TEXT | UNSUPPORTED | ASR_UNAVAILABLE
    warnings: List[str] = field(default_factory=list)
    sentences: List[Sentence] = field(default_factory=list)
    chunks: List[Chunk] = field(default_factory=list)
    n_pages: Optional[int] = None
    duration_s: Optional[float] = None
    meta: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.status == "OK" and bool(self.sentences)

    @property
    def is_video(self) -> bool:
        return self.modality == "video"

    @property
    def n_words(self) -> int:
        return sum(s.n_words for s in self.sentences)


def fmt_ts(sec: Optional[float]) -> str:
    if sec is None:
        return "--:--:--"
    sec = max(0, int(round(sec)))
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def location_of(sents: List[Sentence]) -> dict:
    """Human-verifiable location for a run of sentences."""
    pages = [s.page for s in sents if s.page is not None]
    t0 = [s.t_start for s in sents if s.t_start is not None]
    t1 = [s.t_end for s in sents if s.t_end is not None]
    if t0:
        return {"timestamp": f"{fmt_ts(min(t0))} - {fmt_ts(max(t1))}"}
    if pages:
        return {"page": min(pages) if min(pages) == max(pages) else f"{min(pages)}-{max(pages)}"}
    return {}
