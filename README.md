# Sahayak AI 

**A voice-first AI assistant that helps elderly citizens understand government welfare schemes in Telugu and English.**

Sahayak AI makes information about pension, healthcare, food security, and other government welfare schemes easier to access through a simple, multilingual interface.

The goal is to reduce the difficulty of navigating complicated government information, especially for elderly citizens who may not be comfortable using English or searching government websites.

---

## Key Features

- **Voice-based interaction:** Ask questions using your voice.
- **Bilingual assistance:** Supports Telugu and English.
- **Government scheme discovery:** Explore pension, healthcare, food, housing, agriculture, and education schemes.
- **Eligibility guidance:** Understand scheme requirements and eligibility conditions.
- **Evidence-based responses:** Uses a scheme catalogue and retrieved documents to ground answers.
- **Speech recognition:** Converts spoken questions into text using Whisper.
- **Text-to-speech:** Provides spoken responses using available TTS engines.
- **Document ingestion:** Supports adding documents and extracting information for retrieval.
- **Dashboard and analytics:** Provides an overview of schemes, interactions, and system activity.
- **Pension status demo:** Demonstrates a simulated pension-status workflow.

## Application Modules

| Module | Description |
|---|---|
| Home / Assistant | Ask questions through text or voice |
| Schemes | Browse available government schemes |
| Eligibility | Understand scheme eligibility |
| Pension Status | Explore a simulated pension-status workflow |
| Dashboard | View application information |
| Analytics | Monitor assistant activity |
| Documents | Manage knowledge-base documents |

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| LLM | Google Gemini / Ollama |
| RAG | Retrieval-Augmented Generation |
| Vector Database | ChromaDB |
| Embeddings | Sentence Transformers |
| Speech-to-Text | OpenAI Whisper |
| Text-to-Speech | Edge TTS, gTTS, browser speech |
| Document Processing | PDF and web content extraction |
| Testing | Pytest |

## System Architecture

```mermaid
flowchart TD
    A["User"] --> B["React Frontend"]
    B --> C["FastAPI Backend"]
    C --> D["Language Detection"]
    D --> E["Speech-to-Text (Whisper)"]
    E --> F["RAG Pipeline"]
    F --> G["Scheme Catalogue"]
    F --> H["ChromaDB Retrieval"]
    G --> I["Evidence-based Answer"]
    H --> I
    I --> J["Gemini / Ollama (Optional)"]
    J --> K["Response Generation"]
    K --> L["Text-to-Speech"]
    L --> B
    B --> M["User"]
```

### How it works

1. A user asks a question through text or voice.
2. The backend identifies the language and processes the input.
3. Relevant scheme information is retrieved from the catalogue and knowledge base.
4. The response is generated using available evidence.
5. An optional LLM helps formulate a natural-language response.
6. The answer is returned to the frontend and can be spoken aloud.

## Run Locally

### Prerequisites

- Python 3.10–3.12 (Python 3.12 recommended)
- Node.js 20+
- npm
- FFmpeg (for Whisper audio processing)

### 1. Clone the repository

```bash
git clone https://github.com/Vanshika-279/sahayak-ai.git
cd sahayak-ai
```

### 2. Set up the backend

```bash
cd backend
python -m venv .venv
```

Activate the environment:

**Windows:**
```cmd
.venv\Scripts\activate
```

**Linux / macOS:**
```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create the environment file:

**Windows:**
```cmd
copy .env.example .env
```

**Linux / macOS:**
```bash
cp .env.example .env
```

Configure the required environment variables in `.env`.

Start the backend:

```bash
python main.py
```

Backend: `http://127.0.0.1:8000`

### 3. Set up the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`

### 4. Check backend health

Visit:

`http://127.0.0.1:8000/api/health`

The endpoint reports the availability of backend components and their configured implementations.

**Note:** The first startup may download the embedding model. The first voice interaction may also require downloading the Whisper model.

