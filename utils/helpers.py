"""
Helper Utilities

Provides reusable helper functions for:
- File type and size validation
- Text cleaning and normalization
- Logging configuration
"""

import logging
import re
import sys
from pathlib import Path
from typing import Optional

# Maximum upload size: 10 MB
MAX_FILE_SIZE_BYTES: int = 10 * 1024 * 1024

# Allowed file extensions
ALLOWED_EXTENSIONS: set[str] = {".pdf"}


def setup_logging(level: int = logging.INFO) -> None:
    """
    Configure logging with a consistent format.

    Args:
        level: Logging level (default: logging.INFO).
    """
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(name)-20s | %(levelname)-6s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )


def is_valid_pdf(file_path: Path) -> bool:
    """
    Check if the file is a valid PDF based on extension and size.

    Args:
        file_path: Path to the file.

    Returns:
        True if the file is valid, False otherwise.
    """
    if not file_path.exists():
        return False

    if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return False

    if file_path.stat().st_size > MAX_FILE_SIZE_BYTES:
        return False

    return True


def validate_uploaded_file(
    uploaded_file,
    max_size: int = MAX_FILE_SIZE_BYTES,
) -> Optional[str]:
    """
    Validate a Streamlit uploaded file.

    Args:
        uploaded_file: A Streamlit UploadedFile object.
        max_size: Maximum allowed file size in bytes.

    Returns:
        An error message string if validation fails, or None if valid.
    """
    if uploaded_file is None:
        return "No file provided."

    if uploaded_file.size is None:
        return "Unable to determine file size."

    if uploaded_file.size > max_size:
        return (
            f"File is too large ({uploaded_file.size / 1024 / 1024:.1f} MB). "
            f"Maximum allowed size is {max_size / 1024 / 1024:.0f} MB."
        )

    # Check extension from the original filename
    original_name: str = uploaded_file.name or ""
    ext = Path(original_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        return f"Unsupported file type '{ext}'. Only PDF files are allowed."

    return None


def clean_text(text: str) -> str:
    """
    Clean and normalize extracted text.

    - Removes excessive blank lines
    - Normalizes whitespace
    - Strips leading/trailing whitespace

    Args:
        text: Raw extracted text.

    Returns:
        Cleaned text string.
    """
    if not text:
        return ""

    # Replace multiple newlines (3+) with double newline
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Normalize other whitespace (tabs, multiple spaces)
    text = re.sub(r"[ \t]+", " ", text)

    return text.strip()


def count_words(text: str) -> int:
    """
    Count the number of words in a text string.

    Args:
        text: Input text.

    Returns:
        Word count.
    """
    if not text:
        return 0
    return len(text.split())


def format_file_size(size_bytes: int) -> str:
    """
    Format a file size in bytes to a human-readable string.

    Args:
        size_bytes: File size in bytes.

    Returns:
        Human-readable size string (e.g., "2.5 MB").
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / 1024 / 1024:.1f} MB"
