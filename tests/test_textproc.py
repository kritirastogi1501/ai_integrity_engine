from integrity.config import Config
from integrity.models import Sentence
from integrity.textproc import build_chunks, normalize_text, sentences_from_timed, split_sentences


def test_sentence_split_handles_decimals_abbreviations_and_list_numbers():
    t = "Margins fell 4.2% in Q3, e.g. due to costs. Dr. Smith agreed. 1. Market sizing\n\nNext paragraph here."
    s = split_sentences(t)
    assert s[0].startswith("Margins fell 4.2%") and s[0].endswith("costs.")
    assert any(x.startswith("Dr. Smith agreed") for x in s)
    assert not any(x == "1." for x in s)


def test_normalize_dehyphenates_and_fixes_ligatures():
    assert normalize_text("sup-\nply of \ufb01ne \u201cquotes\u201d") == 'supply of fine "quotes"'


def test_chunks_overlap_and_keep_metadata():
    cfg = Config(chunk_tokens=30, chunk_overlap=10, min_chunk_tokens=5)
    sents = [Sentence(i, "d", " ".join(f"w{i}_{j}" for j in range(10)) + ".", page=1 + i // 5) for i in range(20)]
    ch = build_chunks("d", sents, cfg)
    assert len(ch) > 3
    assert ch[1].sent_start < ch[0].sent_end + 1            # overlapping windows
    assert ch[-1].sent_end == 19                             # full coverage
    assert ch[0].page_start == 1 and ch[-1].page_end == 4    # page provenance preserved


def test_timed_segments_interpolate_timestamps():
    s = sentences_from_timed("v", [(10.0, 20.0, "First sentence here. Second sentence follows.")])
    assert len(s) == 2 and s[0].t_start == 10.0 and abs(s[1].t_end - 20.0) < 1e-6 and s[0].t_end <= s[1].t_start + 1e-6
