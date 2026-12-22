"""Plantillas de estilo para el generador de CVs (PDF).

Cada plantilla es un CSS completo pensado para el HTML semántico que
construye _build_harvard_html(): la estructura no cambia, solo el
estilo. generate_harvard_pdf(template=X) las selecciona.

Harvard es la plantilla por defecto y vive en harvard_pdf.py
(HARVARD_CSS); las demás aquí.
"""

TEMPLATES = {}

# Disposición que necesita el HTML común en cualquier plantilla: sin esto,
# empresa y fechas (o las habilidades entre sí) salen pegadas.
LAYOUT_CSS = """
.item-header, .item-subheader { display: flex; justify-content: space-between; }
.skills-list { display: flex; flex-wrap: wrap; gap: 3pt 12pt; }
.experience-item, .education-item { margin-bottom: 8pt; }
"""

MODERN_CSS = """
@page { size: A4; margin: 1.6cm 1.6cm; }
body { font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
       font-size: 10.5pt; line-height: 1.5; color: #212529; }
h1 { font-size: 24pt; font-weight: 300; letter-spacing: 4pt;
     text-transform: uppercase; text-align: left; margin: 0;
     color: #0d6efd; }
.contact-bar { text-align: left; font-size: 9.5pt; color: #495057;
               margin: 6pt 0 0 0; padding-bottom: 10pt;
               border-bottom: 2.5pt solid #0d6efd; }
.contact-bar span { margin: 0 5pt; }
.contact-bar a { color: #0d6efd; text-decoration: none; }
.section-title { font-size: 11pt; font-weight: 600; color: #0d6efd;
                 text-transform: uppercase; letter-spacing: 1pt;
                 margin: 14pt 0 6pt 0; }
.item-header { display: flex; justify-content: space-between;
               font-weight: 600; font-size: 10.5pt; }
.item-subheader { display: flex; justify-content: space-between;
                  font-style: italic; color: #6c757d; font-size: 9.5pt; }
.item-desc { margin: 4pt 0; color: #343a40; }
ul.logros { margin: 4pt 0 8pt 0; padding-left: 14pt; }
ul.logros li { margin-bottom: 2pt; }
"""

CREATIVE_CSS = """
@page { size: A4; margin: 0; }
body { font-family: 'Trebuchet MS', Verdana, sans-serif; font-size: 10pt;
       line-height: 1.5; color: #2b2d42; margin: 0; }
h1 { font-size: 26pt; font-weight: 700; margin: 24pt 0 2pt 130pt;
     color: #2b2d42; }
.contact-bar { margin: 0 0 0 130pt; font-size: 9pt; color: #8d99ae;
               padding-bottom: 10pt; }
.contact-bar span { margin: 0 4pt; }
.contact-bar a { color: #ef476f; text-decoration: none; }
.section-title { font-size: 10.5pt; font-weight: 700; color: #ef476f;
                 text-transform: uppercase; letter-spacing: 2pt;
                 border-bottom: 1pt solid #ef476f;
                 margin: 12pt 40pt 6pt 130pt; padding-left: 0; }
.section-title, body > .item-desc, .experience-item, .education-item,
.skills-list, .cert-list { margin-left: 130pt; margin-right: 40pt; }
.item-header { font-weight: 700; font-size: 10.5pt; }
.item-subheader { font-style: italic; color: #8d99ae; font-size: 9pt; }
.item-desc { color: #495057; margin-top: 3pt; }
ul.logros { padding-left: 16pt; margin-top: 3pt; }
"""

ACADEMIC_CSS = """
@page { size: A4; margin: 2.5cm 2.5cm; }
body { font-family: 'Times New Roman', Georgia, serif; font-size: 11.5pt;
       line-height: 1.65; color: #000; }
h1 { font-size: 20pt; font-weight: 400; font-variant: small-caps;
     text-align: center; margin: 0 0 6pt 0; letter-spacing: 2pt; }
.contact-bar { text-align: center; font-size: 10pt; color: #222;
               margin-bottom: 16pt; }
.contact-bar span { margin: 0 8pt; }
.contact-bar a { color: #222; text-decoration: none; }
.section-title { font-size: 12pt; font-weight: 700; font-variant: small-caps;
                 text-align: center; letter-spacing: 1.5pt;
                 border-bottom: 0.75pt solid #000;
                 border-top: 0.75pt solid #000;
                 padding: 3pt 0; margin: 18pt 0 8pt 0; }
.item-header { font-weight: 700; font-size: 11pt; }
.item-subheader { font-style: italic; font-size: 10.5pt; color: #333; }
.item-desc { text-align: justify; margin: 4pt 0; }
ul.logros { padding-left: 18pt; margin: 4pt 0; }
ul.logros li { margin-bottom: 3pt; }
"""

TEMPLATES["modern"] = LAYOUT_CSS + MODERN_CSS
TEMPLATES["creative"] = LAYOUT_CSS + CREATIVE_CSS
TEMPLATES["academic"] = LAYOUT_CSS + ACADEMIC_CSS


def get_template_css(name: str) -> str | None:
    """CSS de la plantilla pedida; None si no existe."""
    return TEMPLATES.get((name or "").lower())


def list_templates() -> list[str]:
    return ["harvard"] + sorted(TEMPLATES)
