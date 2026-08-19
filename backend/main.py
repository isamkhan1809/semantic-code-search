"""
Semantic Code Search — FastAPI application.

Endpoints:
  POST /index            — index a local path or GitHub URL
  POST /search           — semantic search over indexed code
  GET  /status           — collection stats
  POST /reindex          — force re-index a path
  GET  /health           — health check
"""

import os
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

from backend.models import (
    IndexRequest, IndexResponse,
    SearchRequest, SearchResponse,
    IndexStatusResponse, ReindexResponse,
)
from backend.indexer import (
    index_directory, index_github_repo, get_collection_stats,
    DEFAULT_COLLECTION,
)
from backend.search import semantic_search, reindex_collection


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[SemanticSearch] API starting up…")
    # Pre-load embedding model so first request is fast
    from backend.embeddings import get_embedding_client
    get_embedding_client()
    yield
    print("[SemanticSearch] Shutting down.")


app = FastAPI(
    title="Semantic Code Search",
    description="Natural language search over codebases using vector embeddings",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "semantic-code-search"}


@app.post("/index", response_model=IndexResponse)
def index_codebase(request: IndexRequest):
    """
    Index a codebase for semantic search.
    `path` can be a local directory path or a GitHub https URL.
    """
    is_github = request.path.startswith("https://github.com") or request.path.startswith("git@")
    try:
        if is_github:
            result = index_github_repo(
                repo_url=request.path,
                collection_name=DEFAULT_COLLECTION,
                languages=request.languages,
                force_reindex=request.force_reindex,
            )
        else:
            if not Path(request.path).exists():
                raise HTTPException(
                    status_code=400,
                    detail=f"Path does not exist: {request.path}",
                )
            result = index_directory(
                path=request.path,
                collection_name=DEFAULT_COLLECTION,
                languages=request.languages,
                force_reindex=request.force_reindex,
            )
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/search", response_model=SearchResponse)
def search(request: SearchRequest):
    """
    Semantic search: find code chunks most similar to the natural language query.
    """
    try:
        return semantic_search(
            query=request.query,
            n_results=request.n_results,
            language_filter=request.language_filter,
            collection_name=request.collection_name,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status", response_model=IndexStatusResponse)
def status(collection_name: str = DEFAULT_COLLECTION):
    """Return statistics about the current index."""
    stats = get_collection_stats(collection_name)
    return IndexStatusResponse(**stats)


@app.post("/reindex", response_model=ReindexResponse)
def reindex(path: str, languages: list[str] | None = None):
    """Drop and rebuild the index from the given path."""
    if not Path(path).exists():
        raise HTTPException(status_code=400, detail=f"Path not found: {path}")
    try:
        result = reindex_collection(
            path=path,
            collection_name=DEFAULT_COLLECTION,
            languages=languages,
        )
        return ReindexResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8001))
    uvicorn.run("backend.main:app", host="0.0.0.0", port=port, reload=True)
