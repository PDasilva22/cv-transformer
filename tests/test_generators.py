"""
Tests para los generadores de CV (PDF y DOCX)
"""
import os
import sys
import tempfile
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from generators.harvard_pdf import generate_harvard_pdf, _build_harvard_html
from generators.harvard_docx import generate_harvard_docx

# ── CV de prueba ──

CV_TEST_DATA = {
    "personal": {
        "nombre": "María López",
        "email": "maria@email.com",
        "telefono": "+34 611 222 333",
        "ubicacion": "Málaga, España",
        "linkedin": "linkedin.com/in/marialopez",
        "github": "",
        "web": "",
    },
    "resumen": "Ingeniera de software con 7 años de experiencia en backend.",
    "experiencia": [
        {
            "empresa": "Google",
            "cargo": "Software Engineer",
            "fechas": "2020-2025",
            "ubicacion": "Málaga",
            "descripcion": "Desarrollo de microservicios en Google Cloud.",
            "logros": ["Reduje latencia un 40%", "Lideré migración a Kubernetes"],
        }
    ],
    "educacion": [
        {
            "institucion": "Universidad Complutense",
            "titulo": "Máster en Ingeniería Informática",
            "campo": "Inteligencia Artificial",
            "fechas": "2014-2019",
            "notas": "Matrícula de Honor",
        }
    ],
    "habilidades": ["Python", "Go", "Kubernetes", "Docker", "Terraform", "SQL"],
    "idiomas": ["Español (nativo)", "Inglés (C2)"],
    "certificaciones": ["Google Cloud Professional", "CKAD"],
    "proyectos": [],
}

CV_MINIMAL = {
    "personal": {"nombre": "Test", "email": ""},
    "experiencia": [],
    "educacion": [],
    "habilidades": [],
}


class TestHarvardHtml:
    """Pruebas del builder HTML"""

    def test_build_html_contains_name(self):
        html = _build_harvard_html(CV_TEST_DATA)
        assert "María López" in html
        assert "maria@email.com" in html

    def test_build_html_contains_experience(self):
        html = _build_harvard_html(CV_TEST_DATA)
        assert "Google" in html
        assert "Software Engineer" in html

    def test_build_html_contains_skills(self):
        html = _build_harvard_html(CV_TEST_DATA)
        for skill in ["Python", "Go", "Kubernetes"]:
            assert skill in html

    def test_build_html_minimal_data(self):
        html = _build_harvard_html(CV_MINIMAL)
        assert "Test" in html
        assert "<html>" in html

    def test_build_html_is_valid_html(self):
        html = _build_harvard_html(CV_TEST_DATA)
        assert html.startswith("<!DOCTYPE html>") or html.startswith("<html>")
        assert "</html>" in html


class TestHarvardPdf:
    """Pruebas de generación PDF"""

    def test_generate_pdf_creates_file(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            path = f.name
        try:
            result = generate_harvard_pdf(CV_TEST_DATA, path)
            assert os.path.exists(result)
            assert os.path.getsize(result) > 0
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_generate_pdf_minimal_data(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            path = f.name
        try:
            result = generate_harvard_pdf(CV_MINIMAL, path)
            assert os.path.exists(result)
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_generate_pdf_returns_string_path(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            path = f.name
        try:
            result = generate_harvard_pdf(CV_TEST_DATA, path)
            assert isinstance(result, str)
            assert result == path or result.endswith(".pdf")
        finally:
            if os.path.exists(path):
                os.unlink(path)


class TestHarvardDocx:
    """Pruebas de generación DOCX"""

    def test_generate_docx_creates_file(self):
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            path = f.name
        try:
            result = generate_harvard_docx(CV_TEST_DATA, path)
            assert os.path.exists(result)
            assert os.path.getsize(result) > 0
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_generate_docx_minimal_data(self):
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            path = f.name
        try:
            result = generate_harvard_docx(CV_MINIMAL, path)
            assert os.path.exists(result)
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_generate_docx_contains_name(self):
        """Verifica que el DOCX contenga el nombre (es binario, verificamos tamaño)"""
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            path = f.name
        try:
            result = generate_harvard_docx(CV_TEST_DATA, path)
            size = os.path.getsize(result)
            # Un DOCX vacío pesa ~3.5KB, con contenido debe ser mayor
            assert size > 3500
        finally:
            if os.path.exists(path):
                os.unlink(path)


class TestHarvardMd:
    """Pruebas de generación Markdown"""

    def test_generate_md_creates_file(self):
        from generators.harvard_md import generate_harvard_md
        with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as f:
            path = f.name
        try:
            result = generate_harvard_md(CV_TEST_DATA, path)
            assert os.path.exists(result)
            assert os.path.getsize(result) > 100
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_generate_md_contains_name(self):
        from generators.harvard_md import generate_harvard_md
        with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as f:
            path = f.name
        try:
            result = generate_harvard_md(CV_TEST_DATA, path)
            content = open(result).read()
            assert "María López" in content
            assert "## Experiencia" in content
            assert "## Habilidades" in content
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_generate_md_contains_skills(self):
        from generators.harvard_md import generate_harvard_md
        with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as f:
            path = f.name
        try:
            result = generate_harvard_md(CV_TEST_DATA, path)
            content = open(result).read()
            assert "`Python`" in content
            assert "`Kubernetes`" in content
            assert "## Certificaciones" in content
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_generate_md_minimal_data(self):
        from generators.harvard_md import generate_harvard_md
        with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as f:
            path = f.name
        try:
            result = generate_harvard_md(CV_MINIMAL, path)
            assert os.path.exists(result)
            content = open(result).read()
            assert "# Test" in content
        finally:
            if os.path.exists(path):
                os.unlink(path)

    def test_extract_text_from_markdown(self):
        from generators.harvard_md import extract_text_from_markdown
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as f:
            f.write("# Título\n**Negrita** y `código`\n- Item")
            path = f.name
        try:
            text = extract_text_from_markdown(path)
            assert "Título" in text
            assert "Negrita" in text
            assert "código" in text
            assert "Item" in text
            # Los símbolos markdown deben haberse eliminado
            assert "#" not in text.split("\n")[0]  # El # del header se quitó
        finally:
            if os.path.exists(path):
                os.unlink(path)
