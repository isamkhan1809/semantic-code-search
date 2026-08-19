"""
Indexer: parse code → embed → store in ChromaDB.
Supports local directories and GitHub repo URLs (clones to temp dir).
"""

import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import chromadb
from chromadb.config import Settings

from backend.embeddings import get_embedding_client
from backend.models import IndexResponse
from backend.parser import CodeNode, parse_file, walk_directory

CHROMA_PATH = os.getenv("CHROMA_PERSIST_PATH", "./chroma_db")
DEFAULT_COLLECTION = os.getenv("CHROMA_COLLECTION", "code_index")
BATCH_SIZE = 50  # chunks per embedding batch


def get_chroma_client() -> chromadb.PersistentClient:
    return chromadb.PersistentClient(
        path=CHROMA_PATH,
        settings=Settings(anonymized_telemetry=False),
    )


def get_or_create_collection(
    client: chromadb.PersistentClient,
    name: str = DEFAULT_COLLECTION,
) -> chromadb.Collection:
    return client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"},
    )


def _chunk_id(node: CodeNode) -> str:
    """Stable, unique ID for a code chunk."""
    key = f"{node.file_path}:{node.start_line}:{node.end_line}:{node.name or ''}"
    return hashlib.md5(key.encode()).hexdigest()


def _node_to_document(node: CodeNode) -> str:
    """Build the text string that gets embedded for a code node."""
    parts = []
    if node.name:
        parts.append(f"{node.chunk_type}: {node.name}")
    docstring = node.metadata.get("docstring", "")
    if docstring:
        parts.append(docstring)
    parts.append(node.code)
    return "\n".join(parts)


def index_nodes(
    nodes: list[CodeNode],
    collection: chromadb.Collection,
) -> int:
    """Embed and upsert a list of CodeNodes. Returns count added."""
    if not nodes:
        return 0

    embedder = get_embedding_client()
    total = 0

    for i in range(0, len(nodes), BATCH_SIZE):
        batch = nodes[i:i + BATCH_SIZE]
        documents = [_node_to_document(n) for n in batch]
        ids = [_chunk_id(n) for n in batch]
        metadatas = [
            {
                "file_path": n.file_path,
                "language": n.language,
                "chunk_type": n.chunk_type,
                "name": n.name or "",
                "start_line": n.start_line,
                "end_line": n.end_line,
                "code": n.code[:1500],  # store truncated code in metadata
                **{k: str(v) for k, v in n.metadata.items() if isinstance(v, (str, int, float, bool))},
            }
            for n in batch
        ]
        embeddings = embedder.embed(documents)
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        total += len(batch)
        print(f"  Indexed {total}/{len(nodes)} chunks…")

    return total


def index_directory(
    path: str,
    collection_name: str = DEFAULT_COLLECTION,
    languages: list[str] | None = None,
    force_reindex: bool = False,
) -> IndexResponse:
    """Index all code files under `path`."""
    client = get_chroma_client()

    if force_reindex:
        try:
            client.delete_collection(collection_name)
            print(f"Deleted existing collection: {collection_name}")
        except Exception:
            pass

    collection = get_or_create_collection(client, collection_name)

    files = walk_directory(path, languages=languages)
    print(f"Found {len(files)} files to index in {path}")

    all_nodes: list[CodeNode] = []
    indexed_files = 0
    for file_path in files:
        nodes = parse_file(file_path)
        if nodes:
            all_nodes.extend(nodes)
            indexed_files += 1

    print(f"Parsed {len(all_nodes)} chunks from {indexed_files} files")
    total = index_nodes(all_nodes, collection)

    return IndexResponse(
        status="success",
        indexed_files=indexed_files,
        total_chunks=total,
        collection_name=collection_name,
        message=f"Indexed {total} chunks from {indexed_files} files",
    )


def index_github_repo(
    repo_url: str,
    collection_name: str = DEFAULT_COLLECTION,
    languages: list[str] | None = None,
    force_reindex: bool = False,
) -> IndexResponse:
    """Clone a GitHub repo and index it."""
    tmpdir = tempfile.mkdtemp(prefix="code_search_")
    try:
        print(f"Cloning {repo_url} → {tmpdir}")
        result = subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, tmpdir],
            capture_output=True, text=True, timeout=120,
        )
        if result.returncode != 0:
            raise RuntimeError(f"Git clone failed: {result.stderr}")

        return index_directory(
            path=tmpdir,
            collection_name=collection_name,
            languages=languages,
            force_reindex=force_reindex,
        )
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def get_collection_stats(collection_name: str = DEFAULT_COLLECTION) -> dict:
    """Return stats about the indexed collection."""
    client = get_chroma_client()
    try:
        collection = client.get_collection(collection_name)
        count = collection.count()

        # Sample metadata for language breakdown
        sample = collection.get(limit=min(count, 1000), include=["metadatas"])
        lang_counts: dict[str, int] = {}
        files_seen: set[str] = set()
        for meta in (sample.get("metadatas") or []):
            lang = meta.get("language", "unknown")
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
            files_seen.add(meta.get("file_path", ""))

        embedder = get_embedding_client()
        return {
            "collection_name": collection_name,
            "total_chunks": count,
            "languages": lang_counts,
            "files_indexed": len(files_seen),
            "embedding_model": embedder.model_name,
            "status": "ready",
        }
    except Exception as e:
        return {
            "collection_name": collection_name,
            "total_chunks": 0,
            "languages": {},
            "files_indexed": 0,
            "embedding_model": "unknown",
            "status": f"error: {e}",
        }
