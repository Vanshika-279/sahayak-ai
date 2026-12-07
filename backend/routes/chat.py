import time
import asyncio

from services import rag_service, tts_service
from routes.common import ApiError, body
from routes.analytics import record


async def respond(question, lang, session_id, channel, speak=True):
    """Send every message through the RAG/conversation pipeline."""

    start = time.perf_counter()

    # rag_service decides whether this is general conversation
    # or a government-scheme question requiring verified evidence.
    result = await asyncio.to_thread(
        rag_service.answer,
        question,
        lang,
        session_id
    )

    print(
        f"RAG/CONVERSATION TIME: "
        f"{time.perf_counter() - start:.2f} seconds"
    )

    # Generate speech only when the caller requests it.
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
