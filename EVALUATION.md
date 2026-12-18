# EVALUATION

All numbers below are produced by `python evaluate.py` (tables are copied verbatim from `reports/evaluation_tables.md`)
against the ground truth in `sample_submissions/dataset_manifest.json`.

## 0. Read this first - what these numbers do and do not show

* **Backends used for these results:** the development sandbox had no access to Hugging Face, so the numbers were produced with the
  **offline fallbacks**: embedder = `glove` (SIF-weighted GloVe-100 + hashed stemmed content words), ASR = `pocketsphinx`,
  AI detector = `heuristic-stylometry`. The primary backends (**all-MiniLM-L6-v2**, **Whisper-tiny/base** via faster-whisper) are
  implemented and selected automatically when installed (`./setup.sh`), but **were not executed in the sandbox**. Re-run
  `python run_integrity_check.py ... && python evaluate.py` after setup; expect better paraphrase and ASR quality, and re-check the
  sentence threshold with `python scripts/threshold_sweep.py --backend sbert --values 0.7 0.75 0.8 0.85`.
* **Dataset is tiny and partly tuned:** 17 files, 12 analysable, 4 ground-truth peer relations, 1 AI document, 2 external-copy documents.
  The GloVe sentence threshold (0.42) was calibrated on this very dataset, so the headline "1.0" scores are **optimistic** and carry no
  statistical confidence. Section 7 (sensitivity sweep) and Section 8 (lexical baseline) are the more informative evidence.
* Texts are synthetic. The "human-style" answers and the "AI" answer were all authored with an AI assistant (see README disclosure), so
  the AI-detection result is a smoke test of the pipeline, not evidence about real student writing.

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

## 7. Sensitivity to the sentence-similarity threshold (GloVe backend)

Generated by `python scripts/threshold_sweep.py`. Columns: overlap of the paraphrase pair, weakest overlap among exact-copy/cross-modal
pairs, strongest overlap among *unrelated* pairs, pair-level TP/FP/FN at 10 %, and exact risk-level agreement.

| sentence thr | paraphrase pair overlap % | exact/cross-modal min overlap % | max overlap among UNRELATED pairs % | pair TP/FP/FN (>=10%) | exact risk agreement |
|---|---|---|---|---|---|
| 0.34 | 96.8 | 100.0 | 13.5 | 4/1/0 | 11/12 |
| 0.38 | 76.9 | 100.0 | 13.5 | 4/1/0 | 11/12 |
| 0.42 | 70.0 | 100.0 | 6.4 | 4/0/0 | 12/12 |
| 0.46 | 41.1 | 100.0 | 6.4 | 4/0/0 | 12/12 |
| 0.50 | 32.6 | 100.0 | 6.4 | 4/0/0 | 10/12 |
| 0.55 | 25.4 | 100.0 | 0.0 | 4/0/0 | 10/12 |

Reading: there is a plateau at **0.42-0.46** where all four relations are found and no unrelated pair exceeds 10 %. Below it, generic
sentences start matching (false-positive pair, 13.5 % overlap); above it paraphrase recall collapses (70 % -> 25 %) and the paraphrase
pair drops below the HIGH band, so the result is **not** insensitive to the threshold - exact/cross-modal copies are robust (100 % at every
setting), paraphrase detection is the fragile part.

## 8. Baseline: purely lexical embedder (`--embedder tfidf`)

| Metric | TF-IDF hashing (lexical) | GloVe hybrid (default fallback) |
|---|---|---|
| Pair detection P / R / F1 | 0.80 / 1.00 / 0.89 (1 FP pair: heavy-format PDF <-> pitch_03, 33 %) | 1.00 / 1.00 / 1.00 |
| Paraphrase pair overlap | 27.5 % (Scenario 2 **FAIL**) | 70.0 % |
| Exact risk-level agreement | 10 / 12 | 12 / 12 |

This reproduces the point of the brief: keyword-style matching largely misses the reworded pair, semantic vectors do not.

## 9. Failure analysis (real cases from this run)

**F1 - ASR errors degrade cross-modal evidence (pitch_01, pitch_02, pitch_03).** PocketSphinx turned
"supply chain *disruption* ... *units and* batteries ... *single Asian* supplier" into "supply chain *disruption* ... *you nuts on* batteries ...
*the same collision* supplier", and spoken numbers ("four point two percent") never equal the written "4.2 percent". Effect: the video was still
flagged at 100 % (semantic + content-word signal), but its passage-level lexical overlap is only 0.38, so it is labelled `paraphrase` rather than
`verbatim`, and its similarity score (0.68) is far below that of a text-to-text copy (~1.0). For pitch_02/03 the transcript contains hallucinated words
("hi everyone *power that* focuses on the *t or experience*"). Accented speech or noise would be worse. *Fix:* use Whisper-base/small (WER several
times lower), normalise spoken numbers/units to digits before comparing, add phonetic/fuzzy token matching, and weight low-ASR-confidence words less.

