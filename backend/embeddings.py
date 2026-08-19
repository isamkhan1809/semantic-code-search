"""
Embedding client with two backends:
  1. OpenAI text-embedding-3-small  (primary — requires OPENAI_API_KEY)
  2. sentence-transformers all-MiniLM-L6-v2 (local fallback)
"""

import os
from functools import lru_cache
from typing import Protocol

import numpy as np


class EmbeddingClient(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...
    def embed_one(self, text: str) -> list[float]: ...
    @property
    def model_name(self) -> str: ...
    @property
    def dimension(self) -> int: ...


class OpenAIEmbeddingClient:
    """OpenAI text-embedding-3-small client."""

    def __init__(self, api_key: str | None = None, model: str = "text-embedding-3-small"):
        import openai
        self._client = openai.OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        self._model = model
        self._dim = 1536  # text-embedding-3-small default

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def dimension(self) -> int:
        return self._dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        # Batch in groups of 100
        results = []
        for i in range(0, len(texts), 100):
            batch = texts[i:i + 100]
            response = self._client.embeddings.create(input=batch, model=self._model)
            results.extend([item.embedding for item in response.data])
        return results

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]


class LocalEmbeddingClient:
    """sentence-transformers fallback — runs entirely locally, no API key needed."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer
        self._model_name = f"sentence-transformers/{model_name}"
        self._model = SentenceTransformer(model_name)
        self._dim = self._model.get_sentence_embedding_dimension()
        print(f"[Embeddings] Loaded local model: {model_name} (dim={self._dim})")

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return self._dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        embeddings = self._model.encode(texts, show_progress_bar=len(texts) > 50)
        return embeddings.tolist()

    def embed_one(self, text: str) -> list[float]:
        return self._model.encode([text])[0].tolist()


@lru_cache(maxsize=1)
def get_embedding_client() -> EmbeddingClient:
    """Return the best available embedding client (OpenAI > local)."""
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key and api_key.startswith("sk-"):
        try:
            client = OpenAIEmbeddingClient(api_key=api_key)
            print(f"[Embeddings] Using OpenAI: {client.model_name}")
            return client
        except Exception as e:
            print(f"[Embeddings] OpenAI failed ({e}), falling back to local model")

    print("[Embeddings] Using local sentence-transformers model")
    return LocalEmbeddingClient()
