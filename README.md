# Sahayak AI
Voice-based help (Telugu and English) on pension, health and food schemes for elderly citizens.

## Run locally
Needs Python 3.10-3.12 (recommended for Whisper/torch), Node 20+, and ffmpeg.

Backend (terminal 1):

    cd backend
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt  # large: includes torch
    cp .env.example .env             # Windows: copy .env.example .env
    python main.py                   # http://127.0.0.1:8000

Frontend (terminal 2):

    cd frontend
    npm install
    npm run dev                      # http://localhost:5173   (admin: /#/admin)

First start downloads the embedding model; first voice question downloads Whisper.
Check `http://127.0.0.1:8000/api/health`. It should show chromadb, sentence-transformers, a Whisper engine and a TTS engine.

## LLM
* `LLM_PROVIDER=none` (default): answers are assembled from the verified scheme catalogue.
* `gemini`: set `GEMINI_API_KEY`. `ollama`: run `ollama pull llama3.1`. If the model name is unavailable, change it in `.env`.
* With an LLM, answers containing numbers absent from the evidence are discarded (a basic check, not a full fact check).
* Without an LLM, uploaded documents appear in retrieval and monitoring but do not change answer wording. To change catalogue facts, edit `scripts/build_schemes.py`, run it, then delete `backend/runtime/`.

## Modules
| Path | Purpose |
|---|---|
| `main.py` | App, routing, startup ingestion (FastAPI; Starlette fallback) |
| `routes/` | chat, voice, schemes, eligibility, analytics, documents, demo_pension |
| `services/rag_service.py` | Conversation memory, retrieval, evidence gate, answers |
| `services/whisper_service.py` | Multilingual speech to text |
| `services/tts_service.py` | edge-tts or gTTS (both online services); browser voice otherwise |
| `services/llm_service.py` | Gemini/Ollama through LangChain, REST fallback |
| `services/embedding_service.py`, `database/chroma_db.py` | Embeddings and ChromaDB, each with a lightweight fallback |
| `services/document_service.py` | PDF/web extraction, cleaning, chunking, ingestion |
| `utils/language.py` | Languages and keywords |
| `data/` | Scheme catalogue, sample documents (our summaries), synthetic pension records |
| `frontend/src/pages/` | Home/Assistant, Schemes, Eligibility, PensionStatus, Dashboard, Analytics, Documents |

Adding a language: add it to `utils/language.py` (including topic and intent words), `services/text.js`, catalogue translations, and the few Telugu/English message dictionaries in `rag_service.py` and `eligibility.py`.

## Tests
    cd backend
    pytest -q tests/test_pipeline.py
    python tests/test_api.py          # with a freshly started server (empty runtime/), no ADMIN_TOKEN

## What has and has not been tested
Tested (fallback components, Starlette, no LLM): sample questions as text in both languages, follow-ups, source domains, missing information, eligibility, PDF ingestion, API, and browser screens (with placeholder icons and charts).

NOT tested: FastAPI, Whisper (Telugu or English audio), ChromaDB, Sentence Transformers, LangChain, Gemini, Ollama, edge-tts/gTTS audio, adding a live web URL, `npm install`/Vite, Recharts and Lucide rendering.

Manual checks after install: record the four Telugu and four English questions; listen to Telugu playback; open Voice analytics; add one official URL.
The similarity thresholds in `embedding_service.py` should be tuned once real embeddings are in use.

## Verify before real use (facts checked 3 December 2026)
* AP amounts: G.O.Ms.No.43. AP age and exclusion rules: an older portal page; confirm them.
* Fully disabled rate: the order says Rs 15,000, a district page says Rs 10,000.
* NTR Vaidya Seva limit: the district page gives both Rs 5 lakh and Rs 25 lakh.
* New AP pension application window found: 7-16 September 2026 (closed).
* NSAP documents/process and NFSA selection rules were not verified, and the app says so.
* myScheme returned an error when fetched; india.gov.in, UIDAI and NREGA content is not in the knowledge base.
* Telugu text was written by AI; have a native speaker review it.

## Safety
Long digit sequences are masked before logging or LLM use. Question logs (last 500) are stored in `backend/runtime/`.
With no `ADMIN_TOKEN`, admin APIs accept only local requests. Do not expose the app publicly without a token, HTTPS and rate limiting;
set the token if running behind a proxy. Gemini, edge-tts, gTTS and browser speech recognition send text or audio to outside services.
Pension status is simulated. A real integration needs government authorisation, consent and authentication.
