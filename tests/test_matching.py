from integrity.config import Config
from integrity.embedder import TfidfHashEmbedder
from integrity.match_engine import MatchEngine, highlight, mark_templates
from integrity.models import Document
from integrity.textproc import build_chunks, sentences_from_pages

CFG = Config(embedder="tfidf")
A = ("The core competitive advantage relies on vertical integration of suppliers and component makers. "
     "Operating margins contracted by four percent over the third quarter because of supply chain disruption. "
     "We recommend acquiring a small drive unit specialist to secure the battery supply.")
B = ("Gardening requires patience and regular watering throughout the dry summer months of the year. "
     "Tomatoes grow best in warm sunny places with plenty of nutrients in the soil around them. "
     "Compost improves soil structure and feeds the beneficial organisms that live underground.")


def mk(name, text, page=1):
    d = Document(doc_id=name, path=name, modality="text")
    d.sentences = sentences_from_pages(name, [(page, text)])
    d.chunks = build_chunks(name, d.sentences, CFG)
    return d


def engine(docs):
    cfg = Config(embedder="tfidf")
    return MatchEngine(docs, TfidfHashEmbedder(), cfg, exclude_same_doc=True)


def test_self_match_is_excluded_and_copy_is_found():
    a, b, c = mk("a.txt", A), mk("b.txt", B), mk("c.txt", A, page=3)
    eng = engine([a, b, c])
    r = eng.match(a)
    assert set(r.pair_words) == {"c.txt"}            # never matches itself, ignores unrelated b
    assert r.percentage == 100.0
    assert r.passages[0].t_sents[0].page == 3        # provenance carried through


def test_unrelated_documents_do_not_match():
    a, b = mk("a.txt", A), mk("b.txt", B)
    assert engine([a, b]).match(a).percentage == 0.0


def test_template_sentences_shared_by_many_docs_are_discounted():
    prompt = "Participants must assess the attractiveness of the segment and recommend whether to build or partner."
    docs = [mk(f"d{i}.txt", prompt + " " + t) for i, t in enumerate([A, B, "Totally different words about sailing boats and rivers in winter."])]
    flagged = mark_templates(docs, CFG)
    assert prompt in flagged
    r = engine(docs).match(docs[0])
    assert r.pair_words == {} and r.template_words > 0


def test_highlight_marks_shared_runs():
    qa, mb, shared = highlight("the quick brown fox jumps over", "a quick brown fox leaps over")
    assert "**quick brown fox**" in qa and "**quick brown fox**" in mb and shared
