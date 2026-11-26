import io
import re

import pdfplumber

from app.core.constants import PDF_WORD_GAP_FONT_RATIO

MAX_PDF_SIZE_BYTES = 5 * 1024 * 1024
# Below this many characters we assume the PDF has no text layer (e.g. a scan)
MIN_EXTRACTED_TEXT_LENGTH = 50

PDF_MAGIC = b"%PDF-"


class PDFExtractionError(Exception):
    pass


class PDFTooLarge(PDFExtractionError):
    pass


class InvalidPDF(PDFExtractionError):
    pass


class PDFHasNoText(PDFExtractionError):
    pass


def _normalize(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    # Collapse runs of blank lines into a single blank line
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def extract_text_from_pdf(data: bytes) -> str:
    """
    Extracts the text layer of a PDF. No OCR - scanned documents raise PDFHasNoText.
    """
    if len(data) > MAX_PDF_SIZE_BYTES:
        raise PDFTooLarge
    if not data.startswith(PDF_MAGIC):
        raise InvalidPDF

    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            pages = [page.extract_text(x_tolerance_ratio=PDF_WORD_GAP_FONT_RATIO) or "" for page in pdf.pages]
    except Exception as exc:
        # pdfminer raises many unrelated exception types for malformed or encrypted input
        raise InvalidPDF from exc

    text = _normalize("\n\n".join(pages))
    if len(text) < MIN_EXTRACTED_TEXT_LENGTH:
        raise PDFHasNoText
    return text
