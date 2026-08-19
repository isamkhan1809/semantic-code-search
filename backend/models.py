"""Pydantic models for Semantic Code Search API."""

from typing import Any
from pydantic import BaseModel, Field


class IndexRequest(BaseModel):
    path: str = Field(..., description="Local directory path or GitHub repo URL to index")
    languages: list[str] = Field(
        default=["python", "javascript", "typescript", "java"],
        description="Languages to parse",
    )
    chunk_size: int = Field(default=1000, description="Max chars per chunk")
    force_reindex: bool = Field(default=False, description="Clear existing index first")


class IndexResponse(BaseModel):
    status: str
    indexed_files: int
    total_chunks: int
    collection_name: str
    message: str


class SearchRequest(BaseModel):
    query: str = Field(..., description="Natural language search query", min_length=1)
    n_results: int = Field(default=10, ge=1, le=50, description="Number of results")
    language_filter: str | None = Field(default=None, description="Filter by language")
    collection_name: str = Field(default="code_index", description="ChromaDB collection")


class CodeChunk(BaseModel):
    chunk_id: str
    file_path: str
    language: str
    chunk_type: str  # function | class | module | snippet
    name: str | None
    code: str
    start_line: int
    end_line: int
    similarity_score: float
    metadata: dict[str, Any] = {}


class SearchResponse(BaseModel):
    query: str
    results: list[CodeChunk]
    total_results: int
    collection_name: str


class IndexStatusResponse(BaseModel):
    collection_name: str
    total_chunks: int
    languages: dict[str, int]
    files_indexed: int
    embedding_model: str
    status: str


class ReindexResponse(BaseModel):
    status: str
    old_chunks: int
    new_chunks: int
    message: str
