"""Chunking — first port + first implementation.

Why a Protocol, not a base class:
- A Protocol is a contract: "anything with a chunk() method of this
  shape is a Chunker". No inheritance is required, so a future
  LangChain splitter, a token-based splitter, or a test double can
  satisfy it without importing our code.
- This is Dependency Inversion in practice: the rest of the engine
  will depend on Chunker, not on SimpleChunker.

Why character-based first (not tokens, not LangChain):
- Characters are deterministic and need no model/tokenizer. You can
  reason about every boundary by hand and test it exactly.
- Tokens depend on a specific tokenizer (different model = different
  split). We add a token-based chunker later, behind the same port,
  and compare them on the same tests.
- LangChain splitters hide these decisions behind defaults. We use
  them later as a comparison, not as the first thing we learn from.
"""

from __future__ import annotations

from typing import Protocol

from .domain import Chunk


class Chunker(Protocol):
    def chunk(
        self,
        text: str,
        document_id: str,
        metadata: dict | None = None,
    ) -> list[Chunk]:
        """Split text into chunks, preserving order and provenance."""
        ...


class SimpleChunker:
    """Deterministic sliding-window chunker (characters).

    Rules, in order:
    1. Empty / whitespace-only text -> [] (never an empty chunk).
    2. Chunks are at most chunk_size characters.
    3. Consecutive chunks overlap by `overlap` characters, so a
       sentence cut at a boundary is still visible in the next chunk.
       overlap must be < chunk_size, otherwise the window never moves.
    4. Every chunk keeps document_id, chunk_index (0, 1, 2, ...)
       and a copy of the source metadata.
    """

    def __init__(self, chunk_size: int = 1000, overlap: int = 200) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be > 0")
        if overlap < 0:
            raise ValueError("overlap must be >= 0")
        if overlap >= chunk_size:
            raise ValueError("overlap must be < chunk_size")
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(
        self,
        text: str,
        document_id: str,
        metadata: dict | None = None,
    ) -> list[Chunk]:
        if not text or not text.strip():
            return []

        meta = dict(metadata or {})
        step = self.chunk_size - self.overlap
        chunks: list[Chunk] = []

        start = 0
        index = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            piece = text[start:end]
            # Do not emit a trailing whitespace-only piece.
            if piece.strip():
                chunks.append(
                    Chunk(
                        text=piece,
                        chunk_index=index,
                        document_id=document_id,
                        metadata=dict(meta),
                    )
                )
                index += 1
            if end == len(text):
                break
            start += step

        return chunks
