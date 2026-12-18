# Integrity report - `submission_03_external_copy.pdf`

**Overall risk: HIGH**  (combined score 71.7/100)  | modality: pdf | status: OK

| Signal | Value |
|---|---|
| Internal peer similarity | **0.0%** |
| External (reference KB) similarity | **70.5%** |
| AI-generated probability | **8.0%** |

## Why
No passages matched any other submission above the similarity threshold. 70.5% overlaps the external reference knowledge base (electric_bicycle_market.txt, vertical_integration.txt). 150 words of shared template/boilerplate (e.g. the case prompt) were excluded from scoring, so they do not count as copying. AI-generated likelihood 8.0% (heuristic-stylometry, confidence: low; sentence-length variation 0.328; 0.0 LLM-typical phrases/100 words; 0% sentences open with a stock transition). This is a probabilistic indicator, not proof. Overall risk HIGH (combined score 71.7/100).

## Peer matches (document <-> document)
None.

## Multimodal matches (document <-> video transcript)
None.

## External reference matches
### 1. `vertical_integration.txt` - verbatim (similarity 1.0, lexical overlap 1.0)
*Location:* query p.2  <->  source p.1

| This submission | Matching source |
|---|---|
| **Vertical integration is a strategy in which a company owns or controls several stages of its production and distribution chain instead of relying on independent suppliers and distributors. Backward integration moves the firm toward its inputs, for example a manufacturer that acquires a component supplier. Forward integration moves toward the customer, for example a producer that opens its own retail stores. Proponents argue that integration reduces transaction costs, secures supply and allows firms to capture profit at more than one stage. Critics point out that it raises capital requirements, reduces flexibility and can leave a firm locked into obsolete technology.** | **Vertical integration is a strategy in which a company owns or controls several stages of its production and distribution chain instead of relying on independent suppliers and distributors. Backward integration moves the firm toward its inputs, for example a manufacturer that acquires a component supplier. Forward integration moves toward the customer, for example a producer that opens its own retail stores. Proponents argue that integration reduces transaction costs, secures supply and allows firms to capture profit at more than one stage. Critics point out that it raises capital requirements, reduces flexibility and can leave a firm locked into obsolete technology.** |

**Bold** = words shared by both passages.

### 2. `electric_bicycle_market.txt` - verbatim (similarity 1.0, lexical overlap 1.0)
*Location:* query p.2  <->  source p.1

| This submission | Matching source |
|---|---|
| **The electric bicycle market has grown rapidly in Europe over the past decade, driven by urban congestion, rising fuel costs and public subsidies for low-emission transport. Pedal-assist models, which provide motor power only while the rider is pedalling, dominate sales because they are legally treated as ordinary bicycles in most European countries up to a speed of 25 kilometres per hour. Germany, the Netherlands and France are the largest national markets. Early adopters were mostly older riders seeking easier commuting, but mountain, gravel and cargo variants have widened the customer base.** | **The electric bicycle market has grown rapidly in Europe over the past decade, driven by urban congestion, rising fuel costs and public subsidies for low-emission transport. Pedal-assist models, which provide motor power only while the rider is pedalling, dominate sales because they are legally treated as ordinary bicycles in most European countries up to a speed of 25 kilometres per hour. Germany, the Netherlands and France are the largest national markets. Early adopters were mostly older riders seeking easier commuting, but mountain, gravel and cargo variants have widened the customer base.** |

**Bold** = words shared by both passages.

## Discounted template / boilerplate
150 words (7 sentences) shared by many submissions were ignored. Example:
> Aurora Cycles is a mid-sized European bicycle manufacturer with annual revenue of 180 million euros, 62 percent of which comes from premium road and gravel bikes.  _(appears in 9 documents)_

---
_Engine: glove (glove-wiki-gigaword-100.gz+lex(alpha=0.65)), index faiss-flat-ip, ASR pocketsphinx, AI detector heuristic-stylometry_