"""Tests for Lesson 3: embeddings + vector store + retrieval."""

import math
from pathlib import Path

import pytest

from nexus.chunking import SimpleChunker
from nexus.domain import Chunk
from nexus.embeddings import HashEmbedder
from nexus.ingestion import ingest_file
from nexus.loaders import TxtLoader
from nexus.retrieval import index_chunks, retrieve
from nexus.vector_store import InMemoryVectorStore, cosine_similarity

DATA = Path(__file__).parent.parent / "data" / "sample.txt"


def _chunk(text, index=0, doc="doc-1"):
    return Chunk(text=text, chunk_index=index, document_id=doc)


# --- HashEmbedder ---


def test_hash_embedder_is_deterministic():
    embedder = HashEmbedder(dimension=64)
    first = embedder.embed(["hello world"])[0]
    second = embedder.embed(["hello world"])[0]
    assert first == second
    assert len(first) == 64


def test_hash_embedder_vectors_are_normalized():
    vectors = HashEmbedder().embed(["some text here", "نص عربي للاختبار"])
    for vector in vectors:
        length = math.sqrt(sum(x * x for x in vector))
        assert length == pytest.approx(1.0)


def test_hash_embedder_different_texts_differ():
    a, b = HashEmbedder().embed(["cats are animals", "quantum physics equations"])
    assert a != b
    assert cosine_similarity(a, b) < 0.9


def test_hash_embedder_empty_text_is_zero_vector():
    (vector,) = HashEmbedder().embed([""])
    assert all(x == 0.0 for x in vector)


def test_hash_embedder_rejects_bad_dimension():
    with pytest.raises(ValueError):
        HashEmbedder(dimension=0)


# --- InMemoryVectorStore ---


def test_empty_store_search_returns_empty_list():
    store = InMemoryVectorStore()
    assert store.search([1.0, 0.0, 0.0]) == []


def test_store_rejects_dimension_mismatch():
    store = InMemoryVectorStore()
    store.add([_chunk("hello")], [[1.0, 0.0]])
    with pytest.raises(ValueError):
        store.add([_chunk("world")], [[1.0, 0.0, 0.0]])
    with pytest.raises(ValueError):
        store.search([1.0, 0.0, 0.0])


def test_store_rejects_mismatched_chunks_and_vectors():
    store = InMemoryVectorStore()
    with pytest.raises(ValueError):
        store.add([_chunk("a"), _chunk("b")], [[1.0, 0.0]])


# --- Retrieval end to end ---


def test_retrieve_finds_the_chunk_the_question_came_from():
    chunks = ingest_file(
        DATA, "sample-1", TxtLoader(), SimpleChunker(chunk_size=100, overlap=20)
    )
    embedder = HashEmbedder()
    store = InMemoryVectorStore()
    index_chunks(chunks, embedder, store)
    assert len(store) == len(chunks)

    results = retrieve("التقطيع يقسم المستند إلى قطع صغيرة", embedder, store)
    assert results
    best = results[0]
    # Note: the chunk boundary cut the first word ("التقطيع" lost
    # its "ال"), so we assert on the words that survived the cut.
    # Char-based chunking can split a word — a real limitation
    # we will fix with a smarter chunker later.
    assert "يقسم المستند إلى قطع صغيرة" in best.chunk.text
    assert best.score > 0.5
    # Provenance survives retrieval — this is what citations need.
    assert best.chunk.document_id == "sample-1"
    assert best.chunk.metadata == {"source": "sample.txt"}


def test_retrieve_english_question_finds_english_chunk():
    chunks = ingest_file(
        DATA, "sample-1", TxtLoader(), SimpleChunker(chunk_size=100, overlap=20)
    )
    embedder = HashEmbedder()
    store = InMemoryVectorStore()
    index_chunks(chunks, embedder, store)

    results = retrieve("splits a document into chunks", embedder, store)
    assert results
    assert "splits a document into chunks" in results[0].chunk.text


def test_retrieve_respects_top_k_and_is_sorted():
    chunks = ingest_file(
        DATA, "sample-1", TxtLoader(), SimpleChunker(chunk_size=100, overlap=20)
    )
    embedder = HashEmbedder()
    store = InMemoryVectorStore()
    index_chunks(chunks, embedder, store)

    results = retrieve("chunks", embedder, store, top_k=2)
    assert len(results) == 2
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)


def test_index_empty_chunk_list_stores_nothing():
    store = InMemoryVectorStore()
    index_chunks([], HashEmbedder(), store)
    assert len(store) == 0
