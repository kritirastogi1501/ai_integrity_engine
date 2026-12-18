#!/usr/bin/env python
"""Sensitivity of the results to the sentence-similarity threshold (honest check against over-fitting).

Usage: python scripts/threshold_sweep.py [--values 0.34 0.38 ...]
"""
import argparse
import itertools
import json
import logging
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from integrity.config import Config  # noqa: E402
from integrity.pipeline import IntegrityPipeline  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--values", type=float, nargs="+", default=[0.34, 0.38, 0.42, 0.46, 0.50, 0.55])
ap.add_argument("--input_dir", default="sample_submissions")
ap.add_argument("--backend", default="glove", help="embedder whose sentence threshold is swept (glove|sbert|tfidf)")
a = ap.parse_args()
logging.disable(logging.CRITICAL)
man = json.load(open(os.path.join(a.input_dir, "dataset_manifest.json")))
ok = [d for d, m in man["files"].items() if m["expected_status"] == "OK"]
truth = {frozenset((r["a"], r["b"])) for r in man["peer_relations"]}
print("| sentence thr | paraphrase pair overlap % | exact/cross-modal min overlap % | max overlap among UNRELATED pairs % | pair TP/FP/FN (>=10%) | exact risk agreement |")
print("|---|---|---|---|---|---|")
for thr in a.values:
    cfg = Config(embedder=a.backend)
    cfg.thresholds[a.backend] = thr
    with tempfile.TemporaryDirectory() as out:
        s = IntegrityPipeline(cfg).run(a.input_dir, out)
    rows = {r["document_id"]: r for r in s["documents"]}
    pw = s["pairwise_overlap_percent"]
    ov = lambda x, y: max(pw.get(x, {}).get(y, 0.0), pw.get(y, {}).get(x, 0.0))
    para = ov("submission_07_charlie_original.docx", "submission_08_charlie_paraphrase.docx")
    strict = min(ov(r["a"], r["b"]) for r in man["peer_relations"] if r["type"] != "paraphrase")
    unrel = max(ov(x, y) for x, y in itertools.combinations(ok, 2) if frozenset((x, y)) not in truth)
    tp = sum(ov(r["a"], r["b"]) >= 10 for r in man["peer_relations"])
    fp = sum(ov(x, y) >= 10 for x, y in itertools.combinations(ok, 2) if frozenset((x, y)) not in truth)
    agree = sum(rows[d]["risk"] == man["files"][d]["expected_risk"] for d in ok)
    print(f"| {thr:.2f} | {para} | {strict} | {unrel} | {tp}/{fp}/{len(truth) - tp} | {agree}/{len(ok)} |")
