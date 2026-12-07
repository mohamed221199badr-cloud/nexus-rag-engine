"""Domain models — pure data, no logic, no I/O.

Why dataclasses (not Pydantic) here:
- The core domain should not depend on a validation framework.
  Pydantic belongs at the boundary (API), where untrusted input arrives.
- frozen=True makes a Chunk immutable: once created, retrieval /
  generation cannot silently mutate it. That makes tests and
  debugging deterministic.
- metadata is a plain dict so adapters can store whatever the
  source document had (page, file name, section) without the
  core knowing about PDF/DOCX specifics.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Document:
    """One source document, before chunking."""

    document_id: str
    text: str
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Chunk:
    """One retrievable piece of a Document.

    Every chunk must carry its provenance — without it there is
    no citation, and no way to debug a bad answer.
    """

    text: str
    chunk_index: int
    document_id: str
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class RetrievedChunk:
    """A chunk returned by search, with its similarity score.

    The score is cosine similarity: 1.0 = closest match.
    The chunk inside still carries document_id, chunk_index
    and metadata — that is what a citation is built from.
    """

    chunk: Chunk
    score: float
