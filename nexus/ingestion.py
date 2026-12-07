"""Ingestion — the first pipeline: file -> Document -> chunks.

This is deliberately small and in-memory:
- No database, no embeddings yet.
- One function, one job: load, then chunk, then return.
"""

from __future__ import annotations

from pathlib import Path

from .chunking import Chunker
from .domain import Chunk
from .loaders import Loader


def ingest_file(
    path: str | Path,
    document_id: str,
    loader: Loader,
    chunker: Chunker,
) -> list[Chunk]:
    """Load a file and split it into chunks.

    The pipeline does not know the file type or the chunking
    algorithm. It only knows the two contracts: Loader and
    Chunker. Swap either one, and this function stays the same.
    """
    document = loader.load(path, document_id)
    return chunker.chunk(
        document.text,
        document_id=document.document_id,
        metadata=document.metadata,
    )
