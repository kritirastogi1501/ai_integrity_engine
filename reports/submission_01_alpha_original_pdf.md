# Integrity report - `submission_01_alpha_original.pdf`

**Overall risk: LOW**  (combined score 11.3/100)  | modality: pdf | status: OK

| Signal | Value |
|---|---|
| Internal peer similarity | **9.8%** |
| External (reference KB) similarity | **0.0%** |
| AI-generated probability | **3.4%** |

## Why
9.8% of this document's original text overlaps other submissions - main sources: submission_11_ai_generated.docx (6.4% of this document; DOCX), submission_10_delta_original.docx (3.4% of this document; DOCX). Match types: paraphrase. Cross-modal overlaps (document <-> video) are listed under 'multimodal_matches'. 150 words of shared template/boilerplate (e.g. the case prompt) were excluded from scoring, so they do not count as copying. AI-generated likelihood 3.4% (heuristic-stylometry, confidence: low; sentence-length variation 0.431; 0.0 LLM-typical phrases/100 words; 6% sentences open with a stock transition). This is a probabilistic indicator, not proof. Overall risk LOW (combined score 11.3/100).

## Peer matches (document <-> document)
### 1. `submission_11_ai_generated.docx` - paraphrase (similarity 0.536, lexical overlap 0.0)
*Location:* query p.2  <->  source p.1  
*Note:* matched DOCX page is estimated (~450 words/page; no fixed pagination)

| This submission | Matching source |
|---|---|
| We therefore treat the segment as attractive in size, but only moderately attractive for Aurora's specific position. | Therefore, the market can be considered highly attractive. |

**Bold** = words shared by both passages.

### 2. `submission_10_delta_original.docx` - paraphrase (similarity 0.445, lexical overlap 0.0)
*Location:* query p.2  <->  source p.1  
*Note:* matched DOCX page is estimated (~450 words/page; no fixed pagination)

| This submission | Matching source |
|---|---|
| We recommend a partnership rather than building or acquiring. | We therefore recommend a staged build. |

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