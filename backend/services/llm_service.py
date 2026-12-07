
"""LLM service: direct Ollama REST or Gemini REST."""

import time
import requests
import config
from utils import prompts


def provider():
    if config.LLM_PROVIDER == "gemini" and config.GEMINI_API_KEY:
        return "gemini"
    if config.LLM_PROVIDER == "ollama":
        return "ollama"
    return "none"


def clean(text):
    """Remove formatting symbols that clutter the screen and speech."""
    text = text.replace("**", "").replace("*", "•").replace("#", "")
    return text.strip() or None


def _ollama(system, user):
    start = time.perf_counter()

    response = requests.post(
        config.OLLAMA_URL.rstrip("/") + "/api/chat",
        timeout=(5, 180),
        json={
            "model": config.OLLAMA_MODEL,
            "stream": False,
            "keep_alive": "30m",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "options": {
                "temperature": 0.1,
                "repeat_penalty": 1.15,
                "num_predict": 600,
                "num_ctx": 4096,
            },
        },
    )

    response.raise_for_status()
    result = response.json()
    reason = result.get("done_reason", "unknown")

    print(
        "OLLAMA TIME:",
        round(time.perf_counter() - start, 2),
        "seconds | FINISH:",
        reason,
    )

    if reason == "length":
        return None

    return clean(result["message"]["content"])


def _gemini(system, user):
    start = time.perf_counter()

    response = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent",
        headers={"x-goog-api-key": config.GEMINI_API_KEY},
        timeout=(5, 60),
        json={
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 2048,
            },
        },
    )

    if not response.ok:
        print("GEMINI ERROR:", response.status_code, response.text[:300])

    response.raise_for_status()

    candidate = response.json()["candidates"][0]
    reason = candidate.get("finishReason")

    print(
        "GEMINI TIME:",
        round(time.perf_counter() - start, 2),
        "seconds | FINISH:",
        reason,
    )

    if reason != "STOP":
        return None

    parts = candidate["content"]["parts"]

    return clean(
        "".join(
            p.get("text", "")
            for p in parts
            if not p.get("thought")
        )
    )


def generate(question, evidence, history, language):
    """Generate an evidence-grounded scheme answer."""
    selected = provider()

    if selected == "none":
        return None

    system = prompts.SYSTEM.format(language=language)

    user = prompts.USER.format(
        history=history or "-",
        evidence=evidence,
        question=question,
    )

    return _generate(system, user, selected)


def generate_conversation(question, history, language):
    """Generate a natural conversational answer without RAG evidence."""
    selected = provider()

    if selected == "none":
        return None

    system = prompts.CONVERSATION_SYSTEM.format(language=language)

    user = prompts.CONVERSATION_USER.format(
        history=history or "-",
        question=question,
    )

    return _generate(system, user, selected)


def _generate(system, user, selected):
    """Shared generation function for both modes."""
    try:
        if selected == "ollama":
            return _ollama(system, user)

        return _gemini(system, user)

    except Exception as error:
        print(
            "LLM failed, using fallback answer:",
            type(error).__name__,
            str(error)[:200],
        )
        return None
