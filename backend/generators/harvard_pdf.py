"""
Generador de CV en formato Harvard (PDF)
Usa plantilla HTML + CSS → WeasyPrint
"""
import os
from html import escape
from pathlib import Path

# Intentar importar WeasyPrint; si no está, avisar
try:
    from weasyprint import HTML, CSS
    HAS_WEASYPRINT = True
except ImportError:
    HAS_WEASYPRINT = False

try:
    from .templates import get_template_css
except ImportError:
    from generators.templates import get_template_css


HARVARD_CSS = """
@page {
    size: A4;
    margin: 1.8cm 1.5cm;
}
body {
    font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
    font-size: 10.5pt;
    line-height: 1.55;
    color: #1a1a1a;
}
h1 {
    font-size: 22pt;
    font-weight: 700;
    text-align: center;
    margin: 0 0 4pt 0;
    letter-spacing: 0.5px;
    color: #111;
}
.contact-bar {
    text-align: center;
    font-size: 9.5pt;
    color: #444;
    margin-bottom: 14pt;
    border-bottom: 1.5pt solid #222;
    padding-bottom: 8pt;
}
.contact-bar span { margin: 0 6pt; }
.contact-bar a { color: #2563eb; text-decoration: none; }
.section-title {
    font-size: 11pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1.5pt;
    border-bottom: 1pt solid #222;
    margin: 16pt 0 8pt 0;
    padding-bottom: 2pt;
    color: #111;
}
.experience-item, .education-item {
    margin-bottom: 10pt;
}
.item-header {
    display: flex;
    justify-content: space-between;
    font-weight: 600;
    font-size: 10.5pt;
}
.item-subheader {
    display: flex;
    justify-content: space-between;
    font-style: italic;
    color: #555;
    font-size: 9.5pt;
    margin-bottom: 3pt;
}
.item-desc {
    font-size: 9.5pt;
    color: #333;
    margin-top: 2pt;
}
.logros { margin: 3pt 0 0 12pt; padding: 0; }
.logros li { font-size: 9.5pt; margin-bottom: 1pt; color: #444; }
.skills-list {
    display: flex;
    flex-wrap: wrap;
    gap: 4pt 12pt;
    font-size: 9.5pt;
}
.skills-list span { color: #333; }
.cert-list { font-size: 9.5pt; color: #444; margin: 2pt 0; }
"""


def generate_harvard_pdf(cv_data: dict, output_path: str,
                            template: str = "harvard") -> str:
    """
    Genera un PDF con formato Harvard a partir de datos estructurados.

    Args:
        cv_data: Datos del CV (de parse_cv_with_ai)
        output_path: Ruta donde guardar el PDF

    Returns:
        Ruta del archivo generado
    """
    if not HAS_WEASYPRINT:
        return _generate_placeholder_pdf(cv_data, output_path)

    html = _build_harvard_html(cv_data)
    try:
        HTML(string=html).write_pdf(
            output_path,
            stylesheets=[CSS(string=(get_template_css(template)
                                if template and template != "harvard"
                                else HARVARD_CSS))],
        )
        return output_path
    except Exception as e:
        print(f"WeasyPrint falló: {e}. Usando placeholder.")
        return _generate_placeholder_pdf(cv_data, output_path)


