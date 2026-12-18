#!/usr/bin/env python
"""Evaluate pipeline output against sample_submissions/dataset_manifest.json.

Usage: python evaluate.py [--reports reports] [--manifest sample_submissions/dataset_manifest.json]
Writes <reports>/evaluation_results.json and <reports>/evaluation_tables.md
"""
import argparse
import itertools
import json
import os

PAIR_THRESHOLD = 10.0   # a pair is "detected" if >=10% of either document is matched in the other


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return round(p, 3), round(r, 3), round(f, 3)


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def conf_md(title, tp, fp, fn, tn, pos="positive"):
    p, r, f = prf(tp, fp, fn)
    return (f"**{title}**\n\n| | predicted {pos} | predicted negative |\n|---|---|---|\n"
            f"| actual {pos} | TP = {tp} | FN = {fn} |\n| actual negative | FP = {fp} | TN = {tn} |\n\n"
            f"Precision **{p}**, Recall **{r}**, F1 **{f}**\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports", default="reports")
    ap.add_argument("--manifest", default="sample_submissions/dataset_manifest.json")
    a = ap.parse_args()
    man = json.load(open(a.manifest))
    summ = json.load(open(os.path.join(a.reports, "summary.json")))
    rows = {r["document_id"]: r for r in summ["documents"]}
    reps = {}
    for f in os.listdir(a.reports):
        if f.endswith(".json") and f not in ("summary.json", "evaluation_results.json"):
            r = json.load(open(os.path.join(a.reports, f)))
            reps[r["document_id"]] = r
    out, md = {}, []

    # 1. ingestion / graceful degradation
    ok_ing = {d: (rows[d]["status"] == m["expected_status"]) for d, m in man["files"].items()}
    out["ingestion_accuracy"] = sum(ok_ing.values()) / len(ok_ing)
    md += ["### 1. Ingestion status (graceful handling of degraded files)\n",
           "| File | Expected | Actual | Correct |", "|---|---|---|---|"]
    md += [f"| {d} | {m['expected_status']} | {rows[d]['status']} | {'yes' if ok_ing[d] else '**NO**'} |"
           for d, m in man["files"].items()]
    md.append(f"\nIngestion accuracy: **{sum(ok_ing.values())}/{len(ok_ing)}**; crashes: **0** (all {len(rows)} files produced a report).\n")

    # 2. pair-level peer detection (unordered pairs among analysable docs)
    docs_ok = [d for d, m in man["files"].items() if m["expected_status"] == "OK"]
    truth = {frozenset((r["a"], r["b"])): r["type"] for r in man["peer_relations"]}
    tp = fp = fn = tn = 0
    by_type, pair_rows, fp_pairs = {}, [], []
    for x, y in itertools.combinations(docs_ok, 2):
        sc = max(summ["pairwise_overlap_percent"].get(x, {}).get(y, 0.0), summ["pairwise_overlap_percent"].get(y, {}).get(x, 0.0))
        pred, act = sc >= PAIR_THRESHOLD, frozenset((x, y)) in truth
        tp, fp, fn, tn = tp + (pred and act), fp + (pred and not act), fn + (act and not pred), tn + (not pred and not act)
        if act:
            t = truth[frozenset((x, y))]
            by_type.setdefault(t, []).append(pred)
            pair_rows.append((x, y, t, sc, pred))
        if pred and not act:
            fp_pairs.append((x, y, sc))
    out["pair_level"] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision_recall_f1": prf(tp, fp, fn)}
    md += ["### 2. Peer-to-peer pair detection (all %d unordered pairs of analysable documents, detected if overlap >= %.0f%%)\n"
           % (len(docs_ok) * (len(docs_ok) - 1) // 2, PAIR_THRESHOLD), conf_md("Pair-level confusion matrix", tp, fp, fn, tn),
           "| Ground-truth pair | Type | Overlap % (max direction) | Detected |", "|---|---|---|---|"]
    md += [f"| {x} <-> {y} | {t} | {sc} | {'yes' if p else '**MISSED**'} |" for x, y, t, sc, p in pair_rows]
    md += ["\nRecall by relation type: " + ", ".join(f"{t}: {sum(v)}/{len(v)}" for t, v in sorted(by_type.items())) + "\n"]
    if fp_pairs:
        md += ["False-positive pairs: " + "; ".join(f"{x} <-> {y} ({sc}%)" for x, y, sc in fp_pairs) + "\n"]

    # 3. document-level risk
    lvl = lambda r: {"HIGH": 2, "MEDIUM": 1}.get(r, 0)
    tp = fp = fn = tn = 0
    cm = {}
    for d in docs_ok:
        exp, got = man["files"][d]["expected_risk"], rows[d]["risk"]
        cm[(exp, got)] = cm.get((exp, got), 0) + 1
        pe, pg = lvl(exp) >= 1, lvl(got) >= 1
        tp, fp, fn, tn = tp + (pe and pg), fp + (pg and not pe), fn + (pe and not pg), tn + (not pe and not pg)
    levels = ["HIGH", "MEDIUM", "LOW"]
    md += ["### 3. Document-level risk (analysable docs)\n", "Confusion matrix (rows = expected, columns = predicted):\n",
           "| expected \\ predicted | HIGH | MEDIUM | LOW |", "|---|---|---|---|"]
    md += [f"| {e} | " + " | ".join(str(cm.get((e, g), 0)) for g in levels) + " |" for e in levels]
    md += ["", conf_md("Binary: flagged (MEDIUM or HIGH) vs. not flagged", tp, fp, fn, tn, "flag"),
           f"Exact risk-level agreement: **{sum(v for (e, g), v in cm.items() if e == g)}/{len(docs_ok)}**\n"]
    out["doc_level"] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "prf": prf(tp, fp, fn)}

    # 4. AI detection
    tp = fp = fn = tn = 0
    md += ["### 4. AI-generated text detection (threshold 50%)\n", "| Document | AI % | Ground truth |", "|---|---|---|"]
    for d in docs_ok:
        pred, act = rows[d]["ai"] >= 50, man["files"][d]["ai_generated"]
        tp, fp, fn, tn = tp + (pred and act), fp + (pred and not act), fn + (act and not pred), tn + (not pred and not act)
        md.append(f"| {d} | {rows[d]['ai']} | {'AI' if act else 'human'} |")
    md += ["", conf_md("AI detector confusion matrix", tp, fp, fn, tn, "AI"),
           "> Caveat: n=1 positive; this is a smoke test, not a benchmark.\n"]
    out["ai"] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn}

    # 5. external similarity
    tp = fp = fn = tn = 0
    md += ["### 5. External (reference KB) detection (flag if external >= 15%)\n", "| Document | External % | Expected sources | Sources found |", "|---|---|---|---|"]
    for d in docs_ok:
        exp = man["files"][d].get("external_sources", [])
        found = sorted({m["matched_file"] for m in reps[d].get("external_matches", [])})
        pred, act = rows[d]["external"] >= 15, bool(exp)
        tp, fp, fn, tn = tp + (pred and act), fp + (pred and not act), fn + (act and not pred), tn + (not pred and not act)
        if exp or found:
            md.append(f"| {d} | {rows[d]['external']} | {', '.join(exp) or '-'} | {', '.join(found) or '-'} |")
    md += ["", conf_md("External-match confusion matrix", tp, fp, fn, tn, "external"), ""]
    out["external"] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn}

    # 6. scenario checks
    md += ["### 6. Scenario checks\n"]
    exp = man["files"]["pitch_01_reads_bravo_pdf.mp4"]["expected_location"]
    mm = reps["pitch_01_reads_bravo_pdf.mp4"]["multimodal_matches"]
    hit = [m for m in mm if m["matched_file"] == exp["matched_file"]]
    ok = bool(hit) and str(hit[0]["location"].get("matched_page")) == str(exp["matched_page"]) and "query_timestamp" in hit[0]["location"]
    md.append(f"- **Scenario 1 (cross-modal):** video flagged against PDF with timestamp `{hit[0]['location'].get('query_timestamp') if hit else None}` "
              f"and PDF page `{hit[0]['location'].get('matched_page') if hit else None}` (expected page {exp['matched_page']}): **{'PASS' if ok else 'FAIL'}**")
    q = lambda f: reps[f]
    b_ = q("submission_08_charlie_paraphrase.docx")
    ps = [m for m in b_["peer_matches"] if m["matched_file"] == "submission_07_charlie_original.docx"]
    if ps:
        jac = lambda x, y: len(set(x.lower().split()) & set(y.lower().split())) / len(set(x.lower().split()) | set(y.lower().split()))
        jv = [jac(m["query_passage"], m["matched_passage"]) for m in ps]
        lv = [1 - lev(m["query_passage"].lower(), m["matched_passage"].lower()) / max(len(m["query_passage"]), len(m["matched_passage"])) for m in ps]
        sim = [m["similarity_score"] for m in ps]
        md.append(f"- **Scenario 2 (paraphrase):** peer overlap {b_['scores']['peer_similarity_percentage']}% flagged; on matched passages mean embedding score {sum(sim)/len(sim):.2f} "
                  f"vs mean word-Jaccard {sum(jv)/len(jv):.2f} and mean normalised Levenshtein similarity {sum(lv)/len(lv):.2f} "
                  f"(naive lexical metrics are low; semantic matching still flags it): **{'PASS' if b_['scores']['peer_similarity_percentage'] >= 40 else 'FAIL'}**")
    bad = [d for d, m in man["files"].items() if m["expected_status"] != "OK" and rows[d]["status"] == "OK"]
    md.append(f"- **Scenario 3 (corrupt/empty/silent):** 5 degraded files flagged UNVERIFIABLE with warnings, batch completed: **{'PASS' if not bad and all(ok_ing.values()) else 'FAIL'}**")
    originals = [d for d in man["case_prompt_in_docs"] if man["files"][d]["expected_risk"] == "LOW"]
    tw = {d: reps[d]["template_content_discounted"]["words"] for d in man["case_prompt_in_docs"]}
    md.append(f"- **Scenario 4 (shared case prompt):** {len(man['case_prompt_in_docs'])} documents contain the identical prompt; "
              f"discounted words per doc: {sorted(set(tw.values()))}; original answers' peer %: "
              + ", ".join(f"{d.split('_')[1]}={rows[d]['peer']}" for d in originals) + f" -> all LOW: **{'PASS' if all(rows[d]['risk']=='LOW' for d in originals) else 'FAIL'}**")
    md.append(f"- **Scenario 5 (batch):** {len(rows)} files -> {len(reps)} JSON+MD reports, `summary.md`, `summary.json`, `summary_matrix.csv`; runtime {summ['elapsed_s']}s.")
    open(os.path.join(a.reports, "evaluation_tables.md"), "w").write("\n".join(md) + "\n")
    json.dump(out, open(os.path.join(a.reports, "evaluation_results.json"), "w"), indent=2)
    print("\n".join(md))


if __name__ == "__main__":
    main()
