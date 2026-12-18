# Multimodal Submission Integrity & Plagiarism Detection Engine

End-to-end prototype that ingests **PDF, DOCX and MP4** submissions, normalises them to text, indexes dense embeddings, and produces an
**explainable audit report** per file with three separate signals: **internal peer similarity %**, **external (reference) similarity %** and
**AI-generated likelihood %**, each backed by exact matching passages, page numbers / video timestamps and similarity scores.

```
python run_integrity_check.py --input_dir ./sample_submissions --output_dir ./reports
```

## Quick start (single command)

```bash
./setup.sh        # venv + pip install + model download + runs the sample batch + evaluation
```
Requires Python 3.9+ and **ffmpeg** (for MP4). Manual route: `pip install -r requirements.txt && python scripts/download_models.py`.
Tests: `make test` (14 tests). Rebuild the synthetic dataset: `make dataset` (needs `flite` or `espeak-ng`).

**Graceful backend selection (nothing crashes if a model is missing):**

| Stage | Preferred (auto) | Fallback chain |
|---|---|---|
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` | SIF-GloVe + lexical hybrid -> hashed TF-IDF |
| ASR | `faster-whisper` tiny/base (CPU, int8) | openai-whisper -> PocketSphinx (offline, bundled) |
| AI detector | stylometric heuristic (default) | optional `--ai_detector hf` adds a Hugging Face classifier (max of both) |
| External KB | local `reference_corpus/*.txt` | extension point for a live search API (`external.py`) |

> The sandbox in which this was developed could not reach Hugging Face, so the checked-in reports/metrics were generated with the fallbacks
> (GloVe, PocketSphinx). The MiniLM/Whisper paths are implemented but untested there - see `EVALUATION.md` section 0 and re-run after `./setup.sh`.

## Repository layout

```
run_integrity_check.py      CLI entry point
evaluate.py                 metrics vs. dataset_manifest.json (confusion matrices, scenario checks)
integrity/
  config.py                 thresholds, chunking, model choices (single source of truth)
  models.py                 Sentence / Chunk / Document dataclasses (carry page + timestamp provenance)
  extractors.py             PDF (column/header/footer aware), DOCX, MP4 (ffmpeg -> ASR); never raises
  asr.py                    faster-whisper / whisper / PocketSphinx backends
  textproc.py               normalisation, sentence splitting, overlapping chunking, timestamp interpolation
  embedder.py               sbert / glove-hybrid / tfidf backends (all L2-normalised)
  index.py                  FAISS IndexFlatIP (NumPy fallback)
  match_engine.py           two-stage matcher, template (boilerplate) detector, passage builder, highlighter
  external.py               reference-knowledge-base matching (+ live-search extension point)
  ai_detect.py              heuristic / HF AI-likelihood
  report.py                 risk combination, JSON + Markdown reports, batch summary
  pipeline.py               orchestration
sample_submissions/         17 synthetic files + dataset_manifest.json (ground truth)
reference_corpus/           local "web" reference texts for external similarity
reports/                    output of the sample run (JSON, MD, summary.md/json/csv, evaluation tables)
scripts/                    build_sample_dataset.py, download_models.py, threshold_sweep.py
tests/                      pytest suite
EVALUATION.md               metrics, failure analysis, trade-offs
```

## Methodology

1. **Ingestion & normalisation (Task 1).** *PDF:* pdfplumber words with font size/name -> reading order with automatic two-column detection, headings
   separated by font, running headers/footers and page numbers stripped (small-font margin text, page-number patterns, lines repeating on >=50 % of pages),
   pypdf fallback. *DOCX:* body paragraphs and tables in order, page breaks honoured (else page = ~450 words, flagged as an estimate). *MP4:* ffprobe ->
   ffmpeg 16 kHz mono WAV -> silence check -> ASR with segment timestamps, split into sentences with interpolated start/end times. Text is NFKC-normalised,
   ligatures/hyphenation fixed, split into sentences (abbreviation/decimal aware) and grouped into **sentence-aligned chunks of ~150 words (~200 tokens)
   with a 20-word overlap**; every sentence/chunk keeps `file, page | timestamp`. Any failure becomes a status (`EMPTY, CORRUPT, NO_TEXT, SILENT, NO_AUDIO_TRACK, NO_SPEECH,
   UNSUPPORTED, ASR_UNAVAILABLE`) with a warning; the file gets an `UNVERIFIABLE` report and the batch continues.
2. **Indexing & peer matching (Task 2).** Chunk embeddings go into a FAISS exact inner-product index (cosine). For each chunk the top-k neighbours are
   retrieved and **hits from the same document are filtered out (self-match exclusion)** - an identical file under another name is *not* a self-match.
   Candidates pass a lenient first-stage cut-off; their sentences are then embedded lazily and verified one-to-one (stage 2) against the sentence
   threshold (MiniLM 0.80, per the brief) *or* >=80 % shared word 4-grams (verbatim guard). Consecutive matched sentences form a **passage**.
3. **Scores (Task 3).** `peer %` = share of the document's scoreable words (non-template, non-heading, >= 6-word sentences) covered by matches in any
   other submission. `external %` = same measure against the reference corpus. `AI %` = AI-text likelihood of the non-template text.
   Combination: noisy-OR of peer/external plus a 0.5-discounted AI term; **HIGH** if peer >= 40 or external >= 40 or combined(copy-only) >= 50, **MEDIUM**
   if peer/external >= 15 or combined >= 20, else **LOW**. AI evidence alone can reach MEDIUM at most.
4. **Boilerplate / template discount (Scenario 4).** A sentence is template when >=50 % of its word 5-grams occur in at least max(3, 50 % of the batch)
   documents. Template text is excluded from numerator and denominator and listed in the report (`template_content_discounted`) with its share count.
5. **Explainability (Task 4).** Per match: matching file, modality, type (`verbatim`/`paraphrase`), mean & max cosine, lexical overlap, the query passage,
   the source passage, both with **shared word runs in bold**, shared phrases, and location (`query_page|query_timestamp` <-> `matched_page|matched_timestamp`).
   A match is listed under `multimodal_matches` when one side is a video transcript and the other a document, otherwise under `peer_matches`; reference hits
   are under `external_matches`. The Markdown report puts the verdict, scores, explanation and side-by-side evidence cards on one screen.
6. **AI detector.** Transparent logistic model over burstiness (sentence-length CV), lexical diversity (MATTR), LLM-typical phrase density, stock-transition
   openers, first-person and contraction use. Coefficients are hand-set (documented in `ai_detect.py`), not trained on private data. Weak evidence by design.

### Output files (per input file `X.ext`)
`reports/X_ext.json` (schema below) and `reports/X_ext.md`; batch: `summary.md` (table + pairwise overlap matrix), `summary.json`, `summary_matrix.csv`.

```jsonc
{ "document_id": "...", "total_integrity_risk": "HIGH|MEDIUM|LOW|UNVERIFIABLE", "combined_score": 100.0,
  "scores": {"peer_similarity_percentage": 100.0, "external_similarity_percentage": 0.0, "ai_generated_probability": 3.1},
  "peer_matches": [{"matched_file": "...", "match_type": "verbatim", "similarity_score": 1.0, "lexical_overlap": 1.0,
                    "query_passage": "...", "matched_passage": "...", "query_passage_highlighted": "...", "shared_phrases": [],
                    "location": {"query_page": 1, "matched_page": 2}}],
  "multimodal_matches": [{ "...": "...", "location": {"query_timestamp": "00:00:00 - 00:00:22", "matched_page": 2}}],
  "external_matches": [], "template_content_discounted": {}, "ai_evidence": {}, "explanations": "...", "warnings": [], "engine": {} }
```

## Scenario coverage (see `EVALUATION.md` for results)
1 cross-modal copy -> video timestamp + PDF page; 2 paraphrase -> semantic match with low lexical overlap reported alongside; 3 zero-byte PDF, corrupt DOCX,
scanned PDF, silent MP4, MP4 without audio -> warnings + `UNVERIFIABLE`, batch continues; 4 shared case prompt (9 docs) discounted; 5 folder run with summary
matrix and one report per file. Hidden edge cases are handled by the same fail-soft design (unknown extensions, encrypted/odd PDFs via fallback extractor, empty ASR output).

## Assumptions
* Language is English; "tokens" ~ whitespace words (150 words ~ 200 wordpiece tokens).
* The unit of evidence is the sentence; the unit of retrieval is the chunk.
* Peer similarity is **symmetric** - when A copies B, both show overlap; the tool cannot tell direction/priority, reviewers decide (timestamps/metadata may help).
* The local `reference_corpus/` stands in for the open web (no paid or rate-limited APIs). Texts are original CC0 summaries written for this project.
* Cross-modal = document <-> video. DOCX page numbers are estimates unless explicit page breaks exist.
* Risk bands/thresholds are configuration, not ground truth; calibrate per challenge.
* Synthetic dataset: authored for this project; no real or copyrighted student data.

## Scaling brief: 10,000 submissions (Task 5)

**Workload sizing (back-of-envelope, assumptions stated).** 10 k submissions, ~70 % documents (~1,500 words = ~10 chunks, ~80 sentences) and ~30 % videos of 60 s (~150 spoken
words). => ~100 k chunks, ~0.8 M sentences, ~50 h of audio. Chunk vectors (384-d float32): ~150 MB; sentence vectors need not be stored (verified lazily from candidates).

**Pipeline as an asynchronous, horizontally scaled DAG.**
`upload -> object store (S3/GCS) -> queue (SQS/Kafka or Celery+Redis) -> stages` with idempotent, retryable tasks, a dead-letter queue for poison files and a
`status` row per file in Postgres (mirrors our `status/warnings` fields):
1. **Extraction workers (CPU, stateless, autoscaled on queue depth)** - PDF/DOCX parsing is ~0.1-1 s/file; run in sandboxed processes with timeouts (malformed-file isolation).
2. **ASR workers (GPU)** - the dominant cost. faster-whisper (CTranslate2) base/small, batched, VAD-trimmed; on one T4-class GPU ~30-50x real-time => the ~50 audio hours take
   roughly 1-2 GPU-hours (CPU-only: tens of core-hours, so use spot GPUs or accept a queue delay). Long videos are split into 30 s windows processed in parallel.
3. **Embedding workers (GPU preferred, CPU viable)** - MiniLM, batch 256-512, fp16; the ~100 k chunks plus verification sentences are minutes on one GPU. Cache embeddings by SHA-256 of
   normalised chunk text (resubmissions, shared templates and duplicates are free).
4. **Matching workers** - query the vector DB per new submission (incremental: *new vs index*, never recompute all pairs), then run the sentence verification (cross-encoder re-ranker optional)
   and write report JSON to the store. Reports are rendered on demand from JSON.

**Vector storage & index.** Namespace/partition by `challenge_id` so each challenge's collection is independent (and templates are estimated per challenge). At 10^5 vectors an **exact Flat** index is
still fast (all-pairs ~ 10^5 x 10^5 x 384 ~ 4x10^12 FLOPs, minutes on one GPU/multicore) and has perfect recall; beyond ~10^6 vectors or with continuous inserts switch to **HNSW**
(M=16-32, efSearch 64-128; >=95-99 % recall, ~10-100x lower latency, ~1.5-2x memory) or **IVF-PQ** to compress 10x when memory-bound. Serve from **Qdrant / Milvus / pgvector (HNSW)** with payload filters
(`challenge_id`, modality, page/timestamps) so metadata stays with vectors; keep a Flat re-score of the top candidates to remove ANN error. Boilerplate document frequencies move to a global
per-challenge counter (Redis/MinHash) so the template discount is computed once, not per run; organisers can also register the official prompt explicitly.

**Cost / throughput / latency bottlenecks.** (1) ASR GPU-hours dominate cost (~$1-3 on spot GPUs for this workload) - mitigate with tiny/base for screening and re-run suspicious files on larger models;
(2) memory for HNSW (~10^6 x 384 x 4 B ~ 1.5 GB + graph) is modest, so the real bottleneck is candidate **verification** (sentence embeddings per candidate pair) - bound it with top-k, score
thresholds and caching; (3) external web search is rate-limit/cost bound - cache per sentence hash, search only the N most distinctive sentences, fall back to the local KB; (4) head-of-line blocking
from giant files - per-file size/duration caps and priority queues. Expected latency: text submission seconds end-to-end; 60 s video ~ 5-30 s depending on GPU; whole 10 k batch in well under a day
on a small autoscaled fleet (e.g. 2-4 GPU workers + 8-16 CPU workers). Observability: per-stage metrics, status dashboards, sampled human audit of false positives to re-tune thresholds. *These figures are
planning estimates, not measurements from this prototype.*

## Limitations
No OCR (scanned PDFs flagged), English only, no direction-of-copying inference, AI score is advisory, reference KB is small, sentence thresholds need per-embedder calibration, and the
shipped evaluation is small/synthetic (see `EVALUATION.md`).

## AI-assistance disclosure
This project (code, synthetic dataset text, documentation) was produced with the assistance of **Claude (Anthropic)**, an AI assistant, then executed, tested and iterated on (including fixing bugs surfaced by
tests and by inspecting reports). The author is responsible for understanding and being able to explain every design decision and line during a technical interview.
