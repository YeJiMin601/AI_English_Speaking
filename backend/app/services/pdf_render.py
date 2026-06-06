"""Render PDF pages to PNG bytes for OCR fallback."""

import io

MAX_OCR_PAGES = 5
RENDER_SCALE = 2.0


def pdf_pages_to_png_bytes(data: bytes, *, max_pages: int = MAX_OCR_PAGES) -> list[bytes]:
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PDF OCR requires pymupdf. Install with: pip install pymupdf") from exc

    doc = fitz.open(stream=data, filetype="pdf")
    images: list[bytes] = []
    matrix = fitz.Matrix(RENDER_SCALE, RENDER_SCALE)
    try:
        for index, page in enumerate(doc):
            if index >= max_pages:
                break
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            images.append(pixmap.tobytes("png"))
    finally:
        doc.close()
    return images
