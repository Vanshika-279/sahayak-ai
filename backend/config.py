"""Central settings, read from environment variables (.env)."""
import os, pathlib
BASE = pathlib.Path(__file__).resolve().parent

def _load_env():
    f = BASE / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())
_load_env()
env = os.environ.get
DATA = BASE / "data"
RUNTIME = pathlib.Path(env("SAHAYAK_RUNTIME", str(BASE / "runtime")))
RUNTIME.mkdir(parents=True, exist_ok=True)
LLM_PROVIDER = env("LLM_PROVIDER", "none").lower()   # gemini | ollama | none
GEMINI_API_KEY = env("GEMINI_API_KEY", "")
GEMINI_MODEL = env("GEMINI_MODEL", "gemini-2.5-flash")
OLLAMA_URL = env("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = env("OLLAMA_MODEL", "llama3.1")
WHISPER_MODEL = env("WHISPER_MODEL", "small")        # multilingual: never use *.en
EMBEDDING_MODEL = env("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
TTS_ENGINE = env("TTS_ENGINE", "auto")               # auto | edge | gtts | browser
ADMIN_TOKEN = env("ADMIN_TOKEN", "")
CORS_ORIGINS = env("CORS_ORIGINS", "http://localhost:5173").split(",")
MAX_UPLOAD = 10 * 1024 * 1024
