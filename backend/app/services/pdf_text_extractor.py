import io
import math
import re

import pdfplumber
from pdfplumber.page import Page

from app.core.constants import PDF_COLUMN_GUTTER_MIN_WIDTH, PDF_COLUMN_SEARCH_RANGE, PDF_WORD_GAP_FONT_RATIO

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


def _column_gutter(page: Page) -> float | None:
    """
    Returns the middle of the widest vertical strip without characters in the middle part of the page,
    or None when no strip is wide enough to separate two columns.
    """
    occupied = set()
    for char in page.chars:
        if char["text"].strip():
            occupied.update(range(math.floor(char["x0"]), math.ceil(char["x1"]) + 1))

    start, end = (round(page.bbox[0] + ratio * page.width) for ratio in PDF_COLUMN_SEARCH_RANGE)
    best_width = 0
    best_middle = None
    run_start = None
    # end itself counts as occupied, so a free strip reaching the end of the range is closed too
    for x in range(start, end + 1):
        if x < end and x not in occupied:
            run_start = x if run_start is None else run_start
        elif run_start is not None:
            if x - run_start > best_width:
                best_width = x - run_start
                best_middle = (run_start + x) / 2
            run_start = None
    return best_middle if best_width >= PDF_COLUMN_GUTTER_MIN_WIDTH else None


def _page_text(page: Page) -> str:
    # Read row by row across the whole width, a sidebar and the main column would be mixed in the same lines
    gutter = _column_gutter(page)
    if gutter is None:
        parts = [page]
    else:
        # The bbox does not always start at (0, 0), and crop rejects a box outside the page
        x0, top, x1, bottom = page.bbox
        parts = [page.crop((x0, top, gutter, bottom)), page.crop((gutter, top, x1, bottom))]
    return "\n\n".join(part.extract_text(x_tolerance_ratio=PDF_WORD_GAP_FONT_RATIO) or "" for part in parts)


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
            pages = [_page_text(page) for page in pdf.pages]
    except Exception as exc:
        # pdfminer raises many unrelated exception types for malformed or encrypted input
        raise InvalidPDF from exc

    text = _normalize("\n\n".join(pages))
    if len(text) < MIN_EXTRACTED_TEXT_LENGTH:
        raise PDFHasNoText
    return text
