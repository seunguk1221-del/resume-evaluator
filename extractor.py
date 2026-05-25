"""PDF text extraction utilities."""
from __future__ import annotations

import pdfplumber


class PDFExtractionError(Exception):
    pass


def extract_text_from_pdf(file) -> str:
    """Extract plain text from a PDF file-like object.

    Args:
        file: A file path or binary file-like object (e.g. Streamlit UploadedFile).

    Returns:
        Extracted text with page breaks normalized to newlines.
    """
    try:
        pages: list[str] = []
        with pdfplumber.open(file) as pdf:
            if len(pdf.pages) == 0:
                raise PDFExtractionError("The PDF contains no pages.")
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                pages.append(page_text)
        text = "\n\n".join(pages).strip()
        if not text:
            raise PDFExtractionError(
                "No extractable text was found. The PDF may be scanned images — OCR is required."
            )
        return text
    except PDFExtractionError:
        raise
    except Exception as e:
        raise PDFExtractionError(f"Failed to parse PDF: {e}") from e
