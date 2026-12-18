# Batch integrity summary

Files processed: **17** | analysed: **12** | flagged/unreadable: **5** | runtime 17.7s

Engine: embedder `glove (glove-wiki-gigaword-100.gz+lex(alpha=0.65))`, index `faiss-flat-ip`, ASR `pocketsphinx`, AI detector `heuristic-stylometry`, reference docs 6.

| Document | Type | Status | Peer % | External % | AI % | Risk | Top peer source |
|---|---|---|---|---|---|---|---|
| pitch_01_reads_bravo_pdf.mp4 | video | OK | 100.0 | 0.0 | 0.0 | **HIGH** | submission_02_bravo_original.pdf |
| pitch_02_original.mp4 | video | OK | 0.0 | 0.0 | 0.0 | **LOW** | - |
| pitch_03_reads_reference.mp4 | video | OK | 0.0 | 100.0 | 0.0 | **HIGH** | - |
| pitch_04_silent.mp4 | video | SILENT | - | - | - | **UNVERIFIABLE** | - |
| pitch_05_no_audio_track.mp4 | video | NO_AUDIO_TRACK | - | - | - | **UNVERIFIABLE** | - |
| submission_01_alpha_original.pdf | pdf | OK | 9.8 | 0.0 | 3.4 | **LOW** | submission_11_ai_generated.docx |
| submission_02_bravo_original.pdf | pdf | OK | 100.0 | 0.0 | 4.8 | **HIGH** | submission_09_copy_of_bravo.docx |
| submission_03_external_copy.pdf | pdf | OK | 0.0 | 70.5 | 8.0 | **HIGH** | - |
| submission_04_heavy_format_original.pdf | pdf | OK | 0.0 | 0.0 | 3.5 | **LOW** | - |
| submission_05_scanned_image_only.pdf | pdf | NO_TEXT | - | - | - | **UNVERIFIABLE** | - |
| submission_06_empty.pdf | pdf | EMPTY | - | - | - | **UNVERIFIABLE** | - |
| submission_07_charlie_original.docx | docx | OK | 64.3 | 0.0 | 3.6 | **HIGH** | submission_08_charlie_paraphrase.docx |
| submission_08_charlie_paraphrase.docx | docx | OK | 70.0 | 0.0 | 3.6 | **HIGH** | submission_07_charlie_original.docx |
| submission_09_copy_of_bravo.docx | docx | OK | 100.0 | 0.0 | 4.8 | **HIGH** | submission_02_bravo_original.pdf |
| submission_10_delta_original.docx | docx | OK | 2.6 | 0.0 | 6.1 | **LOW** | submission_01_alpha_original.pdf |
| submission_11_ai_generated.docx | docx | OK | 3.1 | 0.0 | 99.3 | **MEDIUM** | submission_01_alpha_original.pdf |
| submission_12_corrupt.docx | docx | CORRUPT | - | - | - | **UNVERIFIABLE** | - |

## Pairwise overlap matrix
Cell = % of the **row** document's original text matched in the **column** document.

| Doc | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 | D11 | D12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 `pitch_01_reads_bravo_pdf.mp4` |  | . | . | . | 100.0 | . | . | . | . | 100.0 | . | . |
| D2 `pitch_02_original.mp4` | . |  | . | . | . | . | . | . | . | . | . | . |
| D3 `pitch_03_reads_reference.mp4` | . | . |  | . | . | . | . | . | . | . | . | . |
| D4 `submission_01_alpha_original.pdf` | . | . | . |  | . | . | . | . | . | . | 3.4 | 6.4 |
| D5 `submission_02_bravo_original.pdf` | 23.3 | . | . | . |  | . | . | . | . | 100.0 | . | . |
| D6 `submission_03_external_copy.pdf` | . | . | . | . | . |  | . | . | . | . | . | . |
| D7 `submission_04_heavy_format_original.pdf` | . | . | . | . | . | . |  | . | . | . | . | . |
| D8 `submission_07_charlie_original.docx` | . | . | . | . | . | . | . |  | 64.3 | . | . | . |
| D9 `submission_08_charlie_paraphrase.docx` | . | . | . | . | . | . | . | 70.0 |  | . | . | . |
| D10 `submission_09_copy_of_bravo.docx` | 23.3 | . | . | . | 100.0 | . | . | . | . |  | . | . |
| D11 `submission_10_delta_original.docx` | . | . | . | 2.6 | . | . | . | . | . | . |  | . |
| D12 `submission_11_ai_generated.docx` | . | . | . | 3.1 | . | . | . | . | . | . | . |  |
