"""Tests for SimpleChunker — these are the specification.

Read each test as a requirement, not as an afterthought:
if the chunker changes behaviour, a test here must fail first.
"""

from nexus.chunking import SimpleChunker


def test_short_text_is_one_chunk():
    chunker = SimpleChunker(chunk_size=1000, overlap=200)
    chunks = chunker.chunk("hello world", document_id="doc-1")
    assert len(chunks) == 1
    assert chunks[0].text == "hello world"
    assert chunks[0].chunk_index == 0
    assert chunks[0].document_id == "doc-1"


def test_empty_text_returns_no_chunks():
    chunker = SimpleChunker(chunk_size=100, overlap=20)
    assert chunker.chunk("", document_id="doc-1") == []
    assert chunker.chunk("   ", document_id="doc-1") == []


def test_long_text_splits_and_overlaps():
    chunker = SimpleChunker(chunk_size=10, overlap=3)
    chunks = chunker.chunk("0123456789ABCDEFGHIJ", document_id="doc-1")
    assert len(chunks) > 1
    # Overlap: the last 3 chars of chunk 0 appear at the start of chunk 1.
    assert chunks[0].text[-3:] == chunks[1].text[:3]
    for i, c in enumerate(chunks):
        assert c.chunk_index == i
        assert len(c.text) <= 10


def test_metadata_is_preserved():
    chunker = SimpleChunker(chunk_size=5, overlap=1)
    chunks = chunker.chunk(
        "0123456789", document_id="doc-9", metadata={"source": "a.pdf", "page": 2}
    )
    assert chunks
    assert all(c.metadata == {"source": "a.pdf", "page": 2} for c in chunks)


def test_arabic_text_splits_without_corruption():
    chunker = SimpleChunker(chunk_size=10, overlap=2)
    text = "هذا نص عربي طويل للاختبار " * 3
    chunks = chunker.chunk(text, document_id="doc-ar")
    assert chunks
    # Python strings are Unicode code points, never bytes: no chunk
    # can contain a replacement character, and every chunk must be
    # an exact substring of the original text.
    assert all("\ufffd" not in c.text for c in chunks)
    assert all(c.text in text for c in chunks)
    assert all(len(c.text) <= 10 for c in chunks)
