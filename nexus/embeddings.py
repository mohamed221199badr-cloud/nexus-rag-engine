"""Embeddings — turn text into numbers a computer can compare.

Why an Embedder port, like Chunker and Loader:
- The engine should ask for "a vector", not care which model
  made it: a local model, a hosted API, or a test fake.
- The embedding model is the most swappable part of a RAG
  system. Behind one contract, you can change it without
  touching chunking, storage, or retrieval.

Why a HashEmbedder first (not a real model):
- A real embedding model needs a download (local) or an API key
  and money (hosted). For learning the pipeline, that is noise.
- HashEmbedder is deterministic and free: the same text always
  gives the same vector, so tests are exact and repeatable.
- It is honest about what it is: a bag-of-words hash, not
  meaning. It proves the pipeline works; a real model plugs
  in later behind the same port and makes results better.
- Rule: never ship HashEmbedder as "the embedding model".
  It exists so the retrieval code can be built and tested
  before any model is chosen.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Protocol

_WORD = re.compile(r"\w+", re.UNICODE)


class Embedder(Protocol):
    @property
    def dimension(self) -> int:
        """Length of every vector this embedder returns."""
        ...

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed each text, in order. Returns one vector per text."""
        ...


class HashEmbedder:
    """Deterministic bag-of-words embedder for tests and learning.

    How it works:
    1. Split the text into words (letters/digits, any language).
    2. Hash each word with md5 (stable across runs, unlike the
       built-in hash()) and take `hash % dimension` as its slot.
    3. Count words per slot, then L2-normalize the vector
       (length 1), so cosine similarity is just a dot product.

    Two texts sharing many words get a high score; texts sharing
    none get 0. Words it has never seen still land in a slot —
    that is why it is a test tool, not a real model.
    """

    def __init__(self, dimension: int = 128) -> None:
        if dimension <= 0:
            raise ValueError("dimension must be > 0")
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self._dimension
        for word in _WORD.findall(text.lower()):
            slot = int(hashlib.md5(word.encode("utf-8")).hexdigest(), 16)
            vector[slot % self._dimension] += 1.0
        norm = math.sqrt(sum(x * x for x in vector))
        if norm == 0.0:
            return vector
        return [x / norm for x in vector]
