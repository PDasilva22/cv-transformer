r"""Tests del generador LaTeX de Harvard."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from generators.harvard_latex import generate_harvard_latex, _tex_escape


class TestTexEscape:
    def test_escapes_specials(self):
        assert _tex_escape("100% & $5 #3 _x {y}") == \
            r"100\% \& \$5 \#3 \_x \{y\}"

    def test_empty(self):
        assert _tex_escape("") == ""


class TestGenerateLatex:
    def test_full_document_structure(self):
        data = {
            "personal": {"nombre": "Ana Torres", "email": "ana@ex.com",
                         "ubicacion": "Málaga"},
            "resumenes": {"default": "Data Scientist"},
            "experiencia": [{"empresa": "HealthAI", "rol": "Senior DS",
                             "periodo": "2023-Presente", "ubicacion": "Barcelona",
                             "logros": ["Modelo BERT", "Pipeline MLflow"]}],
            "educacion": [{"titulo": "Máster IA", "centro": "UPM", "anio": 2022}],
            "habilidades": {"ml": ["PyTorch", "sklearn"]},
        }
        tex = generate_harvard_latex(data)
        assert r"\documentclass" in tex
        assert r"\begin{document}" in tex and r"\end{document}" in tex
        assert "Ana Torres" in tex
        assert "HealthAI" in tex and "Senior DS" in tex
        assert "PyTorch" in tex

    def test_empty_sections_dropped(self):
        tex = generate_harvard_latex({"personal": {"nombre": "X"}})
        assert "EXPERIENCIA" not in tex

    def test_latex_compilable_markers(self):
        """El nombre con & y % debe quedar escapado."""
        tex = generate_harvard_latex({
            "personal": {"nombre": "A & B 100%"},
        })
        assert r"A \& B 100\%" in tex