## Environment Configuration

Sahayak supports multiple LLM configurations.

| Variable | Purpose |
|---|---|
| `LLM_PROVIDER` | Selects `gemini`, `ollama`, or `none` |
| `GEMINI_API_KEY` | API key for Google Gemini |
| `GEMINI_MODEL` | Gemini model name |
| `OLLAMA_URL` | Local Ollama server URL |
| `OLLAMA_MODEL` | Ollama model name |
| `WHISPER_MODEL` | Speech recognition model |
| `EMBEDDING_MODEL` | Sentence Transformer model |
| `TTS_ENGINE` | Text-to-speech engine |
| `ADMIN_TOKEN` | Optional admin API authentication token |
| `CORS_ORIGINS` | Allowed frontend origins |

Example configuration:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-3.1-flash-lite

OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:latest

WHISPER_MODEL=small
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

TTS_ENGINE=auto
ADMIN_TOKEN=your_admin_token
CORS_ORIGINS=http://localhost:5173
```

Never commit your actual API keys or secrets to GitHub.

### LLM options

- `gemini`: Uses Google's Gemini API.
- `ollama`: Uses a locally running Ollama model.
- `none`: Uses catalogue-based response generation without an LLM.

The application includes basic checks to reject generated answers containing unsupported numbers. This is not a complete fact-checking system.

## Project Structure

```text
sahayak-ai/
│
├── backend/
│   ├── main.py
│   ├── routes/
│   │   ├── chat.py
│   │   ├── voice.py
│   │   ├── schemes.py
│   │   ├── eligibility.py
│   │   ├── analytics.py
│   │   ├── documents.py
│   │   └── demo_pension.py
│   │
│   ├── services/
│   │   ├── rag_service.py
│   │   ├── llm_service.py
│   │   ├── whisper_service.py
│   │   ├── tts_service.py
│   │   ├── embedding_service.py
│   │   └── document_service.py
│   │
│   ├── database/
│   │   └── chroma_db.py
│   │
│   ├── utils/
│   │   └── language.py
│   │
│   ├── data/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/
    ├── src/
    │   ├── components/
    │   ├── pages/
    │   └── services/
    ├── package.json
    └── vite.config.js
```

## Testing

Run the backend pipeline tests:

```bash
cd backend
pytest -q tests/test_pipeline.py
```

Run the API test with a freshly started backend server:

```bash
python tests/test_api.py
```

Some components have been tested independently using fallback implementations. Full end-to-end testing with every external service and real audio input is still required.

## Current Limitations

- Scheme information must be checked against current official government sources.
- Some scheme eligibility rules and benefit amounts require further verification.
- Telugu translations should be reviewed by a native speaker.
- Real-world Telugu and English voice interactions need broader testing.
- Similarity thresholds need further tuning with real embedding models.
- External services such as Gemini and online TTS providers require internet connectivity.

## Privacy and Responsible Use

- Long digit sequences are masked before logging or sending to the LLM.
- Application question logs are stored locally under `backend/runtime/`.
- External AI and speech services may process the text or audio sent to them.
- Admin APIs should be protected with an authentication token when publicly deployed.
- Public deployments should use HTTPS, appropriate rate limiting, and secure environment variables.
- Pension status is **simulated**. Sahayak does not access actual government pension accounts or beneficiary records.
- The application is an informational assistant, not an official government service.

## Future Improvements

- Expand support for additional Indian languages.
- Improve Telugu speech recognition and response quality.
- Expand the verified government scheme knowledge base.
- Add more official government document sources.
- Improve response accuracy through better retrieval and evaluation.
- Complete end-to-end testing with real voice interactions.
- Strengthen deployment security and monitoring.

## Author

**Vanshika Chiratanagalla**

B.Tech Computer Science and Engineering

[GitHub](https://github.com/Vanshika-279)

---

*Built with the aim of making government welfare information more accessible, understandable, and inclusive.*
