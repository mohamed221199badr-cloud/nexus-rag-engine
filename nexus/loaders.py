"""Loaders — turn a file on disk into a Document.

Why a small Loader protocol, like Chunker:
- The rest of the engine should ask for "a Document", not care
  whether it came from .txt, .pdf or .docx.
- Each file type gets its own loader behind the same contract,
  so adding PDF later does not change the pipeline.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from .domain import Document


class Loader(Protocol):
    def load(self, path: str | Path, document_id: str) -> Document:
        """Read one file and return its Document."""
        ...


class TxtLoader:
    """Load a plain-text file as UTF-8.

    Rules:
    - The file must exist, otherwise FileNotFoundError.
    - Encoding is UTF-8, so Arabic works. A file that is not
      valid UTF-8 raises UnicodeDecodeError loudly, instead of
      silently producing broken text.
    - Empty files are allowed and return an empty Document;
      the chunker later returns [] for them.
    - metadata always carries the source file name, so every
      chunk built from this Document can cite it.
    """

    def load(self, path: str | Path, document_id: str) -> Document:
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        text = file_path.read_text(encoding="utf-8")
        return Document(
            document_id=document_id,
            text=text,
            metadata={"source": file_path.name},
        )
