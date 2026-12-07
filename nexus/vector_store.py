"""Vector store — keep vectors, find the closest ones.

Why a VectorStore port, like Embedder:
- The engine should ask "give me the k closest chunks", not
  care where they live: memory, Postgres + pgvector, Qdrant.
- The in-memory store here is the learning version: pure
  Python, no database, no server. It proves retrieval works
  before any database is chosen.

How search works here:
- Cosine similarity: how much two vectors point the same way.
  1.0 = identical direction, 0.0 = nothing in common.
  With normalized vectors it is just the dot product.
- Linear scan (compare against every stored vector). That is
  slow at millions of vectors — that is exactly the problem
  pgvector's HNSW index solves later. For hundreds of chunks
  it is instant, and the code is honest about its cost.
"""

from __future__ import annotations

import math
from typing import Protocol

from .domain import Chunk, RetrievedChunk


class VectorStore(Protocol):
    def add(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        """Store chunks with their vectors, in the same order."""
        ...

    def search(
        self, query_vector: list[float], top_k: int = 5
    ) -> list[RetrievedChunk]:
        """Return the top_k closest chunks, best score first."""
        ...


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity: 1.0 = same direction, 0.0 = unrelated."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class InMemoryVectorStore:
    """Vector store that lives in a Python list.

    Rules:
    - Every vector must have the same dimension; the first add()
      fixes it, and a different dimension raises ValueError.
      (This is the small version of the real rule: changing the
      embedding model means a new collection + re-index.)
    - Chunks and vectors are stored side by side, so a result
      always carries its chunk: text, document_id, chunk_index
      and metadata — everything a citation needs.
    - Empty store -> search returns [].
    """

    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._vectors: list[list[float]] = []
        self._dimension: int | None = None

    @property
    def dimension(self) -> int | None:
        return self._dimension

    def __len__(self) -> int:
        return len(self._chunks)

    def add(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")
        for vector in vectors:
            if self._dimension is None:
                self._dimension = len(vector)
            elif len(vector) != self._dimension:
                raise ValueError(
                    f"vector dimension {len(vector)} != "
                    f"store dimension {self._dimension}"
                )
        self._chunks.extend(chunks)
        self._vectors.extend(vectors)

    def search(
        self, query_vector: list[float], top_k: int = 5
    ) -> list[RetrievedChunk]:
        if self._dimension is not None and len(query_vector) != self._dimension:
            raise ValueError(
                f"query dimension {len(query_vector)} != "
                f"store dimension {self._dimension}"
            )
        scored = [
            RetrievedChunk(
                chunk=chunk,
                score=cosine_similarity(query_vector, vector),
            )
            for chunk, vector in zip(self._chunks, self._vectors)
        ]
        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:top_k]