def _escape_data(value):
    """Escapa para HTML todos los textos del CV y conserva los saltos de línea."""
    if isinstance(value, dict):
        return {k: _escape_data(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_escape_data(v) for v in value]
    if isinstance(value, str):
        return escape(value).replace("\n", "<br>")
    return value


def _href(url: str) -> str:
    """«linkedin.com/in/x» sin esquema sería un enlace relativo roto."""
    return url if "://" in url else f"https://{url}"


def _build_harvard_html(cv_data: dict) -> str:
    """Construye el HTML de la plantilla Harvard"""
    # Los datos no son fiables (archivos subidos, IA): sin escapar, un
    # <img src="file://…"> haría que WeasyPrint leyera archivos del servidor
    cv_data = _escape_data(cv_data)
    p = cv_data.get("personal", {})

    # Contact bar
    contact_parts = []
    if p.get("email"):
        contact_parts.append(f'<a href="mailto:{p["email"]}">{p["email"]}</a>')
    if p.get("telefono"):
        contact_parts.append(f'<span>{p["telefono"]}</span>')
    if p.get("ubicacion"):
        contact_parts.append(f'<span>{p["ubicacion"]}</span>')
    if p.get("linkedin"):
        contact_parts.append(f'<a href="{_href(p["linkedin"])}">LinkedIn</a>')
    if p.get("github"):
        contact_parts.append(f'<a href="{_href(p["github"])}">GitHub</a>')
    if p.get("web"):
        contact_parts.append(f'<a href="{_href(p["web"])}">Web</a>')

    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>
<h1>{p.get('nombre', 'Nombre Completo')}</h1>
<div class="contact-bar">{' · '.join(contact_parts) if contact_parts else ''}</div>
"""

    # Resumen
    if cv_data.get("resumen"):
        html += f'<div class="section-title">Resumen Profesional</div>'
        html += f'<p class="item-desc">{cv_data["resumen"]}</p>'

    # Experiencia
    if cv_data.get("experiencia"):
        html += f'<div class="section-title">Experiencia Profesional</div>'
        for exp in cv_data["experiencia"]:
            html += f"""<div class="experience-item">
<div class="item-header"><span>{exp.get('empresa', '')}</span><span>{exp.get('fechas', '')}</span></div>
<div class="item-subheader"><span>{exp.get('cargo', '')}</span><span>{exp.get('ubicacion', '')}</span></div>
"""
            if exp.get("descripcion"):
                html += f'<div class="item-desc">{exp["descripcion"]}</div>'
            if exp.get("logros"):
                html += '<ul class="logros">'
                for logro in exp["logros"]:
                    html += f'<li>{logro}</li>'
                html += '</ul>'
            html += '</div>'

    # Educación
    if cv_data.get("educacion"):
        html += f'<div class="section-title">Formación Académica</div>'
        for edu in cv_data["educacion"]:
            html += f"""<div class="education-item">
<div class="item-header"><span>{edu.get('institucion', '')}</span><span>{edu.get('fechas', '')}</span></div>
<div class="item-subheader"><span>{edu.get('titulo', '')} {edu.get('campo', '')}</span></div>
"""
            if edu.get("notas"):
                html += f'<div class="item-desc">{edu["notas"]}</div>'
            html += '</div>'

    # Habilidades
    if cv_data.get("habilidades"):
        html += f'<div class="section-title">Habilidades</div>'
        html += '<div class="skills-list">'
        for skill in cv_data["habilidades"]:
            html += f'<span>• {skill}</span>'
        html += '</div>'

    # Certificaciones
    if cv_data.get("certificaciones"):
        html += f'<div class="section-title">Certificaciones</div>'
        html += '<div class="cert-list">'
        for cert in cv_data["certificaciones"]:
            html += f'<div>{cert}</div>'
        html += '</div>'

    # Idiomas
    if cv_data.get("idiomas"):
        html += f'<div class="section-title">Idiomas</div>'
        html += '<div class="skills-list">'
        for lang in cv_data["idiomas"]:
            html += f'<span>• {lang}</span>'
        html += '</div>'

    # Proyectos
    if cv_data.get("proyectos"):
        html += '<div class="section-title">Proyectos</div>'
        for proj in cv_data["proyectos"]:
            if not isinstance(proj, dict):
                proj = {"nombre": proj}
            html += f'''<div class="experience-item">
<div class="item-header"><span>{proj.get("nombre", "")}</span></div>
'''
            if proj.get("descripcion"):
                html += f'<div class="item-desc">{proj["descripcion"]}</div>'
            html += '</div>'

    html += '</body></html>'
    return html


def _generate_placeholder_pdf(cv_data: dict, output_path: str) -> str:
    """
    Fallback: generar un PDF básico sin WeasyPrint (usa fpdf2 o txt).
    """
    txt_path = output_path.replace(".pdf", ".txt")
    p = cv_data.get("personal", {})

    lines = [
        f"CV HARVARD — {p.get('nombre', 'Nombre')}",
        "=" * 50,
        f"Email: {p.get('email', '')}",
        f"Teléfono: {p.get('telefono', '')}",
        f"Ubicación: {p.get('ubicacion', '')}",
        f"LinkedIn: {p.get('linkedin', '')}",
        "",
        f"RESUMEN: {cv_data.get('resumen', '')}",
        "",
        "EXPERIENCIA:",
    ]

    for exp in cv_data.get("experiencia", []):
        lines.append(f"  {exp.get('empresa', '')} — {exp.get('cargo', '')} ({exp.get('fechas', '')})")
        lines.append(f"  {exp.get('descripcion', '')}")

    lines.append("")
    lines.append("EDUCACIÓN:")
    for edu in cv_data.get("educacion", []):
        lines.append(f"  {edu.get('institucion', '')} — {edu.get('titulo', '')} ({edu.get('fechas', '')})")

    lines.append("")
    lines.append(f"HABILIDADES: {', '.join(cv_data.get('habilidades', []))}")

    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"⚠️  WeasyPrint no instalado. Se generó {txt_path} como alternativa.")
    print("   Instala con: pip install weasyprint")
    return txt_path
