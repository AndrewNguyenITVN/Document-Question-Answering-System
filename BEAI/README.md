# DQAS AI Service

FastAPI AI service for OCR, chunking, embeddings, FAISS indexing, and RAG answering.

## Run

```powershell
cd C:\Users\Admin\Documents\LuanVan\Code\BEAI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Ollama must be running locally with:

```powershell
ollama run qwen3.5:9b
```

Swagger UI:

```text
http://localhost:8000/docs
```

## Endpoints

- `GET /ai/health`
- `POST /ai/documents/process`
- `POST /ai/rag/ask`
- `POST /ai/documents/delete-index`
