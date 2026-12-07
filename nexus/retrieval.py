"""Retrieval — the glue: embed a question, search the store.

This module owns no algorithm of its own. It only wires the
three contracts together:

    question --Embedder--> vector --VectorStore.search--> chunks

Swap the embedder or the store, and this code stays the same.
"""

from __future__ import annotations

from .domain import Chunk, RetrievedChunk
from .embeddings import Embedder
from .vector_store import VectorStore


def index_chunks(
    chunks: list[Chunk], embedder: Embedder, store: VectorStore
) -> None:
    """Embed chunks and store them, in one step.

    Empty chunk list -> nothing stored, no error.
    """
    if not chunks:
        return
    vectors = embedder.embed([chunk.text for chunk in chunks])
    store.add(chunks, vectors)


def retrieve(
    query: str, embedder: Embedder, store: VectorStore, top_k: int = 5
) -> list[RetrievedChunk]:
    """Return the top_k chunks most similar to the question."""
    query_vector = embedder.embed([query])[0]
    return store.search(query_vector, top_k=top_k)
