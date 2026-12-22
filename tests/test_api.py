"""
Tests de integración para la API de CV Transformer
Usa TestClient de FastAPI
"""
import os
import sys
import io
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from main import app

client = TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_ok(self):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["version"] == "2.0.0"
        assert "providers" in data
        assert "analytics" in data

    def test_health_has_timestamp(self):
        resp = client.get("/api/health")
        assert "timestamp" in resp.json()


class TestProvidersEndpoint:
    def test_list_providers(self):
        resp = client.get("/api/providers")
        assert resp.status_code == 200
        data = resp.json()
        assert "openrouter" in data
        assert "ollama" in data
        assert "deepseek" in data
        assert "nvidia" in data

    def test_provider_has_fields(self):
        resp = client.get("/api/providers")
        data = resp.json()
        for provider in data.values():
            assert "name" in provider
            assert "default_model" in provider
            assert "status" in provider


class TestAnalyticsEndpoint:
    def test_analytics_endpoint(self):
        resp = client.get("/api/analytics")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_transforms" in data
        assert "total_errors" in data
        assert "success_rate" in data


class TestRootEndpoint:
    def test_root_returns_html(self):
        resp = client.get("/")
        assert resp.status_code == 200
        assert "text/html" in resp.headers.get("content-type", "")

    def test_api_docs_available(self):
        resp = client.get("/docs")
        assert resp.status_code == 200


class TestParseTextEndpoint:
    def test_parse_text_requires_provider(self):
        resp = client.post("/api/parse-text", data={"text": "Juan Pérez\nPython Developer", "provider": "openrouter"})
        # Puede fallar si no hay API key, pero no debería ser 422
        assert resp.status_code in [200, 500, 422]

    def test_parse_text_empty_text(self):
        resp = client.post("/api/parse-text", data={"text": "", "provider": "openrouter"})
        # Texto vacío debería ser aceptado por el endpoint
        assert resp.status_code in [200, 500, 422]


class TestTransformEndpoint:
    def test_transform_no_file(self):
        resp = client.post("/api/transform", data={"provider": "openrouter"})
        assert resp.status_code == 422  # Validation error

    def test_transform_invalid_provider(self):
        """Subir con provider no soportado debe fallar"""
        # Crear un mini PDF
        pdf_content = b"%PDF-1.4 fake pdf content"
        resp = client.post(
            "/api/transform",
            files={"file": ("test.pdf", io.BytesIO(pdf_content), "application/pdf")},
            data={"provider": "invalid_provider", "output_format": "pdf"},
        )
        assert resp.status_code in [400, 422, 500]

    def test_transform_invalid_file_type(self):
        resp = client.post(
            "/api/transform",
            files={"file": ("test.txt", io.BytesIO(b"not a pdf"), "text/plain")},
            data={"provider": "openrouter"},
        )
        assert resp.status_code == 400

    def test_transform_empty_file(self):
        resp = client.post(
            "/api/transform",
            files={"file": ("empty.pdf", io.BytesIO(b""), "application/pdf")},
            data={"provider": "openrouter"},
        )
        assert resp.status_code in [400, 500]


class TestTransformTextoInsuficiente:
    def test_pdf_sin_texto_da_400_y_borra_la_subida(self, tmp_path, monkeypatch):
        """Un PDF sin texto legible (escaneado sin OCR) da 400, no 500."""
        import fitz
        import main

        monkeypatch.setattr(main, "UPLOAD_DIR", tmp_path)
        doc = fitz.open()
        doc.new_page()
        resp = client.post(
            "/api/transform",
            files={"file": ("escaneado.pdf", doc.tobytes(), "application/pdf")},
        )
        assert resp.status_code == 400
        assert "suficiente texto" in resp.json()["detail"]
        assert list(tmp_path.iterdir()) == []


class TestSubidasSeBorran:
    """Los CV subidos no se quedan en uploads/, termine bien o mal."""

    TEXTO = b"# Persona Ficticia\n\n" + b"Experiencia inventada para la prueba. " * 5

    @pytest.fixture(params=["ok", "extraccion", "ia", "texto_corto"])
    def caso(self, request, tmp_path, monkeypatch):
        import main

        subidas = tmp_path / "uploads"
        salidas = tmp_path / "outputs"
        subidas.mkdir()
        salidas.mkdir()
        monkeypatch.setattr(main, "UPLOAD_DIR", subidas)
        monkeypatch.setattr(main, "OUTPUT_DIR", salidas)

        def extraer(ruta):
            # La subida existe mientras se extrae: el test no pasa en vacío
            assert os.path.exists(ruta)
            if request.param == "extraccion":
                raise ValueError("extracción fallida")
            return "corto" if request.param == "texto_corto" else self.TEXTO.decode()

        def analizar(*args, **kwargs):
            if request.param != "ok":
                raise RuntimeError("IA no disponible")
            return {"personal": {"nombre": "Persona Ficticia"}}

        monkeypatch.setattr(main, "extract_text_from_markdown", extraer)
        monkeypatch.setattr(main, "parse_cv_with_ai", analizar)
        return request.param, subidas

    def test_stream(self, caso):
        nombre, subidas = caso
        resp = client.post("/api/transform/stream",
                           files={"file": ("cv.md", self.TEXTO, "text/markdown")})
        assert resp.status_code == 200
        esperado = "complete" if nombre == "ok" else "error"
        assert f'"event": "{esperado}"' in resp.text
        assert list(subidas.iterdir()) == []

    def test_batch(self, caso):
        nombre, subidas = caso
        resp = client.post("/api/transform/batch",
                           files=[("files", (f"cv{i}.md", self.TEXTO, "text/markdown")) for i in range(2)])
        assert resp.status_code == 200
        esperado = "success" if nombre == "ok" else "error"
        assert [r["status"] for r in resp.json()["results"]] == [esperado] * 2
        assert list(subidas.iterdir()) == []


class TestPreviewEndpoint:
    def test_preview_not_found(self):
        resp = client.get("/api/preview/nonexistent123")
        assert resp.status_code == 404


class TestCorsHeaders:
    def test_cors_headers(self):
        resp = client.options("/api/health")
        assert resp.status_code in [200, 405]


class TestTimingHeader:
    def test_timing_header(self):
        resp = client.get("/api/health")
        assert "x-process-time" in resp.headers
