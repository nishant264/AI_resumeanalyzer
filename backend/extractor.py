"""
PDF Resume Extractor

Handles reading and extracting text content from PDF resume files
using PyPDF2. Provides clean error handling and logging for robust
file processing.
"""

import logging
from pathlib import Path
from typing import Optional

import PyPDF2

logger = logging.getLogger(__name__)


class PDFExtractionError(Exception):
    """Custom exception for PDF extraction failures."""
    pass


def extract_text_from_pdf(file_path: Path) -> str:
    """
    Extract text content from a PDF file.

    Args:
        file_path: Path to the PDF file.

    Returns:
        Extracted text as a single string.

    Raises:
        FileNotFoundError: If the PDF file does not exist.
        PDFExtractionError: If the PDF cannot be read or parsed.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"PDF file not found: {file_path}")

    if file_path.suffix.lower() != ".pdf":
        raise ValueError(f"File is not a PDF: {file_path.suffix}")

    try:
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)

            if reader.is_encrypted:
                logger.warning("PDF is encrypted. Attempting decryption with empty password.")
                try:
                    reader.decrypt("")
                except Exception as exc:
                    raise PDFExtractionError(
                        "Cannot extract text from encrypted PDF without a password."
                    ) from exc

            text_pages: list[str] = []
            for page_num, page in enumerate(reader.pages, start=1):
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text_pages.append(page_text)
                except Exception as exc:
                    logger.warning("Failed to extract text from page %d: %s", page_num, exc)
                    continue

        if not text_pages:
            raise PDFExtractionError(
                "No extractable text found in the PDF. The file may be "
                "scanned or image-based."
            )

        full_text = "\n\n".join(text_pages)
        return full_text.strip()

    except PyPDF2.errors.PdfReadError as exc:
        raise PDFExtractionError(f"Failed to read PDF file: {exc}") from exc
    except (IOError, OSError) as exc:
        raise PDFExtractionError(f"I/O error while reading PDF: {exc}") from exc


def extract_text_from_upload(uploaded_file) -> str:
    """
    Extract text from a Streamlit UploadedFile object.

    Args:
        uploaded_file: A Streamlit UploadedFile (file-like object).

    Returns:
        Extracted text as a single string.

    Raises:
        PDFExtractionError: If extraction fails.
    """
    try:
        reader = PyPDF2.PdfReader(uploaded_file)

        if reader.is_encrypted:
            logger.warning("Uploaded PDF is encrypted. Attempting decryption.")
            try:
                reader.decrypt("")
            except Exception as exc:
                raise PDFExtractionError(
                    "Cannot extract text from encrypted PDF."
                ) from exc

        text_pages: list[str] = []
        for page_num, page in enumerate(reader.pages, start=1):
            try:
                page_text = page.extract_text()
                if page_text:
                    text_pages.append(page_text)
            except Exception as exc:
                logger.warning("Failed to extract text from page %d: %s", page_num, exc)
                continue

        if not text_pages:
            raise PDFExtractionError(
                "No extractable text found in the PDF. The file may be "
                "scanned or image-based."
            )

        full_text = "\n\n".join(text_pages)
        return full_text.strip()

    except PyPDF2.errors.PdfReadError as exc:
        raise PDFExtractionError(f"Failed to read PDF file: {exc}") from exc
    except Exception as exc:
        raise PDFExtractionError(f"Unexpected error during PDF extraction: {exc}") from exc
