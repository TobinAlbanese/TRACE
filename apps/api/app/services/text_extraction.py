"""Basic text extraction for manually uploaded documents."""

from __future__ import annotations

from io import BytesIO

from bs4 import BeautifulSoup
from pypdf import PdfReader


class TextExtractionError(Exception):
    """Raised when text cannot be extracted from a supported document type."""


def extract_text(file_bytes: bytes, extension: str) -> str:
    """Extract basic text from a supported file extension."""
    normalized_extension = extension.lower().lstrip(".")
    if normalized_extension in {"txt", "md"}:
        return _decode_text(file_bytes)
    if normalized_extension in {"html", "htm"}:
        return _extract_html_text(file_bytes)
    if normalized_extension == "pdf":
        return _extract_pdf_text(file_bytes)
    raise TextExtractionError(f"Unsupported text extraction type: {extension}")


def _decode_text(file_bytes: bytes) -> str:
    """Decode text-like uploads with replacement fallback."""
    return file_bytes.decode("utf-8", errors="replace")


def _extract_html_text(file_bytes: bytes) -> str:
    """Extract visible text from HTML without executing content."""
    soup = BeautifulSoup(_decode_text(file_bytes), "html.parser")
    for element in soup(["script", "style", "noscript"]):
        element.decompose()
    return soup.get_text(separator="\n", strip=True)


def _extract_pdf_text(file_bytes: bytes) -> str:
    """Extract embedded text from a PDF; OCR is intentionally out of scope."""
    try:
        reader = PdfReader(BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception as exc:  # noqa: BLE001
        raise TextExtractionError("Unable to extract embedded text from PDF") from exc
