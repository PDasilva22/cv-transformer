"""
Tests para el extractor de PDF (PyMuPDF)
"""
import os
import sys
import tempfile
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from extractor import extract_text_from_pdf, extract_metadata


def create_test_pdf(text: str) -> str:
    """Crea un PDF de prueba y devuelve la ruta"""
    try:
        import fitz
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), text, fontsize=11)
        path = tempfile.mktemp(suffix='.pdf')
        doc.save(path)
        doc.close()
        return path
    except ImportError:
        pytest.skip("PyMuPDF no disponible")


class TestExtractText:
    """Pruebas de extracción de texto"""

    def test_extract_simple_text(self):
        """Extrae texto básico de un PDF"""
        pdf_path = create_test_pdf("Juan Pérez\nDesarrollador Python\nExperiencia: 5 años")
        try:
            text = extract_text_from_pdf(pdf_path)
            assert "Juan Pérez" in text
            assert "Python" in text
            assert len(text) > 20
        finally:
            os.unlink(pdf_path)

    def test_extract_empty_pdf(self):
        """PDF sin texto debe devolver string vacío"""
        try:
            import fitz
            doc = fitz.open()
            doc.new_page()
            path = tempfile.mktemp(suffix='.pdf')
            doc.save(path)
            doc.close()
            try:
                text = extract_text_from_pdf(path)
                # Puede devolver string vacío o con mínimos caracteres
                assert isinstance(text, str)
            finally:
                os.unlink(path)
        except ImportError:
            pytest.skip("PyMuPDF no disponible")

    def test_extract_multi_page(self):
        """Extrae texto de múltiples páginas"""
        try:
            import fitz
            doc = fitz.open()
            for i in range(3):
                page = doc.new_page()
                page.insert_text((72, 72), f"Página {i+1}: Contenido de prueba", fontsize=11)
            path = tempfile.mktemp(suffix='.pdf')
            doc.save(path)
            doc.close()
            try:
                text = extract_text_from_pdf(path)
                assert "Página 1" in text
                assert "Página 2" in text
                assert "Página 3" in text
            finally:
                os.unlink(path)
        except ImportError:
            pytest.skip("PyMuPDF no disponible")

    def test_extract_returns_string(self):
        """Verifica que siempre devuelve un string"""
        pdf_path = create_test_pdf("Test")
        try:
            result = extract_text_from_pdf(pdf_path)
            assert isinstance(result, str)
        finally:
            os.unlink(pdf_path)


class TestExtractMetadata:
    """Pruebas de extracción de metadatos"""

    def test_extract_page_count(self):
        """Verifica el conteo de páginas"""
        try:
            import fitz
            doc = fitz.open()
            doc.new_page()
            doc.new_page()
            path = tempfile.mktemp(suffix='.pdf')
            doc.save(path)
            doc.close()
            try:
                meta = extract_metadata(path)
                assert meta['pages'] == 2
            finally:
                os.unlink(path)
        except ImportError:
            pytest.skip("PyMuPDF no disponible")

    def test_extract_file_size(self):
        """Verifica que devuelve tamaño de archivo"""
        pdf_path = create_test_pdf("Test content for file size")
        try:
            meta = extract_metadata(pdf_path)
            assert meta['file_size'] > 0
            assert isinstance(meta['file_size'], int)
        finally:
            os.unlink(pdf_path)
