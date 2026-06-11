"""
Tests for backend/extractor.py

Covers:
- PDFExtractionError custom exception
- extract_text_from_upload with a real (synthetic) PDF
- Error handling for encrypted / empty uploads

Since we can't easily create a real encrypted PDF in-memory, we test
the success path with a minimal valid PDF and verify exceptions.
"""

from pathlib import Path

import pytest

from backend.extractor import (
    PDFExtractionError,
    extract_text_from_upload,
)


class _FakeUploadedFile:
    """Minimal stand-in for a Streamlit UploadedFile."""

    def __init__(self, content: bytes, name: str = "resume.pdf") -> None:
        self._content = content
        self.name = name
        self.size = len(content)
        self._pos = 0

    def read(self, n: int = -1) -> bytes:
        if n < 0:
            return self._content[self._pos:]
        result = self._content[self._pos:self._pos + n]
        self._pos += len(result)
        return result

    def seek(self, offset: int, whence: int = 0) -> int:
        if whence == 0:
            self._pos = offset
        elif whence == 1:
            self._pos += offset
        elif whence == 2:
            self._pos = len(self._content) + offset
        return self._pos

    def tell(self) -> int:
        return self._pos


# ---------------------------------------------------------------------------
# Minimal valid PDF that reads "Hello World Resume"
# This is a tiny hand-crafted PDF — not from any library.
# ---------------------------------------------------------------------------

_MINIMAL_PDF = (
    b"%PDF-1.4\n"
    b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]\n"
    b"   /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\n"
    b"endobj\n"
    b"4 0 obj\n<< /Length 44 >>\nstream\n"
    b"BT /F1 12 Tf 100 700 Td (Hello World Resume) Tj ET\n"
    b"endstream\nendobj\n"
    b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    b"xref\n0 6\n"
    b"0000000000 65535 f \n"
    b"0000000009 00000 n \n"
    b"0000000058 00000 n \n"
    b"0000000115 00000 n \n"
    b"0000000266 00000 n \n"
    b"0000000360 00000 n \n"
    b"trailer\n<< /Size 6 /Root 1 0 R >>\n"
    b"startxref\n445\n%%EOF"
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestExtractor:
    """Test suite for the PDF extractor module."""

    def test_extract_from_valid_pdf(self) -> None:
        """A valid PDF should return its text content."""
        fake = _FakeUploadedFile(_MINIMAL_PDF)
        text = extract_text_from_upload(fake)
        assert "Hello World Resume" in text

    def test_extract_raises_on_empty_content(self) -> None:
        """A PDF with no extractable text should raise PDFExtractionError."""
        # Minimal PDF without any text content
        empty_pdf = (
            b"%PDF-1.4\n"
            b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
            b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]\n"
            b"   /Contents 4 0 R /Resources << >> >>\nendobj\n"
            b"4 0 obj\n<< /Length 0 >>\nstream\n\nendstream\nendobj\n"
            b"xref\n0 5\n"
            b"0000000000 65535 f \n"
            b"0000000009 00000 n \n"
            b"0000000058 00000 n \n"
            b"0000000115 00000 n \n"
            b"0000000250 00000 n \n"
            b"trailer\n<< /Size 5 /Root 1 0 R >>\n"
            b"startxref\n348\n%%EOF"
        )
        fake = _FakeUploadedFile(empty_pdf)
        with pytest.raises(PDFExtractionError):
            extract_text_from_upload(fake)

    def test_extract_raises_on_garbage(self) -> None:
        """Random bytes should raise PDFExtractionError."""
        fake = _FakeUploadedFile(b"not a pdf at all")
        with pytest.raises(PDFExtractionError):
            extract_text_from_upload(fake)

    def test_custom_exception(self) -> None:
        """PDFExtractionError is a proper Exception subclass."""
        err = PDFExtractionError("test message")
        assert isinstance(err, Exception)
        assert str(err) == "test message"
