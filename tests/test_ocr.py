r"""Tests del OCR para PDFs escaneados."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from extractor import (_tesseract_available, extract_text_from_pdf,
                       extract_text_ocr)


def _make_scanned_pdf(path, lines):
    """PDF REALMENTE escaneado: imagen renderizada, sin capa de texto."""
    import fitz
    doc = fitz.open()
    page = doc.new_page(width=400, height=200)
    y = 60
    for line in lines:
        page.insert_text((50, y), line, fontsize=24)
        y += 40
    pix = page.get_pixmap(dpi=150)
    import io
    img_bytes = pix.tobytes("png")
    doc2 = fitz.open()
    page2 = doc2.new_page(width=400, height=200)
    page2.insert_image(page2.rect, stream=img_bytes)
    doc2.save(str(path))
    return path


def _make_text_pdf(path, lines):
    import fitz
    doc = fitz.open()
    page = doc.new_page(width=400, height=200)
    y = 60
    for line in lines:
        page.insert_text((50, y), line, fontsize=12)
        y += 20
    doc.save(str(path))
    return path


class TestScannedPdfs:
    def test_scanned_pdf_has_no_text_layer(self, tmp_path):
        p = _make_scanned_pdf(tmp_path / "scan.pdf", ["Ana Torres"])
        import fitz
        assert fitz.open(str(p))[0].get_text().strip() == ""

    @pytest.mark.skipif(not _tesseract_available(),
                        reason="tesseract no disponible en este entorno")
    def test_ocr_extracts_scanned_text(self, tmp_path):
        p = _make_scanned_pdf(tmp_path / "scan.pdf",
                               ["Ana Torres", "Data Scientist"])
        text = extract_text_from_pdf(str(p))
        assert "Ana Torres" in text
        assert "Data Scientist" in text

    def test_text_pdf_skips_ocr(self, tmp_path):
        """Un PDF con capa de texto no necesita (ni espera) OCR."""
        p = _make_text_pdf(tmp_path / "normal.pdf", ["Hola Mundo"])
        text = extract_text_from_pdf(str(p))
        assert "Hola Mundo" in text

    def test_ocr_graceful_without_tesseract(self, tmp_path, monkeypatch):
        """Sin tesseract, un PDF escaneado devuelve vacío — sin crash."""
        p = _make_scanned_pdf(tmp_path / "scan.pdf", ["X"])
        monkeypatch.setattr("extractor._tesseract_available", lambda: False)
        text = extract_text_from_pdf(str(p))
        assert text == ""
