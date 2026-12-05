"""
CV Transformer Pro — Tests E2E con Playwright
Pruebas de extremo a extremo para la interfaz de usuario
"""
import os
import sys
import pytest
import tempfile
from pathlib import Path


# ── Fixtures ──

@pytest.fixture(scope="session")
def browser():
    """Inicia navegador Playwright (chromium)"""
    try:
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        browser = pw.chromium.launch(headless=True)
        yield browser
        browser.close()
        pw.stop()
    except ImportError:
        pytest.skip("Playwright no instalado. Instala con: pip install playwright && playwright install chromium")


@pytest.fixture
def page(browser):
    """Crea una página nueva para cada test"""
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    yield page
    context.close()


@pytest.fixture
def base_url():
    """URL base del servidor (configurable via env)"""
    return os.environ.get("CV_TRANSFORMER_URL", "http://localhost:8009")


# ── Fixture: PDF de prueba ──

@pytest.fixture
def sample_pdf():
    """Crea un PDF de prueba con contenido de CV"""
    try:
        import fitz
        doc = fitz.open()
        page = doc.new_page()
        cv_text = """
        Ana Martínez Ruiz
        Email: ana.martinez@email.com
        Tel: +34 600 111 222
        LinkedIn: linkedin.com/in/anamartinez

        EXPERIENCIA
        EmpresaTech — Product Manager (2019-2024)
        - Lideré lanzamiento de 3 productos
        - Crecimiento de usuarios del 200%

        EDUCACIÓN
        Universidad de Barcelona — ADE (2014-2018)

        HABILIDADES
        Python, SQL, Tableau, Agile, Scrum
        """
        page.insert_text((72, 72), cv_text.strip(), fontsize=11)
        path = tempfile.mktemp(suffix=".pdf")
        doc.save(path)
        doc.close()
        yield path
        if os.path.exists(path):
            os.unlink(path)
    except ImportError:
        # Fallback: crear un PDF mínimo con fpdf2
        try:
            from fpdf import FPDF
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=11)
            pdf.multi_cell(0, 10, "Ana Martínez Ruiz\nEmail: ana@email.com\nPython Developer")
            path = tempfile.mktemp(suffix=".pdf")
            pdf.output(path)
            yield path
            if os.path.exists(path):
                os.unlink(path)
        except ImportError:
            pytest.skip("Ni PyMuPDF ni fpdf2 disponibles para crear PDF de prueba")


# ═══════════════════════════════════════
# TESTS E2E
# ═══════════════════════════════════════

class TestPageLoad:
    """Tests de carga de página"""

    def test_page_loads_successfully(self, page, base_url):
        page.goto(base_url)
        assert page.title() == "CV Transformer Pro — Harvard Format"

    def test_page_has_title(self, page, base_url):
        page.goto(base_url)
        title = page.locator("h1").first
        assert title.is_visible()

    def test_page_has_dropzone(self, page, base_url):
        page.goto(base_url)
        dropzone = page.locator("#dropzone")
        assert dropzone.is_visible()

    def test_page_has_providers(self, page, base_url):
        page.goto(base_url)
        # Debe mostrar las 4 opciones de provider
        providers = page.locator(".provider-option")
        assert providers.count() == 4

    def test_page_has_format_buttons(self, page, base_url):
        page.goto(base_url)
        pdf_btn = page.locator(".format-option").first
        docx_btn = page.locator(".format-option").last
        assert pdf_btn.is_visible()
        assert docx_btn.is_visible()

    def test_transform_button_disabled_initially(self, page, base_url):
        page.goto(base_url)
        btn = page.locator("#btn-transform")
        assert btn.is_disabled()


