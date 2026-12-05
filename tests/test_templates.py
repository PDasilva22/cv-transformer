"""Tests del sistema de plantillas."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from generators.templates import TEMPLATES, get_template_css, list_templates


class TestTemplates:
    def test_three_extra_templates_registered(self):
        assert set(TEMPLATES) == {"modern", "creative", "academic"}

    def test_list_includes_harvard_first(self):
        names = list_templates()
        assert names[0] == "harvard"
        assert "modern" in names and "creative" in names and "academic" in names

    def test_get_known(self):
        assert "@page" in get_template_css("modern")
        assert "@page" in get_template_css("creative")
        assert "@page" in get_template_css("academic")

    def test_get_unknown_returns_none(self):
        assert get_template_css("nope") is None
        assert get_template_css("") is None
        assert get_template_css(None) is None

    def test_templates_are_distinct(self):
        css = [get_template_css(n) for n in ("modern", "creative", "academic")]
        assert len(set(css)) == 3


class TestGeneratorTemplateParam:
    def test_generate_with_each_template(self, tmp_path):
        """PDF real con cada plantilla (weasyprint requerido)."""
        pytest = __import__("pytest")
        try:
            import weasyprint  # noqa: F401
        except ImportError:
            pytest.skip("weasyprint no disponible")
        from generators.harvard_pdf import generate_harvard_pdf
        data = {"personal": {"nombre": "Ana Torres", "email": "a@e.com"},
                "experiencia": [{"empresa": "X", "cargo": "DS",
                                 "logros": ["uno"]}]}
        for tpl in ("harvard", "modern", "creative", "academic"):
            out = tmp_path / f"cv_{tpl}.pdf"
            path = generate_harvard_pdf(data, str(out), template=tpl)
            assert Path(path).exists()
            assert Path(path).stat().st_size > 1000

    def test_unknown_template_falls_back_to_harvard(self, tmp_path):
        """Plantilla inexistente NO rompe: cae a Harvard."""
        pytest = __import__("pytest")
        try:
            import weasyprint  # noqa: F401
        except ImportError:
            pytest.skip("weasyprint no disponible")
        from generators.harvard_pdf import generate_harvard_pdf
        data = {"personal": {"nombre": "A"}}
        out = tmp_path / "cv.pdf"
        path = generate_harvard_pdf(data, str(out), template="no-existe")
        assert Path(path).exists()
