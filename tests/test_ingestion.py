"""Tests for ingestion: file -> Document -> chunks."""

from pathlib import Path

import pytest

from nexus.chunking import SimpleChunker
from nexus.ingestion import ingest_file
from nexus.loaders import TxtLoader

DATA = Path(__file__).parent.parent / "data" / "sample.txt"


def test_txt_loader_reads_arabic_and_english(tmp_path):
    target = tmp_path / "note.txt"
    target.write_text("hello\nهذا نص عربي", encoding="utf-8")
    doc = TxtLoader().load(target, "doc-1")
    assert doc.document_id == "doc-1"
    assert "hello" in doc.text
    assert "هذا نص عربي" in doc.text
    assert doc.metadata == {"source": "note.txt"}


def test_txt_loader_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        TxtLoader().load("/no/such/file.txt", "doc-1")


def test_ingest_sample_file_end_to_end():
    chunks = ingest_file(
        DATA, "sample-1", TxtLoader(), SimpleChunker(chunk_size=100, overlap=20)
    )
    assert chunks
    assert all(c.document_id == "sample-1" for c in chunks)
    assert all(c.metadata == {"source": "sample.txt"} for c in chunks)
    assert all(len(c.text) <= 100 for c in chunks)


def test_ingest_empty_file_returns_no_chunks(tmp_path):
    target = tmp_path / "empty.txt"
    target.write_text("", encoding="utf-8")
    chunks = ingest_file(
        target, "empty-1", TxtLoader(), SimpleChunker(chunk_size=100, overlap=20)
    )
    assert chunks == []
