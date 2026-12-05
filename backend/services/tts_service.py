"""Text to speech: edge-tts or gTTS (both online). Returns None so the browser voice is used instead."""
import asyncio, base64, io, importlib.util, re
import config
from utils.language import LANGUAGES

def engine():
    if config.TTS_ENGINE == "browser": return None
    for name, mod in (("edge", "edge_tts"), ("gtts", "gtts")):
        if config.TTS_ENGINE in ("auto", name) and importlib.util.find_spec(mod): return name
    return None

def speakable(text): return re.sub(r"https?://\S+", "", text)[:1500]

async def synthesize(text, lang):
    e = engine()
    if not e: return None
    try:
        if e == "edge":
            import edge_tts
            buf = b""
            async for c in edge_tts.Communicate(speakable(text), LANGUAGES[lang]["tts_voice"], rate="-10%").stream():
                if c["type"] == "audio": buf += c["data"]
        else:
            def run():
                from gtts import gTTS
                b = io.BytesIO(); gTTS(speakable(text), lang=lang, slow=False).write_to_fp(b); return b.getvalue()
            buf = await asyncio.to_thread(run)
        return "data:audio/mpeg;base64," + base64.b64encode(buf).decode() if buf else None
    except Exception as ex:
        print("TTS failed:", type(ex).__name__); return None
