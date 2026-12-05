import os, sys, tempfile, pathlib
os.environ["SAHAYAK_RUNTIME"] = tempfile.mkdtemp(); os.environ["LLM_PROVIDER"] = "none"; os.environ["ADMIN_TOKEN"] = ""; os.environ["TTS_ENGINE"] = "browser"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import pytest
from services import document_service as ds, rag_service as rag
from database import models
from database.chroma_db import store
from routes.eligibility import evaluate
from utils.language import redact
ds.ensure_seeded()

def ask(q, lang, sid=None): return rag.answer(q, lang, sid)

def test_telugu_conversation():
    a = ask("నాకు వృద్ధాప్య పెన్షన్ ఎలా వస్తుంది?", "te")
    assert a["evidence_found"] and a["scheme_ids"][0] == "ap-old-age" and "సచివాలయం" in a["answer"]
    sid = a["session_id"]
    assert "60" in ask("నాకు పెన్షన్ పొందడానికి ఎంత వయస్సు ఉండాలి?", "te", sid)["answer"]
    assert "ఆధార్" in ask("ఏ ఏ పత్రాలు అవసరం?", "te", sid)["answer"]
    w = ask("నేను ఎక్కడ దరఖాస్తు చేయాలి?", "te", sid)
    assert "sspensions.ap.gov.in" in w["answer"] and "ap-old-age" in w["scheme_ids"]

def test_english_conversation():
    a = ask("What pension schemes are available for senior citizens?", "en")
    assert "4,000" in a["answer"] and a["sources"]
    sid = a["session_id"]
    assert "Aadhaar" in ask("What documents are required?", "en", sid)["answer"]
    assert "60" in ask("How do I check my eligibility?", "en", sid)["answer"]
    assert "secretariat" in ask("Where can I apply?", "en", sid)["answer"]

def test_retrieval_matches_scheme_and_sources_official():
    for q, i in [("widow pension amount", "ap-widow"), ("disability pension documents", "ap-disability"), ("ayushman card", "pmjay-70"), ("ration rice", "nfsa")]:
        r = ask(q, "en")
        assert i in r["scheme_ids"], q
        assert r["retrieved"] and all(ds.is_official(s["url"]) for s in r["sources"])

@pytest.mark.parametrize("q,lang", [("What is the farmer loan waiver amount?", "en"), ("రైతు పెన్షన్ ఎంత?", "te"), ("Who won the cricket match?", "en")])
def test_missing_information(q, lang):
    first = ask("old age pension", "en")
    r = ask(q, lang, first["session_id"])
    assert r["status"] == "unverified" and not r["sources"]

def test_clarify_and_privacy():
    assert ask("pension", "en")["status"] == "clarify"
    assert ask("check my status", "en")["status"] == "refused"
    assert "1234" not in redact("my aadhaar 1234 5678 9012")

def test_eligibility():
    s = models.BY_ID["ap-old-age"]
    assert evaluate(s, 65, "AP", "yes", {})["result"] == "eligible"
    assert evaluate(s, 50, "AP", "yes", {})["result"] == "not_eligible"
    assert evaluate(s, 65, "AP", None, {})["result"] == "more_info"

def test_official_urls_only():
    for u in ["http://ap.gov.in/x", "https://evil.com/a.gov.in", "https://gov.in.evil.com", "https://127.0.0.1/"]:
        assert not ds.is_official(u)

def test_pdf_ingest_and_delete():
    from reportlab.pdfgen import canvas
    import io
    b = io.BytesIO(); c = canvas.Canvas(b)
    c.drawString(40, 800, "TEST FIXTURE document about a sample welfare circular for automated testing only.")
    c.drawString(40, 780, "It checks text extraction, chunking, embedding and deletion of uploaded files."); c.save()
    before = store.count()
    d = ds.add("pdf", "https://example.ap.gov.in/t.pdf", "Test fixture", "Test", "2026-01-01", data=b.getvalue())
    assert d["status"] == "ready" and store.count() > before
    ds.delete(d["id"]); assert store.count() == before
    ds.rebuild(); assert store.count() == before

def test_llm_invented_number_rejected():
    assert not rag.numbers_supported("You get Rs 9,999", "Rs 4,000")
