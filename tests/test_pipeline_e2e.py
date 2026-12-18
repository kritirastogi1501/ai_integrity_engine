import json
import os
import shutil

import pytest

from integrity.config import Config
from integrity.pipeline import IntegrityPipeline

SAMPLES = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sample_submissions")


@pytest.mark.skipif(not os.path.isdir(SAMPLES), reason="sample dataset missing")
def test_full_batch_runs_and_flags_expected_files(tmp_path):
    inp = tmp_path / "in"
    inp.mkdir()
    for f in os.listdir(SAMPLES):                      # documents only: keep the test fast and ASR-independent
        if f.endswith((".pdf", ".docx")):
            shutil.copy(os.path.join(SAMPLES, f), inp / f)
    out = tmp_path / "out"
    s = IntegrityPipeline(Config(embedder="auto")).run(str(inp), str(out))
    rows = {r["document_id"]: r for r in s["documents"]}
    assert len(rows) == 12
    for st in ("submission_06_empty.pdf", "submission_12_corrupt.docx", "submission_05_scanned_image_only.pdf"):
        assert rows[st]["risk"] == "UNVERIFIABLE"
    assert rows["submission_09_copy_of_bravo.docx"]["risk"] == "HIGH"
    assert rows["submission_02_bravo_original.pdf"]["peer"] >= 90
    assert rows["submission_03_external_copy.pdf"]["external"] >= 40
    assert rows["submission_10_delta_original.docx"]["risk"] == "LOW"
    rep = json.load(open(out / "submission_09_copy_of_bravo_docx.json"))
    assert rep["peer_matches"] and rep["peer_matches"][0]["matched_file"] == "submission_02_bravo_original.pdf"
    assert {"peer_similarity_percentage", "external_similarity_percentage", "ai_generated_probability"} <= set(rep["scores"])
    assert (out / "summary.md").exists() and (out / "summary_matrix.csv").exists()
