
import time
import asyncio

from services import rag_service, tts_service
from routes.common import ApiError, body
from routes.analytics import record


GREETINGS = {
    "hi",
    "hello",
    "hey",
    "hii",
    "hiii",
    "good morning",
    "good afternoon",
    "good evening",
    "namaste",
    "నమస్కారం",
    "హలో",
    "హాయ్",
    "నమస్తే"
}


INTRO_QUESTIONS = {
    "what is your name": "name",
    "who are you": "name",
    "tell me your name": "name",
    "how can you help me": "help",
    "what can you do": "help",
    "how do you help": "help",
    "what is your purpose": "help",
    "మీ పేరు ఏమిటి": "name",
    "మీరు ఎవరు": "name",
    "మీరు నాకు ఎలా సహాయం చేస్తారు": "help",
    "మీరు ఏమి చేయగలరు": "help"
}


def normalize(question):
    return question.strip().lower().rstrip("!.,? ")


def is_greeting(question):
    return normalize(question) in GREETINGS


def get_intro_answer(question, lang):
    intent = INTRO_QUESTIONS.get(normalize(question))

    if not intent:
        return None

    if intent == "name":
        if lang == "te":
            return (
                "నా పేరు సహాయక్ AI. "
                "నేను ప్రభుత్వ సంక్షేమ పథకాల గురించి "
                "సమాచారం అందించే సహాయకుడిని."
            )

        return (
            "My name is Sahayak AI. "
            "I help people understand government welfare schemes."
        )

    if intent == "help":
        if lang == "te":
            return (
                "నేను ప్రభుత్వ పథకాలు, వృద్ధాప్య పెన్షన్, "
                "వితంతు పెన్షన్, ఆరోగ్య పథకాలు, అర్హతలు "
                "మరియు దరఖాస్తు విధానాల గురించి వివరించగలను. "
                "మీకు ఏ సమాచారం కావాలో అడగండి."
            )

        return (
            "I can help you understand government welfare schemes, "
            "pension eligibility, required documents, application "
            "procedures, healthcare benefits and other available schemes. "
            "Just ask me a question!"
        )

    return None


async def respond(question, lang, session_id, channel, speak=True):
    start = time.perf_counter()

    # Handle greetings and introduction questions directly.
    intro_answer = get_intro_answer(question, lang)

    if is_greeting(question) or intro_answer:

        if intro_answer:
            answer = intro_answer
            answer_mode = "introduction"

        elif lang == "te":
            answer = (
                "నమస్కారం! నేను సహాయక్ AI. "
                "మీకు ప్రభుత్వ పథకాలు, పెన్షన్ లేదా "
                "అర్హతల గురించి ఏమైనా సహాయం కావాలా?"
            )
            answer_mode = "greeting"

        else:
            answer = (
                "Hello! I am Sahayak AI. "
                "How can I help you with government schemes, "
                "pensions, or eligibility?"
            )
            answer_mode = "greeting"

        result = {
            "answer": answer,
            "language": lang,
            "audio": None,
            "session_id": session_id or "greeting-session",
            "question": question,
            "scheme_ids": [],
            "status": "answered",
            "evidence_found": False,
            "sources": [],
            "retrieved": [],
            "response_ms": 0,
            "answer_mode": answer_mode
        }

        if speak:
            result["audio"] = await tts_service.synthesize(
                answer, lang
            )

        result["response_ms"] = round(
            (time.perf_counter() - start) * 1000
        )

        record(result, channel)

        print(
            f"INTRO/GREETING RESPONSE TIME: "
            f"{time.perf_counter() - start:.2f} seconds"
        )

        return result

    # Existing RAG pipeline for normal questions.
    result = await asyncio.to_thread(
        rag_service.answer,
        question,
        lang,
        session_id
    )

    print(
        f"RAG TIME: {time.perf_counter() - start:.2f} seconds"
    )

    tts_start = time.perf_counter()

    result["audio"] = (
        await tts_service.synthesize(
            result["answer"],
            result["language"]
        )
        if speak else None
    )

    print(
        f"TTS TIME: {time.perf_counter() - tts_start:.2f} seconds"
    )

    record(result, channel)

    print(
        f"TOTAL TIME: {time.perf_counter() - start:.2f} seconds"
    )

    return result


async def chat(request):
    d = await body(request)

    q = str(d.get("question", "")).strip()

    if not q:
        raise ApiError(400, "Please type a question.")

    return await respond(
        q,
        d.get("language", "te"),
        d.get("session_id"),
        "text",
        d.get("speak", True)
    )


async def forget(request):
    rag_service.SESSIONS.pop(
        request.path_params["session_id"],
        None
    )

    return {"cleared": True}


ROUTES = [
    ("POST", "/api/chat", chat),
    ("DELETE", "/api/chat/{session_id}", forget)
]
