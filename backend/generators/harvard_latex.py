"""Generador de CVs en formato Harvard exportable a LaTeX.

Produce un .tex compilable (pdflatex) con la misma estructura que
los generadores PDF/DOCX/MD.
"""
from __future__ import annotations

import re


def _tex_escape(text: str) -> str:
    """Escapa los caracteres especiales de LaTeX."""
    if not text:
        return ""
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
        "_": r"\_", "{": r"\{", "}": r"\}",
        "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
    }
    return re.sub(r"[\\&%$#_{}~^]", lambda m: replacements[m.group(0)], text)


def _first(entry: dict, *keys: str) -> str:
    """Primer valor no vacío: estructura común primero, claves antiguas después."""
    return next((str(entry[k]) for k in keys if entry.get(k)), "")


def _paragraph(text: str) -> str:
    """Texto escapado en una sola línea: una línea vacía rompería el párrafo."""
    return _tex_escape(" ".join(str(text or "").split()))


def _experience_block(exp: dict) -> str:
    lines = [
        r"\cvevent{%s}{%s}{%s}{%s}" % (
            _paragraph(exp.get("empresa", "")),
            _paragraph(_first(exp, "cargo", "rol")),
            _paragraph(_first(exp, "fechas", "periodo")),
            _paragraph(exp.get("ubicacion", "")),
        )
    ]
    if exp.get("descripcion"):
        lines.append(_paragraph(exp["descripcion"]) + r"\par")
    for logro in exp.get("logros", []):
        lines.append(r"\cvitem{%s}" % _paragraph(logro))
    return "\n".join(lines)


def _education_block(edu: dict) -> str:
    titulo = ", ".join(x for x in (edu.get("titulo", ""), edu.get("campo", "")) if x)
    block = r"\cvevent{%s}{%s}{%s}{}" % (
        _paragraph(titulo),
        _paragraph(_first(edu, "institucion", "centro")),
        _paragraph(_first(edu, "fechas", "anio")),
    )
    if edu.get("notas"):
        block += "\n" + _paragraph(edu["notas"]) + r"\par"
    return block


def _items(values: list) -> str:
    lines = []
    for value in values or []:
        if isinstance(value, dict):
            value = ": ".join(x for x in (value.get("nombre", ""), value.get("descripcion", "")) if x)
        lines.append(r"\cvitem{%s}" % _paragraph(value))
    return "\n".join(lines)


def _section(title: str, body: str) -> str:
    if not body:
        return ""
    return "\\cvsection{%s}\n%s\n" % (_tex_escape(title), body)


def generate_harvard_latex(data: dict) -> str:
    """Genera el documento LaTeX completo desde los datos del CV."""
    personal = data.get("personal", {})
    skills = data.get("habilidades") or []
    if isinstance(skills, dict):  # formato antiguo: {grupo: [habilidades]}
        skills = [s for grupo in skills.values()
                  for s in (grupo if isinstance(grupo, list) else [grupo])]

    skills_body = " ".join(r"\cvtag{%s}" % _paragraph(s) for s in skills)
    edu_body = "\n".join(_education_block(e) for e in data.get("educacion", []))
    exp_body = "\n".join(_experience_block(e) for e in data.get("experiencia", []))

    summary = _paragraph(data.get("resumen")
                         or next(iter(data.get("resumenes", {}).values()), ""))
    contact = r" \textbullet{} ".join(
        _paragraph(personal[k])
        for k in ("email", "telefono", "ubicacion", "linkedin", "github", "web")
        if personal.get(k))

    preamble = (
        "% CV Transformer — Harvard LaTeX export\n"
        "% Compile: pdflatex cv.tex\n"
        "\\documentclass[10pt]{article}\n"
        "\\usepackage[utf8]{inputenc}\n"
        "\\usepackage[T1]{fontenc}\n"
        "\\usepackage{geometry}\n"
        "\\geometry{margin=1in}\n"
        "\\usepackage{enumitem}\n"
        "\n"
        "% Minimal Harvard-style macros (self-contained: no external class needed)\n"
        "\\newcommand{\\cvname}[1]{\\LARGE\\textbf{#1}\\\\[4pt]}\n"
        "\\newcommand{\\cvcontact}[1]{\\small #1\\\\[8pt]}\n"
        "\\newcommand{\\cvsection}[1]{\\par\\bigskip\\textbf{\\uppercase{#1}}\\par"
        "\\vspace{2pt}\\hrule height 0.4pt\\vspace{6pt}}\n"
        "\\newcommand{\\cvevent}[4]{\\textbf{#1} --- #2 \\hfill #3 \\\\ "
        "{\\small\\itshape #4}\\\\[3pt]}\n"
        "\\newcommand{\\cvitem}[1]{\\begin{itemize}[leftmargin=1.5em,"
        "itemsep=1pt,topsep=1pt]\\item #1\\end{itemize}}\n"
        "\\newcommand{\\cvtag}[1]{\\textbullet{}~#1~ }\n"
        "\n"
        "\\begin{document}\n"
        "\n"
        "\\cvname{" + _tex_escape(personal.get("nombre", "")) + "}\n"
        "\\cvcontact{" + contact + "}\n"
        "\n"
    )

    body = _section("Resumen", summary)
    body += _section("Experiencia", exp_body)
    body += _section("Educación", edu_body)
    body += _section("Habilidades", skills_body)
    body += _section("Certificaciones", _items(data.get("certificaciones")))
    body += _section("Idiomas", _items(data.get("idiomas")))
    body += _section("Proyectos", _items(data.get("proyectos")))

    return preamble + body + "\n\\end{document}\n"
