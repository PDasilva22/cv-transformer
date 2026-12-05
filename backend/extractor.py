"""
Extractor de texto de PDFs — PyMuPDF (fitz)
Maneja PDFs de cualquier origen: Canva, Word exportado, LaTeX, etc.
"""
import os
import fitz  # PyMuPDF


def extract_text_from_pdf(filepath: str, ocr: bool = True) -> str:
    """
    Extrae todo el texto de un PDF preservando el orden de lectura.
    Retorna un string con el contenido completo.
    """
    doc = fitz.open(filepath)
    full_text = []

    for page_num, page in enumerate(doc, 1):
        # Método 1: Extracción por bloques (mejor para layouts complejos)
        blocks = page.get_text("blocks")
        # Ordenar blocks por posición vertical, luego horizontal
        blocks.sort(key=lambda b: (b[1], b[0]))

        page_text = []
        for block in blocks:
            text = block[4].strip() if len(block) > 4 and isinstance(block[4], str) else ""
            if text and len(text) > 1:  # Ignorar líneas vacías o de 1 char
                page_text.append(text)

        if page_text:
            full_text.append(f"--- Página {page_num} ---")
            full_text.append("\n".join(page_text))

    doc.close()
    result = "\n\n".join(full_text)

    # PDF escaneado: sin capa de texto -> OCR
    if not result.strip() and ocr:
        if _tesseract_available():
            try:
                result = extract_text_ocr(filepath)
            except Exception as e:
                result = ""
        else:
            # fallback honesto: nada que hacer sin tesseract
            result = ""

    return result


def extract_text_with_positions(filepath: str) -> list[dict]:
    """
    Extrae texto con coordenadas (para debugging visual).
    Retorna lista de {text, x, y, w, h, page}.
    """
    doc = fitz.open(filepath)
    entries = []

    for page_num, page in enumerate(doc, 1):
        blocks = page.get_text("blocks")
        for block in blocks:
            if len(block) >= 5 and isinstance(block[4], str):
                text = block[4].strip()
                if text:
                    entries.append({
                        "text": text,
                        "x": block[0],
                        "y": block[1],
                        "w": block[2] - block[0],
                        "h": block[3] - block[1],
                        "page": page_num,
                    })

def extract_metadata(filepath: str) -> dict:
    """
    Extrae metadatos del PDF: páginas, autor, título, etc.
    """
    doc = fitz.open(filepath)
    meta = doc.metadata or {}
    info = {
        "pages": len(doc),
        "title": meta.get("title", ""),
        "author": meta.get("author", ""),
        "subject": meta.get("subject", ""),
        "format": meta.get("format", "PDF"),
        "file_size": os.path.getsize(filepath) if os.path.exists(filepath) else 0,
    }
    doc.close()
    return info


# ── OCR para PDFs escaneados ──────────────────────────────────────

def _tesseract_available() -> bool:
    """True si pytesseract y el binario tesseract responden."""
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def _ocr_page(page, dpi: int = 150) -> str:
    """Renderiza una página a imagen y la pasa por Tesseract."""
    import pytesseract
    from PIL import Image
    import io
    pix = page.get_pixmap(dpi=dpi)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(img).strip()


def extract_text_ocr(filepath: str) -> str:
    """OCR completo de un PDF (una página tras otra)."""
    doc = fitz.open(filepath)
    full_text = []
    for page_num, page in enumerate(doc, 1):
        text = _ocr_page(page)
        if text:
            full_text.append(f"--- Página {page_num} ---")
            full_text.append(text)
    doc.close()
    return "\n\n".join(full_text)
