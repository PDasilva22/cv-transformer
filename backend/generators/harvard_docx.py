"""
Generador de CV en formato Harvard (DOCX)
Usa python-docx con estilos profesionales
"""
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE


def generate_harvard_docx(cv_data: dict, output_path: str) -> str:
    """
    Genera un archivo DOCX con formato Harvard a partir de datos estructurados.

    Args:
        cv_data: Datos del CV
        output_path: Ruta donde guardar el DOCX

    Returns:
        Ruta del archivo generado
    """
    doc = Document()
    p = cv_data.get("personal", {})

    # ── Estilos ──
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    style.paragraph_format.space_after = Pt(4)
    style.paragraph_format.space_before = Pt(0)

    # Color de acento Harvard (rojo carmesí)
    HARVARD_CRIMSON = RGBColor(0xA4, 0x1E, 0x2B)
    DARK_GRAY = RGBColor(0x33, 0x33, 0x33)

    # ── Nombre ──
    name_para = doc.add_paragraph()
    name_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name_run = name_para.add_run(p.get("nombre", "Nombre Completo"))
    name_run.bold = True
    name_run.font.size = Pt(22)
    name_run.font.color.rgb = HARVARD_CRIMSON

    # ── Contacto ──
    contact_items = []
    if p.get("email"):
        contact_items.append(p["email"])
    if p.get("telefono"):
        contact_items.append(p["telefono"])
    if p.get("ubicacion"):
        contact_items.append(p["ubicacion"])
    if p.get("linkedin"):
        contact_items.append(p["linkedin"])
    if p.get("github"):
        contact_items.append(p["github"])

    contact_para = doc.add_paragraph()
    contact_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact_run = contact_para.add_run(" · ".join(contact_items))
    contact_run.font.size = Pt(9.5)
    contact_run.font.color.rgb = DARK_GRAY

    # Línea separadora
    border_para = doc.add_paragraph()
    border_para.paragraph_format.space_after = Pt(8)
    border_run = border_para.add_run("_" * 70)
    border_run.font.size = Pt(6)
    border_run.font.color.rgb = HARVARD_CRIMSON

    # ── Helper para secciones ──
    def add_section(title: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(title.upper())
        run.bold = True
        run.font.size = Pt(11)
        run.font.color.rgb = HARVARD_CRIMSON
        # Subrayado sutil
        p_border = doc.add_paragraph()
        p_border.paragraph_format.space_after = Pt(6)
        border_run = p_border.add_run("─" * 70)
        border_run.font.size = Pt(5)
        border_run.font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)

    # ── Resumen ──
    if cv_data.get("resumen"):
        add_section("Resumen Profesional")
        p = doc.add_paragraph(cv_data["resumen"])
        p.style.font.size = Pt(10)

    # ── Experiencia ──
    if cv_data.get("experiencia"):
        add_section("Experiencia Profesional")
        for exp in cv_data["experiencia"]:
            # Header: Empresa — Fechas (bold)
            p = doc.add_paragraph()
            run_empresa = p.add_run(exp.get("empresa", ""))
            run_empresa.bold = True
            run_empresa.font.size = Pt(10.5)
            if exp.get("fechas"):
                run_fechas = p.add_run(f"  —  {exp['fechas']}")
                run_fechas.font.size = Pt(10)
                run_fechas.font.color.rgb = DARK_GRAY
            p.paragraph_format.space_after = Pt(1)

            # Cargo — Ubicación (itálica)
            cargo_items = [exp.get("cargo", "")]
            if exp.get("ubicacion"):
                cargo_items.append(exp["ubicacion"])
            p2 = doc.add_paragraph()
            run_cargo = p2.add_run(" · ".join(cargo_items))
            run_cargo.italic = True
            run_cargo.font.size = Pt(9.5)
            p2.paragraph_format.space_after = Pt(2)

            # Descripción
            if exp.get("descripcion"):
                p3 = doc.add_paragraph(exp["descripcion"])
                p3.style.font.size = Pt(9.5)
                p3.paragraph_format.space_after = Pt(2)

            # Logros (bullet points)
            for logro in exp.get("logros", []):
                bp = doc.add_paragraph(style="List Bullet")
                bp.clear()
                bp.add_run(logro).font.size = Pt(9.5)
                bp.paragraph_format.space_after = Pt(1)

    # ── Educación ──
    if cv_data.get("educacion"):
        add_section("Formación Académica")
        for edu in cv_data["educacion"]:
            p = doc.add_paragraph()
            run_inst = p.add_run(edu.get("institucion", ""))
            run_inst.bold = True
            run_inst.font.size = Pt(10.5)
            if edu.get("fechas"):
                run_f = p.add_run(f"  —  {edu['fechas']}")
                run_f.font.size = Pt(10)
            p.paragraph_format.space_after = Pt(1)

            titulo = edu.get("titulo", "")
            if edu.get("campo"):
                titulo += f", {edu['campo']}"
            if titulo:
                p2 = doc.add_paragraph()
                run_t = p2.add_run(titulo)
                run_t.italic = True
                run_t.font.size = Pt(9.5)
                p2.paragraph_format.space_after = Pt(2)

            if edu.get("notas"):
                p3 = doc.add_paragraph(edu["notas"])
                p3.style.font.size = Pt(9.5)
                p3.paragraph_format.space_after = Pt(2)

    # ── Habilidades ──
    if cv_data.get("habilidades"):
        add_section("Habilidades")
        skills_text = " · ".join(cv_data["habilidades"])
        p = doc.add_paragraph(skills_text)
        p.style.font.size = Pt(10)

    # ── Certificaciones ──
    if cv_data.get("certificaciones"):
        add_section("Certificaciones")
        for cert in cv_data["certificaciones"]:
            bp = doc.add_paragraph(style="List Bullet")
            bp.clear()
            bp.add_run(cert).font.size = Pt(9.5)

    # ── Idiomas ──
    if cv_data.get("idiomas"):
        add_section("Idiomas")
        p = doc.add_paragraph(" · ".join(cv_data["idiomas"]))
        p.style.font.size = Pt(10)

    # ── Proyectos ──
    if cv_data.get("proyectos"):
        add_section("Proyectos")
        for proj in cv_data["proyectos"]:
            if not isinstance(proj, dict):
                proj = {"nombre": str(proj)}
            p = doc.add_paragraph()
            run_proj = p.add_run(proj.get("nombre", ""))
            run_proj.bold = True
            run_proj.font.size = Pt(10.5)
            p.paragraph_format.space_after = Pt(1)
            if proj.get("descripcion"):
                doc.add_paragraph(proj["descripcion"])

    # Guardar
    doc.save(output_path)
    return output_path
