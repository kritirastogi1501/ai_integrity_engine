### 1. Ingestion status (graceful handling of degraded files)

| File | Expected | Actual | Correct |
|---|---|---|---|
| submission_01_alpha_original.pdf | OK | OK | yes |
| submission_02_bravo_original.pdf | OK | OK | yes |
| submission_03_external_copy.pdf | OK | OK | yes |
| submission_04_heavy_format_original.pdf | OK | OK | yes |
| submission_05_scanned_image_only.pdf | NO_TEXT | NO_TEXT | yes |
| submission_06_empty.pdf | EMPTY | EMPTY | yes |
| submission_07_charlie_original.docx | OK | OK | yes |
| submission_08_charlie_paraphrase.docx | OK | OK | yes |
| submission_09_copy_of_bravo.docx | OK | OK | yes |
| submission_10_delta_original.docx | OK | OK | yes |
| submission_11_ai_generated.docx | OK | OK | yes |
| submission_12_corrupt.docx | CORRUPT | CORRUPT | yes |
| pitch_01_reads_bravo_pdf.mp4 | OK | OK | yes |
| pitch_02_original.mp4 | OK | OK | yes |
| pitch_03_reads_reference.mp4 | OK | OK | yes |
| pitch_04_silent.mp4 | SILENT | SILENT | yes |
| pitch_05_no_audio_track.mp4 | NO_AUDIO_TRACK | NO_AUDIO_TRACK | yes |

Ingestion accuracy: **17/17**; crashes: **0** (all 17 files produced a report).

### 2. Peer-to-peer pair detection (all 66 unordered pairs of analysable documents, detected if overlap >= 10%)

**Pair-level confusion matrix**

| | predicted positive | predicted negative |
|---|---|---|
| actual positive | TP = 4 | FN = 0 |
| actual negative | FP = 0 | TN = 62 |

Precision **1.0**, Recall **1.0**, F1 **1.0**

| Ground-truth pair | Type | Overlap % (max direction) | Detected |
|---|---|---|---|
| submission_02_bravo_original.pdf <-> submission_09_copy_of_bravo.docx | exact_copy | 100.0 | yes |
| submission_02_bravo_original.pdf <-> pitch_01_reads_bravo_pdf.mp4 | cross_modal | 100.0 | yes |
| submission_07_charlie_original.docx <-> submission_08_charlie_paraphrase.docx | paraphrase | 70.0 | yes |
| submission_09_copy_of_bravo.docx <-> pitch_01_reads_bravo_pdf.mp4 | cross_modal | 100.0 | yes |

Recall by relation type: cross_modal: 2/2, exact_copy: 1/1, paraphrase: 1/1

### 3. Document-level risk (analysable docs)

Confusion matrix (rows = expected, columns = predicted):

| expected \ predicted | HIGH | MEDIUM | LOW |
|---|---|---|---|
| HIGH | 7 | 0 | 0 |
| MEDIUM | 0 | 1 | 0 |
| LOW | 0 | 0 | 4 |

**Binary: flagged (MEDIUM or HIGH) vs. not flagged**

| | predicted flag | predicted negative |
|---|---|---|
| actual flag | TP = 8 | FN = 0 |
| actual negative | FP = 0 | TN = 4 |

Precision **1.0**, Recall **1.0**, F1 **1.0**

Exact risk-level agreement: **12/12**

### 4. AI-generated text detection (threshold 50%)

| Document | AI % | Ground truth |
|---|---|---|
| submission_01_alpha_original.pdf | 3.4 | human |
| submission_02_bravo_original.pdf | 4.8 | human |
| submission_03_external_copy.pdf | 8.0 | human |
| submission_04_heavy_format_original.pdf | 3.5 | human |
| submission_07_charlie_original.docx | 3.6 | human |
| submission_08_charlie_paraphrase.docx | 3.6 | human |
| submission_09_copy_of_bravo.docx | 4.8 | human |
| submission_10_delta_original.docx | 6.1 | human |
| submission_11_ai_generated.docx | 99.3 | AI |
| pitch_01_reads_bravo_pdf.mp4 | 0.0 | human |
| pitch_02_original.mp4 | 0.0 | human |
| pitch_03_reads_reference.mp4 | 0.0 | human |

**AI detector confusion matrix**

| | predicted AI | predicted negative |
|---|---|---|
| actual AI | TP = 1 | FN = 0 |
| actual negative | FP = 0 | TN = 11 |

Precision **1.0**, Recall **1.0**, F1 **1.0**

> Caveat: n=1 positive; this is a smoke test, not a benchmark.

### 5. External (reference KB) detection (flag if external >= 15%)

| Document | External % | Expected sources | Sources found |
|---|---|---|---|
| submission_03_external_copy.pdf | 70.5 | vertical_integration.txt, electric_bicycle_market.txt | electric_bicycle_market.txt, vertical_integration.txt |
| pitch_03_reads_reference.mp4 | 100.0 | porters_five_forces.txt | porters_five_forces.txt |

**External-match confusion matrix**

| | predicted external | predicted negative |
|---|---|---|
| actual external | TP = 2 | FN = 0 |
| actual negative | FP = 0 | TN = 10 |

Precision **1.0**, Recall **1.0**, F1 **1.0**


### 6. Scenario checks

- **Scenario 1 (cross-modal):** video flagged against PDF with timestamp `00:00:00 - 00:00:22` and PDF page `2` (expected page 2): **PASS**
- **Scenario 2 (paraphrase):** peer overlap 70.0% flagged; on matched passages mean embedding score 0.54 vs mean word-Jaccard 0.28 and mean normalised Levenshtein similarity 0.50 (naive lexical metrics are low; semantic matching still flags it): **PASS**
- **Scenario 3 (corrupt/empty/silent):** 5 degraded files flagged UNVERIFIABLE with warnings, batch completed: **PASS**
- **Scenario 4 (shared case prompt):** 9 documents contain the identical prompt; discounted words per doc: [150]; original answers' peer %: 01=9.8, 04=0.0, 10=2.6 -> all LOW: **PASS**
- **Scenario 5 (batch):** 17 files -> 17 JSON+MD reports, `summary.md`, `summary.json`, `summary_matrix.csv`; runtime 17.7s.
