import asyncio
from services import whisper_service
from utils.language import detect_language
from routes.common import ApiError, upload
from routes.chat import respond
from routes.analytics import record_stt

async def voice(request):
    audio, form = await upload(request, "audio")
    lang = form.get("language", "te")
    try:
        text, detected = await asyncio.to_thread(whisper_service.transcribe, audio, lang if lang in ("te", "en") else None)
    except RuntimeError as e:
        raise ApiError(503, str(e))
    except Exception:
        record_stt(False); raise ApiError(422, "Could not read that recording.")
    record_stt(bool(text))
    if not text: raise ApiError(422, "I did not hear any words. Please try again.")
    result = await respond(text, lang, form.get("session_id") or None, "voice")
    result.update(transcript=result["question"], detected_language=detected or detect_language(text))
    return result

ROUTES = [("POST", "/api/voice", voice)]
