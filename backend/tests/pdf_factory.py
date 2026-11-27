from pdfminer.fontmetrics import FONT_METRICS

# Glyph widths in 1/1000 of the font size, the same table pdfminer uses to place the characters
HELVETICA_WIDTHS = FONT_METRICS["Helvetica"][1]
# Gap that CV generators without space characters leave between words: about 2.8 pt at 10 pt,
# which is below pdfplumber's default fixed tolerance of 3 pt
WORD_GAP_FONT_RATIO = 0.28


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _text_width(text: str, font_size: float, char_spacing: float) -> float:
    return sum(HELVETICA_WIDTHS[char] for char in text) * font_size / 1000 + char_spacing * len(text)


def _line_ops(line: str, font_size: float, char_spacing: float, separate_words: bool) -> str:
    if not separate_words:
        return f"({_escape(line)}) Tj T* "
    # Each word is placed on its own and the gap between words is only an offset, with no space character
    ops = ""
    offset = 0.0
    for word in line.split():
        advance = _text_width(word, font_size, char_spacing) + WORD_GAP_FONT_RATIO * font_size
        ops += f"({_escape(word)}) Tj {advance:.2f} 0 Td "
        offset += advance
    # Td moves the start of the line, so it goes back to the left margin before the next line
    return ops + f"{-offset:.2f} 0 Td T* "


def make_pdf(
    lines: list[str],
    font_size: float = 12,
    separate_words: bool = False,
    letter_spacing: float = 0,
) -> bytes:
    """
    Builds a minimal single-page PDF with a text layer. An empty list gives a page without any text,
    which behaves like a scanned document for text extraction.
    separate_words writes every word as its own text object without space characters, and
    letter_spacing adds extra space between letters (Tc) as a fraction of the font size.
    """
    char_spacing = letter_spacing * font_size
    text_ops = "".join(_line_ops(line, font_size, char_spacing, separate_words) for line in lines)
    stream = (
        f"BT /F1 {font_size} Tf {font_size + 2} TL {char_spacing:.2f} Tc 72 720 Td {text_ops}ET".encode("latin-1")
        if lines
        else b""
    )
    return _pdf_document(stream)


def make_positioned_pdf(lines: list[tuple[float, float, str]], font_size: float = 12) -> bytes:
    """
    Builds a single-page PDF with every line placed at its own (x, y) point, e.g. two columns of a CV.
    """
    text_ops = "".join(f"1 0 0 1 {x} {y} Tm ({_escape(text)}) Tj " for x, y, text in lines)
    return _pdf_document(f"BT /F1 {font_size} Tf {text_ops}ET".encode("latin-1"))


def _pdf_document(stream: bytes) -> bytes:
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, body)

    xref_offset = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref_offset)
    return bytes(out)
