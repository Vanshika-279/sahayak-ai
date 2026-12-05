"""Live metrics from this installation, plus separately labelled synthetic demo analytics."""
import time, random, datetime as dt
from collections import Counter
from database import models
from utils import language as L
from routes.common import require_admin

def record(r, channel):
    row = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "channel": channel, "session": r["session_id"][:8],
           "topics": L.detect_topics(r["question"]) or sorted({models.BY_ID[i]["category"] for i in r["scheme_ids"]}),
           **{k: r[k] for k in ("question", "answer", "language", "status", "evidence_found", "sources", "retrieved", "scheme_ids", "response_ms", "answer_mode")}}
    models.update("log.json", [], lambda log: (log.append(row), log.__delitem__(slice(0, -500))))

def record_stt(ok):
    models.update("stt.json", {"ok": 0, "fail": 0}, lambda s: s.__setitem__("ok" if ok else "fail", s["ok" if ok else "fail"] + 1))

def pct(a, b): return round(100 * a / b, 1) if b else None

def live():
    log = models.load("log.json", []); stt = models.load("stt.json", {"ok": 0, "fail": 0})
    asked = [r for r in log if r["status"] in ("answered", "unverified")]
    days = Counter(r["time"][:10] for r in log)
    return {"conversations": len({r["session"] for r in log}), "queries": len(log),
            "voice_queries": sum(r["channel"] == "voice" for r in log),
            "telugu": sum(r["language"] == "te" for r in log), "english": sum(r["language"] == "en" for r in log),
            "top_schemes": [{"name": models.BY_ID[i]["name"]["en"], "count": c} for i, c in Counter(i for r in log for i in r["scheme_ids"]).most_common(5)],
            "retrieval_rate": pct(sum(r["evidence_found"] for r in asked), len(asked)),
            "avg_response_ms": round(sum(r["response_ms"] for r in log) / len(log)) if log else None,
            "stt_success_rate": pct(stt["ok"], stt["ok"] + stt["fail"]),
            "topics": [{"name": k, "count": v} for k, v in Counter(t for r in log for t in r["topics"]).most_common()],
            "daily": [{"date": d, "count": c} for d, c in sorted(days.items())[-14:]]}

def demo():
    rnd = random.Random(7); today = dt.date.today()
    daily = [{"date": str(today - dt.timedelta(days=13 - i)), "count": rnd.randint(55, 130)} for i in range(14)]
    total = sum(d["count"] for d in daily); te = int(total * .78); voice = int(total * .71)
    return {"conversations": int(total * .46), "queries": total, "voice_queries": voice, "telugu": te, "english": total - te,
            "top_schemes": [{"name": models.BY_ID[i]["name"]["en"], "count": c} for i, c in (("ap-old-age", 412), ("ap-widow", 188), ("pmjay-70", 141), ("ap-disability", 97), ("nfsa", 63))],
            "retrieval_rate": 86.4, "avg_response_ms": 2300, "stt_success_rate": 91.2,
            "topics": [{"name": n, "count": c} for n, c in (("old_age", 520), ("widow", 210), ("health", 180), ("disability", 120), ("food", 75))], "daily": daily}

async def summary(request):
    require_admin(request)
    if request.query_params.get("mode") == "demo": return {"is_demo": True, **demo()}
    return {"is_demo": False, **live()}

async def rag_log(request):
    require_admin(request)
    return list(reversed(models.load("log.json", [])))[:50]

ROUTES = [("GET", "/api/analytics", summary), ("GET", "/api/analytics/rag", rag_log)]