**F2 - Generic sentences produce false-positive sentence matches (submission_01_alpha, 9.8 % peer).** Two unrelated sentences were matched:
"We therefore treat the segment as attractive in size, but only moderately attractive ..." <-> AI doc "Therefore, the market can be considered highly
attractive." (0.54) and "We recommend a partnership rather than building or acquiring." <-> "We therefore recommend a staged build." (0.45). They share
argumentative boilerplate ("we recommend", "attractive", "therefore") rather than ideas - exactly the "common jargon" false positive. It did not change the
verdict (LOW, below the 15 % MEDIUM line) but would be misleading in a short document. *Fix:* sentence-transformer (or cross-encoder re-ranker) scoring,
require >= 2 consecutive matched sentences or a shared entity/number before counting a passage toward the percentage, down-weight short generic sentences.

**F3 - Paraphrase recall is incomplete.** Only 70 % of the paraphrased document's scoreable words are matched (30 % of its reworded sentences fall below the threshold), and matched
sentences score 0.52-0.56, well below the brief's illustrative 0.80 - the GloVe fallback is a weak sentence encoder (that is why it needs a lexical anchor
and a corpus-fitted threshold). *Fix:* MiniLM/mpnet embeddings (the 0.80 default applies to them), plus a re-ranker.

**F4 - Template rule is a heuristic with a blind spot.** A sentence is discounted when most of its word 5-grams occur in >= max(3, 50 % of N) documents.
A passage copied by a ring of >= half the batch would be wrongly treated as institutional boilerplate (the report still lists every discounted
sentence with its share count so a reviewer can see it, but it is not scored). During development a 3-document copy ring (PDF + DOCX + video) was
discounted when the cut-off was 25 %; raising it to 50 % fixed that but shows the trade-off. *Fix:* additionally require template text to sit in the same
position (document start) or match a registered challenge-prompt supplied by the organisers.

**F5 - Scanned/image-only PDFs are not analysed** (`NO_TEXT`, flagged for manual review). This is handled gracefully but is a coverage gap - UNVERIFIABLE is
not "clean". *Fix:* OCR step (Tesseract/PaddleOCR) in the extractor.

**F6 - AI-likelihood is weak evidence.** The heuristic separates the single LLM-style document (99 %) from human ones (<9 %), but n=1, the features are LLM
clichés/uniform sentence length that a prompted rewrite or a formal non-native writer can flip. The pipeline therefore discounts it (x0.5) and **never lets AI
evidence alone push a document above MEDIUM**.

**F7 - DOCX page numbers are estimates** (no fixed pagination; ~450 words/page unless explicit page breaks exist). Marked in the report (`note` field).

## 10. Trade-off analysis

| Choice | Why | Cost / alternative |
|---|---|---|
| **all-MiniLM-L6-v2** (22 M params, 384-d) | Best quality-per-FLOP among free models; runs at roughly hundreds-to-low-thousands of sentences/s on a laptop CPU (order-of-magnitude figure, not benchmarked here); 384-d keeps 100 k+ vectors in ~150 MB | `all-mpnet-base-v2`/`bge-base` are ~+2-4 points on STS but ~5x slower and 2x the memory; use only for the re-rank stage |
| **GloVe hybrid fallback** | Works with zero network/GPU so the system always runs and is testable | Clearly weaker paraphrase recall (F3); documented as fallback |
| **FAISS `IndexFlatIP` (exact)** | At 17 docs / ~50 chunks (and even 10^5-10^6 vectors) exact search is fast, has no recall loss and no tuning; cosine == dot on normalised vectors | HNSW/IVF only pay off beyond ~10^6 vectors or for incremental inserts (README, scaling) |
| **Two-stage match** (chunk retrieval -> sentence verification) | Chunks (~150 words) keep the index small; sentence verification gives exact passages, page/timestamp and avoids dilution of short copied passages inside long chunks | Extra sentence embeddings for candidate chunks only (lazy, cached) |
| **Whisper-tiny default, base optional** | Tiny is typically several times faster than real-time on CPU (not benchmarked here); fits the brief's commodity-hardware rule | Higher WER on accents/noise (F1) - base/small recommended in production |
| **Chunk = 150 words (~200 tokens), 20-word overlap** | Matches the brief's 200-400 token guidance at the low end because the sample documents are short; overlap prevents boundary misses | Configurable via `Config.chunk_tokens` |
