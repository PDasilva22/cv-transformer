"""
Tests para el parser de CV con IA
Simula respuestas de providers para evitar llamadas reales
"""
import os
import sys
import json
import pytest
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from parser import parse_cv_with_ai, _clean_json_response

# ── Fixtures ──

SAMPLE_CV_TEXT = """
Juan Pérez García
Email: juan.perez@email.com
Tel: +34 600 000 000
LinkedIn: linkedin.com/in/juanperez

RESUMEN
Desarrollador Full Stack con 5 años de experiencia en Python y React.
Apasionado por la inteligencia artificial y el clean code.

EXPERIENCIA
TechCorp — Senior Developer (2020-2023)
- Lideré equipo de 5 desarrolladores
- Implementé CI/CD con GitHub Actions
- Reduje tiempo de deploy en un 60%

StartupXYZ — Junior Developer (2018-2020)
- Desarrollo de API REST con FastAPI
- Integración de pasarelas de pago

EDUCACIÓN
Universidad Politécnica — Ingeniería Informática (2014-2018)

HABILIDADES
Python, JavaScript, React, FastAPI, Docker, PostgreSQL, Git

IDIOMAS
Español (nativo), Inglés (C1)

CERTIFICACIONES
AWS Solutions Architect (2022)
"""

MOCK_CV_JSON = {
    "personal": {
        "nombre": "Juan Pérez García",
        "email": "juan.perez@email.com",
        "telefono": "+34 600 000 000",
        "ubicacion": "",
        "linkedin": "linkedin.com/in/juanperez",
        "github": "",
        "web": "",
        "idioma_cv": "es",
    },
    "resumen": "Desarrollador Full Stack con 5 años de experiencia en Python y React.",
    "experiencia": [
        {
            "empresa": "TechCorp",
            "cargo": "Senior Developer",
            "fechas": "2020-2023",
            "ubicacion": "",
            "descripcion": "Lideré equipo de 5 desarrolladores",
            "logros": ["Implementé CI/CD con GitHub Actions", "Reduje tiempo de deploy en un 60%"],
        },
        {
            "empresa": "StartupXYZ",
            "cargo": "Junior Developer",
            "fechas": "2018-2020",
            "ubicacion": "",
            "descripcion": "Desarrollo de API REST con FastAPI",
            "logros": ["Integración de pasarelas de pago"],
        },
    ],
    "educacion": [
        {
            "institucion": "Universidad Politécnica",
            "titulo": "Ingeniería Informática",
            "campo": "",
            "fechas": "2014-2018",
            "notas": "",
        }
    ],
    "habilidades": ["Python", "JavaScript", "React", "FastAPI", "Docker", "PostgreSQL", "Git"],
    "idiomas": ["Español (nativo)", "Inglés (C1)"],
    "certificaciones": ["AWS Solutions Architect (2022)"],
    "proyectos": [],
}


# ── Tests: Clean JSON ──

class TestCleanJsonResponse:
    def test_clean_valid_json(self):
        result = _clean_json_response('{"name": "Test"}')
        assert result["name"] == "Test"

    def test_clean_json_with_markdown(self):
        result = _clean_json_response('```json\n{"name": "Test"}\n```')
        assert result["name"] == "Test"

    def test_clean_json_with_text_before(self):
        result = _clean_json_response('Here is the result: {"name": "Test"}')
        assert result["name"] == "Test"

    def test_clean_invalid_json_returns_fallback(self):
        result = _clean_json_response("This is not JSON at all")
        assert "personal" in result
        assert "_error" in result

    def test_clean_empty_string(self):
        result = _clean_json_response("")
        assert "_error" in result


# ── Tests: Parsing (mocked providers) ──

class TestParseCvWithAi:
    @patch("parser.call_openrouter")
    def test_parse_with_openrouter(self, mock_call):
        mock_call.return_value = json.dumps(MOCK_CV_JSON)
        result = parse_cv_with_ai(SAMPLE_CV_TEXT, provider="openrouter")
        assert result["personal"]["nombre"] == "Juan Pérez García"
        assert len(result["experiencia"]) == 2
        assert len(result["habilidades"]) == 7
        assert result["personal"]["email"] == "juan.perez@email.com"

    @patch("parser.call_ollama")
    def test_parse_with_ollama(self, mock_call):
        mock_call.return_value = json.dumps(MOCK_CV_JSON)
        result = parse_cv_with_ai(SAMPLE_CV_TEXT, provider="ollama")
        assert result["personal"]["nombre"] == "Juan Pérez García"
        assert len(result["educacion"]) == 1

    @patch("parser.call_deepseek")
    def test_parse_with_deepseek(self, mock_call):
        mock_call.return_value = json.dumps(MOCK_CV_JSON)
        result = parse_cv_with_ai(SAMPLE_CV_TEXT, provider="deepseek")
        assert len(result["certificaciones"]) == 1

    @patch("parser.call_nvidia")
    def test_parse_with_nvidia(self, mock_call):
        mock_call.return_value = json.dumps(MOCK_CV_JSON)
        result = parse_cv_with_ai(SAMPLE_CV_TEXT, provider="nvidia")
        assert len(result["idiomas"]) == 2

    @patch("parser.call_openrouter")
    def test_parse_fills_missing_fields(self, mock_call):
        incomplete = {"personal": {"nombre": "Ana"}}
        mock_call.return_value = json.dumps(incomplete)
        result = parse_cv_with_ai(SAMPLE_CV_TEXT, provider="openrouter")
        assert "experiencia" in result
        assert "educacion" in result
        assert "habilidades" in result
        # Debe tener arrays vacíos como fallback
        assert isinstance(result["experiencia"], list)
        assert isinstance(result["habilidades"], list)

    @patch("parser.call_openrouter")
    def test_parse_handles_malformed_response(self, mock_call):
        mock_call.return_value = "Not JSON at all, just some text"
        result = parse_cv_with_ai(SAMPLE_CV_TEXT, provider="openrouter")
        assert "personal" in result
        assert "_error" in result
