"""
Semantic search engine: embed the query and retrieve ranked code chunks
from ChromaDB using cosine similarity.
"""

import os

import chromadb

from backend.embeddings import get_embedding_client
from backend.indexer import get_chroma_client, get_or_create_collection, DEFAULT_COLLECTION
from backend.models import CodeChunk, SearchResponse


def semantic_search(
    query: str,
    n_results: int = 10,
    language_filter: str | None = None,
    collection_name: str = DEFAULT_COLLECTION,
) -> SearchResponse:
    """
    Embed the query and retrieve the top-k most similar code chunks.
    Returns a SearchResponse with ranked CodeChunk results.
    """
    embedder = get_embedding_client()
    query_embedding = embedder.embed_one(query)

    client = get_chroma_client()
    collection = get_or_create_collection(client, collection_name)

    if collection.count() == 0:
        return SearchResponse(
            query=query,
            results=[],
            total_results=0,
            collection_name=collection_name,
        )

    # Build where clause for language filter
    where = {"language": language_filter} if language_filter else None

    raw = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, collection.count()),
        where=where,
        include=["metadatas", "distances", "documents"],
    )

    results: list[CodeChunk] = []
    ids = raw.get("ids", [[]])[0]
    distances = raw.get("distances", [[]])[0]
    metadatas = raw.get("metadatas", [[]])[0]

    for chunk_id, distance, meta in zip(ids, distances, metadatas):
        # ChromaDB cosine distance → similarity score
        similarity = 1.0 - distance

        results.append(CodeChunk(
            chunk_id=chunk_id,
            file_path=meta.get("file_path", ""),
            language=meta.get("language", ""),
            chunk_type=meta.get("chunk_type", "snippet"),
            name=meta.get("name") or None,
            code=meta.get("code", ""),
            start_line=int(meta.get("start_line", 0)),
            end_line=int(meta.get("end_line", 0)),
            similarity_score=round(similarity, 4),
            metadata={
                k: v for k, v in meta.items()
                if k not in ("file_path", "language", "chunk_type", "name", "code",
                             "start_line", "end_line")
            },
        ))

    # Sort by similarity descending (should already be sorted, but be safe)
    results.sort(key=lambda r: r.similarity_score, reverse=True)

    return SearchResponse(
        query=query,
        results=results,
        total_results=len(results),
        collection_name=collection_name,
    )


def reindex_collection(
    path: str,
    collection_name: str = DEFAULT_COLLECTION,
    languages: list[str] | None = None,
) -> dict:
    """Drop and rebuild the collection from `path`."""
    from backend.indexer import index_directory, get_collection_stats

    old_stats = get_collection_stats(collection_name)
    old_count = old_stats.get("total_chunks", 0)

    result = index_directory(
        path=path,
        collection_name=collection_name,
        languages=languages,
        force_reindex=True,
    )

    return {
        "status": "success",
        "old_chunks": old_count,
        "new_chunks": result.total_chunks,
        "message": result.message,
    }
