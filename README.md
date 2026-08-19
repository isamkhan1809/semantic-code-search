<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&height=220&text=Semantic+Code+Search&fontAlign=50&fontAlignY=40&color=timeGradient&customColorList=6,8,12,14,20&fontColor=ffffff&fontSize=36&animation=fadeIn" width="100%" />
</p>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=22&pause=1000&color=9333EA&center=true&vCenter=true&multiline=true&repeat=true&width=700&height=120&lines=Natural+language+search+over+any+codebase;AST+parsing+%E2%80%A2+Vector+embeddings+%E2%80%A2+Ranked+results;OpenAI+%7C+ChromaDB+%7C+FastAPI+%7C+Next.js;%22function+that+validates+email%22+%E2%86%92+instant+results" alt="Typing SVG" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-9333ea?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-0.109+-9333ea?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Next.js-14-9333ea?style=for-the-badge&logo=next.js&logoColor=white" />
  <img src="https://img.shields.io/badge/ChromaDB-0.4+-9333ea?style=for-the-badge&logo=databricks&logoColor=white" />
  <img src="https://img.shields.io/badge/OpenAI-Embeddings-9333ea?style=for-the-badge&logo=openai&logoColor=white" />
  <img src="https://img.shields.io/badge/TypeScript-5.0-9333ea?style=for-the-badge&logo=typescript&logoColor=white" />
  <img src="https://img.shields.io/badge/Tailwind-CSS-9333ea?style=for-the-badge&logo=tailwindcss&logoColor=white" />
</p>

---

## Overview

**Semantic Code Search** lets you search any codebase using plain English. Instead of grep or regex, you describe what you're looking for — *"function that validates email address"*, *"class handling database connections"* — and the engine returns the most semantically similar code chunks, ranked by cosine similarity.

Under the hood: source files are parsed at the AST level into function/class/snippet chunks, each chunk is embedded with OpenAI's `text-embedding-3-small` (or a local sentence-transformers fallback), stored in ChromaDB, and queried in milliseconds.

---

## Features

| Feature | Details |
|---|---|
| **Multi-language parsing** | Python (AST), JavaScript, TypeScript, Java — function & class level |
| **Dual embedding backends** | OpenAI `text-embedding-3-small` primary; `all-MiniLM-L6-v2` local fallback |
| **GitHub indexing** | Pass a GitHub URL — engine clones and indexes automatically |
| **ChromaDB vector store** | Persistent cosine-similarity vector store, survives restarts |
| **FastAPI backend** | `/index`, `/search`, `/status`, `/reindex` endpoints |
| **Next.js search UI** | Dark-purple theme, syntax-highlighted results, file/line references |
| **Similarity scoring** | Each result shows a visual confidence score bar |
| **Index status widget** | Live chunk count, language breakdown, embedding model in header |
| **Keyboard-first UX** | Enter to search, example queries, collapsible results |

---

## Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                    Semantic Code Search                        │
│                                                                │
│  Input: /path/to/repo  OR  https://github.com/user/repo       │
│                │                                               │
│                ▼                                               │
│  backend/parser.py                                             │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Python (ast)  │  JS/TS (regex)  │  Java (regex)       │   │
│  │  → functions, classes, snippets with metadata           │   │
│  └───────────────────────┬─────────────────────────────────┘   │
│                          │                                     │
│  backend/embeddings.py   │                                     │
│  ┌───────────────────────▼─────────────────────────────────┐   │
│  │  OpenAI text-embedding-3-small (1536-dim)               │   │
│  │  └─ fallback: sentence-transformers/all-MiniLM-L6-v2    │   │
│  └───────────────────────┬─────────────────────────────────┘   │
│                          │                                     │
│  backend/indexer.py      │                                     │
│  ┌───────────────────────▼─────────────────────────────────┐   │
│  │  ChromaDB (cosine space, persistent)                    │   │
│  │  Upsert: id, embedding, code, metadata                  │   │
│  └───────────────────────┬─────────────────────────────────┘   │
│                          │                                     │
│  backend/search.py       │  Query time:                        │
│  ┌───────────────────────▼─────────────────────────────────┐   │
│  │  embed(query) → ChromaDB cosine search → ranked results │   │
│  └───────────────────────┬─────────────────────────────────┘   │
│                          │                                     │
│  backend/main.py (FastAPI)                                     │
│  POST /index  POST /search  GET /status  POST /reindex         │
│                          │                                     │
│  frontend/ (Next.js 14)  │                                     │
│  ┌───────────────────────▼─────────────────────────────────┐   │
│  │  SearchBar → fetch /search → CodeResult cards           │   │
│  │  IndexStatus widget (live chunk count)                  │   │
│  └─────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────┘
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/index` | Index a local path or GitHub URL |
| `POST` | `/search` | Semantic search with optional language filter |
| `GET` | `/status` | Collection stats (chunk count, languages, model) |
| `POST` | `/reindex` | Force re-index a path (clears existing) |

### POST `/index`
```json
{
  "path": "/path/to/project",
  "languages": ["python", "javascript", "typescript"],
  "force_reindex": false
}
```

### POST `/search`
```json
{
  "query": "function that validates email address",
  "n_results": 10,
  "language_filter": "python"
}
```

### GET `/status` response
```json
{
  "collection_name": "code_index",
  "total_chunks": 4821,
  "languages": { "python": 2341, "typescript": 1780, "javascript": 700 },
  "files_indexed": 312,
  "embedding_model": "text-embedding-3-small",
  "status": "ready"
}
```

---

## Quick Start

### Option 1 — Local (recommended for dev)

```bash
git clone https://github.com/isamkhan1809/semantic-code-search.git
cd semantic-code-search

# ── Backend ──────────────────────────────────────────────────
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Set your OpenAI key (or skip for local model)
cp ../.env.example .env
# Edit .env: OPENAI_API_KEY=sk-...

# Start the API
uvicorn backend.main:app --reload --port 8001

# ── Frontend ─────────────────────────────────────────────────
cd ../frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8001 npm run dev
# Open http://localhost:3000
```

### Index a codebase

```bash
# Index a local directory via API
curl -X POST http://localhost:8001/index \
  -H "Content-Type: application/json" \
  -d '{"path": "/path/to/your/project"}'

# Index a GitHub repo
curl -X POST http://localhost:8001/index \
  -H "Content-Type: application/json" \
  -d '{"path": "https://github.com/tiangolo/fastapi"}'

# Search
curl -X POST http://localhost:8001/search \
  -H "Content-Type: application/json" \
  -d '{"query": "function that validates email", "n_results": 5}'
```

---

## Project Structure

```
semantic-code-search/
├── backend/
│   ├── main.py           # FastAPI app
│   ├── indexer.py        # Parse → embed → ChromaDB upsert
│   ├── search.py         # Cosine similarity search
│   ├── parser.py         # Multi-language AST/regex parser
│   ├── embeddings.py     # OpenAI + local fallback
│   ├── models.py         # Pydantic request/response models
│   └── requirements.txt
├── frontend/
│   ├── app/
│   │   ├── page.tsx      # Main search page
│   │   ├── layout.tsx    # Root layout
│   │   └── globals.css
│   ├── components/
│   │   ├── SearchBar.tsx      # Search input with glow effects
│   │   ├── CodeResult.tsx     # Syntax-highlighted result card
│   │   └── IndexStatus.tsx    # Live index stats widget
│   ├── package.json
│   └── tailwind.config.ts
├── .env.example
└── README.md
```

---

## Configuration

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | — | OpenAI API key (optional — uses local model if absent) |
| `CHROMA_PERSIST_PATH` | `./chroma_db` | ChromaDB storage directory |
| `CHROMA_COLLECTION` | `code_index` | Collection name |
| `PORT` | `8001` | FastAPI server port |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8001` | Backend URL for frontend |

---

## Supported Languages

| Language | Parser | Extracts |
|---|---|---|
| Python | `ast` module | Functions, async functions, classes + docstrings |
| JavaScript | Regex | Named functions, arrow functions, classes |
| TypeScript | Regex | Same as JS + type-annotated signatures |
| Java | Regex | Methods, classes |

---

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&height=120&section=footer&color=timeGradient&customColorList=6,8,12,14,20&animation=fadeIn" width="100%" />
</p>
