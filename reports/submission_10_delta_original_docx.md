# Integrity report - `submission_10_delta_original.docx`

**Overall risk: LOW**  (combined score 5.6/100)  | modality: docx | status: OK

| Signal | Value |
|---|---|
| Internal peer similarity | **2.6%** |
| External (reference KB) similarity | **0.0%** |
| AI-generated probability | **6.1%** |

## Why
2.6% of this document's original text overlaps other submissions - main sources: submission_01_alpha_original.pdf (2.6% of this document; PDF). Match types: paraphrase. Cross-modal overlaps (document <-> video) are listed under 'multimodal_matches'. 150 words of shared template/boilerplate (e.g. the case prompt) were excluded from scoring, so they do not count as copying. AI-generated likelihood 6.1% (heuristic-stylometry, confidence: low; sentence-length variation 0.346; 0.0 LLM-typical phrases/100 words; 0% sentences open with a stock transition). This is a probabilistic indicator, not proof. Overall risk LOW (combined score 5.6/100).

## Peer matches (document <-> document)
### 1. `submission_01_alpha_original.pdf` - paraphrase (similarity 0.445, lexical overlap 0.0)
*Location:* query p.1  <->  source p.2

| This submission | Matching source |
|---|---|
| We therefore recommend a staged build. | We recommend a partnership rather than building or acquiring. |

**Bold** = words shared by both passages.

## Multimodal matches (document <-> video transcript)
None.

## External reference matches
None.

## Discounted template / boilerplate
150 words (7 sentences) shared by many submissions were ignored. Example:
> Aurora Cycles is a mid-sized European bicycle manufacturer with annual revenue of 180 million euros, 62 percent of which comes from premium road and gravel bikes.  _(appears in 9 documents)_

---
_Engine: glove (glove-wiki-gigaword-100.gz+lex(alpha=0.65)), index faiss-flat-ip, ASR pocketsphinx, AI detector heuristic-stylometry_