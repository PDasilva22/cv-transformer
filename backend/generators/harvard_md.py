"""
Generador de CV en formato Markdown
Formato estructurado y limpio, ideal para agentes de IA y sistemas ATS
"""
import os
from pathlib import Path


def generate_harvard_md(cv_data: dict, output_path: str) -> str:
    """
    Genera un archivo Markdown con formato Harvard a partir de datos estructurados.

    Args:
        cv_data: Datos del CV (de parse_cv_with_ai)
        output_path: Ruta donde guardar el MD

    Returns:
        Ruta del archivo generado
    """
    p = cv_data.get("personal", {})
    lines = []

    # ── Cabecera ──
    name = p.get("nombre", "Nombre Completo")
    lines.append(f"# {name}")
    lines.append("")

    # ── Contacto ──
    contact = []
    if p.get("email"):
        contact.append(f"[{p['email']}](mailto:{p['email']})")
    if p.get("telefono"):
        contact.append(p["telefono"])
    if p.get("ubicacion"):
        contact.append(p["ubicacion"])
    if p.get("linkedin"):
        contact.append(f"[LinkedIn]({p['linkedin']})")
    if p.get("github"):
        contact.append(f"[GitHub]({p['github']})")
    if p.get("web"):
        contact.append(f"[Web]({p['web']})")

    if contact:
        lines.append(f"**Contacto:** {' · '.join(contact)}")
        lines.append("")

    # ── Resumen ──
    if cv_data.get("resumen"):
        lines.append("## Resumen Profesional")
        lines.append("")
        lines.append(cv_data["resumen"])
        lines.append("")

    # ── Experiencia ──
    if cv_data.get("experiencia"):
        lines.append("## Experiencia Profesional")
        lines.append("")
        for exp in cv_data["experiencia"]:
            empresa = exp.get("empresa", "Empresa")
            cargo = exp.get("cargo", "")
            fechas = exp.get("fechas", "")
            ubicacion = exp.get("ubicacion", "")

            header = f"**{empresa}**"
            if cargo:
                header += f" — *{cargo}*"
            if fechas:
                header += f" `{fechas}`"
            lines.append(f"- {header}")

            if ubicacion:
                lines.append(f"  📍 {ubicacion}")
            if exp.get("descripcion"):
                lines.append(f"  {exp['descripcion']}")
            for logro in exp.get("logros", []):
                lines.append(f"  - ✅ {logro}")
            lines.append("")

    # ── Educación ──
    if cv_data.get("educacion"):
        lines.append("## Formación Académica")
        lines.append("")
        for edu in cv_data["educacion"]:
            institucion = edu.get("institucion", "")
            titulo = edu.get("titulo", "")
            campo = edu.get("campo", "")
            fechas = edu.get("fechas", "")

            header = f"**{institucion}**"
            if titulo:
                header += f" — {titulo}"
                if campo:
                    header += f" en {campo}"
            if fechas:
                header += f" `{fechas}`"
            lines.append(f"- {header}")

            if edu.get("notas"):
                lines.append(f"  📝 {edu['notas']}")
            lines.append("")

    # ── Habilidades ──
    if cv_data.get("habilidades"):
        lines.append("## Habilidades")
        lines.append("")
        lines.append(" · ".join([f"`{skill}`" for skill in cv_data["habilidades"]]))
        lines.append("")

    # ── Idiomas ──
    if cv_data.get("idiomas"):
        lines.append("## Idiomas")
        lines.append("")
        for lang in cv_data["idiomas"]:
            if isinstance(lang, dict):
                nombre = lang.get("idioma", lang.get("nombre", lang.get("language", "?")))
                nivel = lang.get("nivel", lang.get("level", ""))
                lines.append(f"- {nombre}" + (f" ({nivel})" if nivel else ""))
            else:
                lines.append(f"- {lang}")
        lines.append("")

    # ── Certificaciones ──
    if cv_data.get("certificaciones"):
        lines.append("## Certificaciones")
        lines.append("")
        for cert in cv_data["certificaciones"]:
            if isinstance(cert, dict):
                nombre = cert.get("nombre", cert.get("name", cert.get("certificación", "?")))
                fecha = cert.get("fecha", cert.get("date", cert.get("año", "")))
                lines.append(f"- 🏅 {nombre}" + (f" ({fecha})" if fecha else ""))
            else:
                lines.append(f"- 🏅 {cert}")
        lines.append("")

    # ── Proyectos ──
    if cv_data.get("proyectos"):
        lines.append("## Proyectos")
        lines.append("")
        for proj in cv_data["proyectos"]:
            if isinstance(proj, str):
                lines.append(f"- {proj}")
            elif isinstance(proj, dict):
                lines.append(f"- **{proj.get('nombre', 'Proyecto')}**: {proj.get('descripcion', '')}")

    # ── Footer ──
    lines.append("---")
    lines.append(f"*CV generado con [CV Transformer Pro](http://localhost:8009) — Formato Harvard*")

    md_content = "\n".join(lines)

    # Asegurar extensión .md
    if not output_path.endswith(".md"):
        output_path = output_path.rsplit(".", 1)[0] + ".md"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    return output_path


def extract_text_from_markdown(filepath: str) -> str:
    """
    Extrae texto de un archivo Markdown, eliminando formatting para el parser IA.

    Args:
        filepath: Ruta al archivo .md

    Returns:
        Texto plano extraído
    """
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Eliminar headers markdown (los convertimos a texto plano)
    lines = content.split("\n")
    clean_lines = []
    for line in lines:
        # Quitar # de headers
        if line.startswith("#"):
            line = line.lstrip("#").strip()
        # Quitar **bold** y *italic*
        line = line.replace("**", "").replace("*", "")
        # Quitar `code`
        line = line.replace("`", "")
        clean_lines.append(line)

    return "\n".join(clean_lines)
