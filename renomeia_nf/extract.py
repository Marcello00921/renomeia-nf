"""Read PDF text without OCR or network access."""

from pathlib import Path

from pypdf import PdfReader


def extract_text(path: Path) -> str:
    """Extract all pages and close the input before any rename on Windows."""
    with Path(path).open("rb") as stream:
        reader = PdfReader(stream)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
