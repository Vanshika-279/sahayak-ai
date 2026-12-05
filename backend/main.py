"""Sahayak AI backend. Runs on FastAPI; falls back to plain Starlette (FastAPI's base) if FastAPI is absent."""
from contextlib import asynccontextmanager
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware
import config
from database.chroma_db import store
from services import document_service, llm_service, whisper_service, tts_service
from services.embedding_service import embedder
from routes import chat, voice, schemes, eligibility, analytics, documents, demo_pension
from routes.common import ApiError

@asynccontextmanager
async def lifespan(app):
    document_service.ensure_seeded(); yield

async def health(request):
    return {"ok": True, "vector_store": store.name, "chunks": store.count(), "embeddings": embedder.name,
            "llm": llm_service.provider(), "whisper": whisper_service.engine(), "tts": tts_service.engine()}

def wrap(handler):
    async def endpoint(request: Request):
        try: return JSONResponse(await handler(request))
        except ApiError as e: return JSONResponse({"detail": e.message}, status_code=e.status)
    endpoint.__name__ = handler.__name__
    return endpoint

ALL = [("GET", "/api/health", health)] + [r for m in (chat, voice, schemes, eligibility, analytics, documents, demo_pension) for r in m.ROUTES]

try:
    from fastapi import FastAPI
    app = FastAPI(title="Sahayak AI", lifespan=lifespan)
    for method, path, h in ALL: app.add_api_route(path, wrap(h), methods=[method], name=f"{h.__module__}.{h.__name__}")
    FRAMEWORK = "fastapi"
except ImportError:
    from starlette.applications import Starlette
    from starlette.routing import Route
    app = Starlette(lifespan=lifespan, routes=[Route(p, wrap(h), methods=[m]) for m, p, h in ALL])
    FRAMEWORK = "starlette"
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])

if __name__ == "__main__":
    import uvicorn
    print("Framework:", FRAMEWORK)
    uvicorn.run(app, host="127.0.0.1", port=8000)
