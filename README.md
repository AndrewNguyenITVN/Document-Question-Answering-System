# DQAS – Document Question Answering System

A local web application for managing PDF documents, asking questions about them with cited sources, and translating PDF and Markdown files while keeping their layout. It runs on a single machine with one NVIDIA GPU (tested on an RTX 3060, 12 GB).

## Features

- **Accounts:** register, sign in (JWT), user and administrator roles.
- **Documents:** upload PDFs, text extraction with OCR for scanned pages, chunking and indexing, processing status, rename, reprocess, delete.
- **Chat:** questions answered from the selected documents. Each answer cites its sources, and the source panel opens the cited page with the passage highlighted. Chats can be exported to Markdown or PDF.
- **Translation:** PDF and Markdown translation with Google Translate, Bing, OpenAI, Gemini or a local Ollama model. The original and the translation are shown side by side.
- **Administration:** users, all documents, user feedback, AI processing logs, retrieval evaluation and settings.

## Architecture

```text
Browser
  │
  ▼
FE    Next.js 15, React 19              :3000
  │
  ▼
BE    Spring Boot 3.3, Java 21          :8080 ──► PostgreSQL :5432
  │
  ▼
BEAI  FastAPI, Python 3.10              :8000 ──► Qdrant     :6333
                                              └─► Ollama     :11434
```

- **FE** is the web interface. It calls BE for everything, and calls BEAI directly only for the retrieval-evaluation page.
- **BE** handles accounts, permissions, documents, chats and logs, stores data in PostgreSQL, keeps uploaded files on disk and forwards AI work to BEAI.
- **BEAI** is the AI service: OCR (PaddleOCR), embeddings (`BAAI/bge-m3`), vector search (Qdrant), optional reranking (`BAAI/bge-reranker-v2-m3`, off by default), answer generation (Ollama `qwen3.5:9b`) and translation (Ollama `translategemma:4b` or an online provider).

## Repository layout

```text
BE/     Java backend (Spring Boot, Gradle)
BEAI/   Python AI service (FastAPI)
FE/     Web frontend (Next.js)
```

## Requirements

| Tool | Version |
|---|---|
| Java | 21 |
| Node.js | 20 or later |
| Python | 3.10 |
| Docker | for PostgreSQL and Qdrant |
| Ollama | with `qwen3.5:9b` and `translategemma:4b` |
| GPU | NVIDIA, 12 GB VRAM recommended, CUDA 12.6 |

## Getting started

Start the services in this order. Run each step in its own terminal (PowerShell commands shown).

### 1. PostgreSQL and Qdrant

```powershell
docker run -d --name postgres-db -e POSTGRES_PASSWORD=<db-password> -e POSTGRES_DB=dqas -p 5432:5432 -v dqas_postgres:/var/lib/postgresql/data postgres:16
docker run -d --name qdrant -p 6333:6333 -p 6334:6334 -v qdrant_storage:/qdrant/storage qdrant/qdrant
```

### 2. Ollama models

```powershell
ollama pull qwen3.5:9b
ollama pull translategemma:4b
```

### 3. AI service (BEAI)

```powershell
cd BEAI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install --upgrade torch --index-url https://download.pytorch.org/whl/cu126
copy .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Edit `.env` before starting if your Qdrant or Ollama addresses differ. Run a single Uvicorn worker, because GPU scheduling is kept inside one process. Check that the service is up at `http://localhost:8000/ai/health`. GPU setup, the optional Gemini generator and all endpoints are described in [BEAI/README.md](BEAI/README.md).

### 4. Backend (BE)

```powershell
cd BE
$env:DB_PASSWORD = "<db-password>"
$env:JWT_SECRET = "<long-random-string>"
$env:ADMIN_PASSWORD = "<admin-password>"
.\gradlew.bat bootRun
```

At startup the backend creates the administrator account from `ADMIN_USERNAME` (default `admin`), `ADMIN_EMAIL` and `ADMIN_PASSWORD`, and resets its password to `ADMIN_PASSWORD` on every start. Tables are created automatically. API documentation is at `http://localhost:8080/swagger-ui.html`.

Other settings, all optional:

| Variable | Default |
|---|---|
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USERNAME` | `localhost`, `5432`, `dqas`, `postgres` |
| `AI_SERVICE_BASE_URL` | `http://localhost:8000` |
| `STORAGE_ROOT` | `./storage/documents` |
| `JWT_EXPIRATION_SECONDS` | `86400` |

### 5. Frontend (FE)

```powershell
cd FE
copy .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000` and sign in with the administrator account, or register a new user.

`.env.local` holds the addresses the browser uses. Add the second line if it is missing:

```text
NEXT_PUBLIC_API_BASE_URL=http://localhost:8080
NEXT_PUBLIC_AI_API_BASE_URL=http://localhost:8000
```

To open the app from another machine, replace `localhost` with the server's address. For a production build, use `npm run build` and then `npm start`.

## Ports

| Service | Address |
|---|---|
| Frontend | `http://localhost:3000` |
| Backend API | `http://localhost:8080` |
| AI service | `http://localhost:8000` |
| PostgreSQL | `localhost:5432` |
| Qdrant | `http://localhost:6333/dashboard` |
| Ollama | `http://localhost:11434` |

## Tests

Run from the repository root:

```powershell
cd BE; .\gradlew.bat test; cd ..
cd BEAI; pip install pytest; python -m pytest tests; cd ..
cd FE; npm run lint; cd ..
```

## Security notes

- Never commit `.env` or `.env.local`. Only the `.env.example` templates belong in Git.
- Always set your own `DB_PASSWORD`, `JWT_SECRET` and `ADMIN_PASSWORD`, and keep API keys for online providers only in `BEAI/.env`.
- This is a research prototype. Review the configuration before exposing it to a network you do not trust.
