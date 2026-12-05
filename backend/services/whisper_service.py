"""Speech to text with a multilingual Whisper model (openai-whisper or faster-whisper)."""
import os, tempfile, time, importlib.util
import config

_model = None

HINTS = {
    "te": "వృద్ధాప్య పెన్షన్, వితంతు పెన్షన్, దివ్యాంగుల పెన్షన్, అర్హత, పత్రాలు, దరఖాస్తు.",
    "en": "Old age pension, widow pension, disability pension, eligibility, documents, apply.",
}


def engine():
    if importlib.util.find_spec("whisper"):
        return "openai-whisper"
    if importlib.util.find_spec("faster_whisper"):
        return "faster-whisper"
    return None


def transcribe(data: bytes, lang_hint=None):
    global _model
    e = engine()
    if not e:
        raise RuntimeError("Whisper is not installed. Run: pip install openai-whisper (and install ffmpeg).")
    if config.WHISPER_MODEL.endswith(".en"):
        raise RuntimeError("WHISPER_MODEL must be multilingual (no .en suffix).")

    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as f:
        f.write(data)
        path = f.name

    start = time.perf_counter()
    options = dict(
        language=lang_hint,
        task="transcribe",
        temperature=0,
        beam_size=5,
        condition_on_previous_text=False,
        initial_prompt=HINTS.get(lang_hint),
    )

    try:
        if e == "openai-whisper":
            import whisper
            _model = _model or whisper.load_model(config.WHISPER_MODEL)
            result = _model.transcribe(path, fp16=False, **options)
            text, language = result["text"].strip(), result.get("language")
        else:
            from faster_whisper import WhisperModel
            _model = _model or WhisperModel(config.WHISPER_MODEL, compute_type="int8")
            segments, info = _model.transcribe(path, **options)
            text = " ".join(s.text for s in segments).strip()
            language = info.language

        print("MODEL:", config.WHISPER_MODEL, "| LANGUAGE:", lang_hint)
        print("WHISPER HEARD:", text)
        print("WHISPER TIME:", round(time.perf_counter() - start, 2), "seconds")
        return text, language
    finally:
        os.unlink(path)