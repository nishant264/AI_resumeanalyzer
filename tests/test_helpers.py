"""
Tests for utils/helpers.py

Covers:
- clean_text (whitespace normalization)
- count_words
- format_file_size
- validate_uploaded_file
"""

from pathlib import Path

import pytest

from utils.helpers import (
    clean_text,
    count_words,
    format_file_size,
    validate_uploaded_file,
    MAX_FILE_SIZE_BYTES,
)


class _FakeUploadedFile:
    """Minimal stand-in for a Streamlit UploadedFile."""

    def __init__(self, content: bytes, name: str = "test.pdf") -> None:
        self._content = content
        self.name = name
        self.size = len(content)


class TestCleanText:
    """Tests for the clean_text function."""

    def test_removes_excessive_newlines(self) -> None:
        assert clean_text("a\n\n\n\nb") == "a\n\nb"

    def test_normalizes_spaces(self) -> None:
        assert clean_text("hello    world") == "hello world"

    def test_strips_whitespace(self) -> None:
        assert clean_text("  hello world  ") == "hello world"

    def test_empty_string(self) -> None:
        assert clean_text("") == ""

    def test_handles_tabs(self) -> None:
        assert clean_text("hello\t\tworld") == "hello world"


class TestCountWords:
    """Tests for the count_words function."""

    def test_counts_words(self) -> None:
        assert count_words("hello world") == 2

    def test_empty_string(self) -> None:
        assert count_words("") == 0

    def test_handles_multiple_spaces(self) -> None:
        assert count_words("hello    world") == 2

    def test_leading_trailing_spaces(self) -> None:
        assert count_words("  hello world  ") == 2


class TestFormatFileSize:
    """Tests for the format_file_size function."""

    def test_bytes(self) -> None:
        assert format_file_size(500) == "500 B"

    def test_kilobytes(self) -> None:
        assert format_file_size(2048) == "2.0 KB"

    def test_megabytes(self) -> None:
        assert "MB" in format_file_size(5 * 1024 * 1024)


class TestValidateUploadedFile:
    """Tests for the validate_uploaded_file function."""

    def test_none_file(self) -> None:
        assert validate_uploaded_file(None) is not None

    def test_too_large(self) -> None:
        big = _FakeUploadedFile(b"x" * (MAX_FILE_SIZE_BYTES + 1), "test.pdf")
        assert validate_uploaded_file(big) is not None

    def test_wrong_extension(self) -> None:
        bad = _FakeUploadedFile(b"content", "resume.txt")
        assert validate_uploaded_file(bad) is not None

    def test_valid_pdf(self) -> None:
        valid = _FakeUploadedFile(b"content", "resume.pdf")
        assert validate_uploaded_file(valid) is None
