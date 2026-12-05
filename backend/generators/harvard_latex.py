"""Generador de CVs en formato Harvard exportable a LaTeX.

Produce un .tex compilable (pdflatex) con la misma estructura que
los generadores PDF/DOCX/MD.
"""
from __future__ import annotations

import re
from typing import Any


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


def _fmt_date(date: Any) -> str:
    return _tex_escape(str(date or ""))


def _experience_block(exp: dict) -> str:
    lines = [
        r"\cvevent{%s}{%s}{%s}{%s}" % (
            _tex_escape(exp.get("empresa", "")),
            _tex_escape(exp.get("rol", "")),
            _fmt_date(exp.get("periodo", "")),
            _tex_escape(exp.get("ubicacion", "")),
        )
    ]
    for logro in exp.get("logros", []):
        lines.append(r"\cvitem{%s}" % _tex_escape(logro))
    return "\n".join(lines)


def _section(title: str, body: str) -> str:
    if not body:
        return ""
    return "\\cvsection{%s}\n%s\n" % (_tex_escape(title), body)


def generate_harvard_latex(data: dict) -> str:
    """Genera el documento LaTeX completo desde los datos del CV."""
    personal = data.get("personal", {})
    edu = data.get("educacion", [])
    skills = data.get("habilidades", {})

    edu_body = "\n".join(
        r"\cvevent{%s}{%s}{}{%s}" % (
            _tex_escape(e.get("titulo", "")),
            _tex_escape(e.get("centro", "")),
            _tex_escape(str(e.get("anio", ""))))
        for e in edu)

    skills_body = " ".join(
        r"\cvtag{%s}" % _tex_escape(s)
        for grupo in skills.values()
        for s in (grupo if isinstance(grupo, list) else [grupo]))

    exp_body = "\n".join(_experience_block(e) for e in data.get("experiencia", []))

    resume = data.get("resumenes", {})
    summary = _tex_escape(next(iter(resume.values()), ""))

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
        "\\newcommand{\\cvsection}[1]{\\bigskip\\textbf{\\uppercase{#1}}\\\\[2pt]"
        "\\hrule height 0.4pt \\\\[6pt]}\n"
        "\\newcommand{\\cvevent}[4]{\\textbf{#1} --- #2 \\hfill #3 \\\\ "
        "{\\small\\itshape #4}\\\\[3pt]}\n"
        "\\newcommand{\\cvitem}[1]{\\begin{itemize}[leftmargin=1.5em,"
        "itemsep=1pt,topsep=1pt]\\item #1\\end{itemize}}\n"
        "\\newcommand{\\cvtag}[1]{\\textbullet{}~#1~ }\n"
        "\n"
        "\\begin{document}\n"
        "\n"
        "\\cvname{" + _tex_escape(personal.get("nombre", "")) + "}\n"
        "\\cvcontact{" + _tex_escape(personal.get("email", "")) + " \\\\ "
        + _tex_escape(personal.get("ubicacion", "")) + "}\n"
        "\n"
        "\\cvsection{Resumen}\n"
        + summary + "\n"
        "\n"
    )

    body = ""
    body += _section("Experiencia", exp_body)
    body += _section("Educación", edu_body)
    body += _section("Habilidades", skills_body)

    return preamble + body + "\n\\end{document}\n"