class TestUpload:
    """Tests de subida de archivos"""

    def test_upload_pdf_enables_button(self, page, base_url, sample_pdf):
        page.goto(base_url)
        # Subir archivo
        file_input = page.locator("#file-input")
        file_input.set_input_files(sample_pdf)
        # Esperar que se muestre el estado loaded
        page.wait_for_selector("#dropzone-loaded", state="visible", timeout=5000)
        # Botón debe estar habilitado
        btn = page.locator("#btn-transform")
        assert not btn.is_disabled()

    def test_upload_shows_filename(self, page, base_url, sample_pdf):
        page.goto(base_url)
        file_input = page.locator("#file-input")
        file_input.set_input_files(sample_pdf)
        page.wait_for_selector("#file-name", state="visible", timeout=5000)
        filename = page.locator("#file-name").text_content()
        assert len(filename) > 0

    def test_remove_file_resets_ui(self, page, base_url, sample_pdf):
        page.goto(base_url)
        file_input = page.locator("#file-input")
        file_input.set_input_files(sample_pdf)
        page.wait_for_selector("#dropzone-loaded", state="visible", timeout=5000)
        # Quitar archivo
        page.locator("#btn-remove").click()
        page.wait_for_selector("#dropzone-default", state="visible", timeout=5000)
        # Botón deshabilitado
        btn = page.locator("#btn-transform")
        assert btn.is_disabled()


class TestProviderSelection:
    """Tests de selección de provider"""

    def test_select_ollama_provider(self, page, base_url):
        page.goto(base_url)
        ollama_radio = page.locator('input[value="ollama"]')
        ollama_radio.check(force=True)
        assert ollama_radio.is_checked()

    def test_select_deepseek_provider(self, page, base_url):
        page.goto(base_url)
        deepseek_radio = page.locator('input[value="deepseek"]')
        deepseek_radio.check(force=True)
        assert deepseek_radio.is_checked()

    def test_select_nvidia_provider(self, page, base_url):
        page.goto(base_url)
        nvidia_radio = page.locator('input[value="nvidia"]')
        nvidia_radio.check(force=True)
        assert nvidia_radio.is_checked()


class TestViewSwitching:
    """Tests de cambio de vistas"""

    def test_switch_to_compare_view(self, page, base_url):
        page.goto(base_url)
        compare_tab = page.locator('.view-tab[data-view="compare"]')
        compare_tab.click()
        assert "active" in compare_tab.get_attribute("class")

    def test_switch_to_history_view(self, page, base_url):
        page.goto(base_url)
        history_tab = page.locator('.view-tab[data-view="history"]')
        history_tab.click()
        assert "active" in history_tab.get_attribute("class")
        # Historia vacía debe mostrar mensaje
        empty = page.locator("#history-empty")
        assert empty.is_visible()


class TestKeyboardShortcuts:
    """Tests de atajos de teclado"""

    def test_question_mark_opens_shortcuts(self, page, base_url):
        page.goto(base_url)
        page.keyboard.press("?")
        modal = page.locator("#shortcuts-modal")
        assert modal.is_visible()

    def test_escape_closes_shortcuts(self, page, base_url):
        page.goto(base_url)
        page.keyboard.press("?")
        page.wait_for_selector("#shortcuts-modal", state="visible", timeout=3000)
        page.keyboard.press("Escape")
        modal = page.locator("#shortcuts-modal")
        assert not modal.is_visible()


class TestTheme:
    """Tests de cambio de tema"""

    def test_theme_toggle_button_exists(self, page, base_url):
        page.goto(base_url)
        theme_btn = page.locator("#btn-theme")
        assert theme_btn.is_visible()

    def test_theme_toggle_changes_attribute(self, page, base_url):
        page.goto(base_url)
        initial = page.locator("html").get_attribute("data-theme")
        page.locator("#btn-theme").click()
        new_theme = page.locator("html").get_attribute("data-theme")
        assert new_theme != initial


class TestAPIHealth:
    """Tests de health de la API vía frontend"""

    def test_api_health_via_page(self, page, base_url):
        resp = page.request.get(f"{base_url}/api/health")
        assert resp.ok
        data = resp.json()
        assert data["status"] == "ok"
        assert data["version"] == "2.0.0"
