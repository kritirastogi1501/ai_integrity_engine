import os
import shutil

import pytest

from integrity.config import Config
from integrity.extractors import extract

SAMPLES = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sample_submissions")
CFG = Config()
needs_samples = pytest.mark.skipif(not os.path.isdir(SAMPLES), reason="sample dataset missing")


def test_zero_byte_and_corrupt_files_do_not_raise(tmp_path):
    p = tmp_path / "a.pdf"; p.write_bytes(b"")
    assert extract(str(p), CFG, lambda: None).status == "EMPTY"
    d = tmp_path / "b.docx"; d.write_bytes(b"PK\x03\x04garbage" * 20)
    assert extract(str(d), CFG, lambda: None).status == "CORRUPT"
    q = tmp_path / "c.pdf"; q.write_bytes(b"%PDF-1.4 this is not really a pdf")
    assert extract(str(q), CFG, lambda: None).status in ("CORRUPT", "EMPTY", "NO_TEXT")
    u = tmp_path / "x.xyz"; u.write_text("hi")
    assert extract(str(u), CFG, lambda: None).status == "UNSUPPORTED"


@needs_samples
def test_pdf_pages_headers_and_headings():
    d = extract(os.path.join(SAMPLES, "submission_02_bravo_original.pdf"), CFG, lambda: None)
    assert d.ok and d.n_pages == 2
    assert not any("Confidential" in s.text for s in d.sentences)           # running header stripped
    assert not any("Page " in s.text and s.n_words < 6 for s in d.sentences)
    assert {s.page for s in d.sentences} == {1, 2}


@needs_samples
def test_two_column_pdf_reads_in_column_order():
    d = extract(os.path.join(SAMPLES, "submission_04_heavy_format_original.pdf"), CFG, lambda: None)
    txt = " ".join(s.text for s in d.sentences)
    assert "We would negotiate board representation" in txt                   # not interleaved with column 1


@needs_samples
def test_scanned_pdf_flagged_not_crashed():
    d = extract(os.path.join(SAMPLES, "submission_05_scanned_image_only.pdf"), CFG, lambda: None)
    assert d.status == "NO_TEXT" and d.warnings


@needs_samples
@pytest.mark.skipif(shutil.which("ffprobe") is None, reason="ffmpeg missing")
def test_silent_and_audioless_video():
    assert extract(os.path.join(SAMPLES, "pitch_04_silent.mp4"), CFG, lambda: None).status == "SILENT"
    assert extract(os.path.join(SAMPLES, "pitch_05_no_audio_track.mp4"), CFG, lambda: None).status == "NO_AUDIO_TRACK"
