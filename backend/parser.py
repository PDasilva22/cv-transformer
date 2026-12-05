"""
Parser de CV con Inteligencia Artificial v2.1
Soporta múltiples providers con prompts optimizados + post-procesador
"""
import json
import re
from providers.ollama import call_ollama
from providers.deepseek import call_deepseek
from providers.openrouter import call_openrouter
from providers.nvidia import call_nvidia

# ── Prompts específicos por provider ──

BASE_RULES = """Eres un experto en análisis de currículums (CVs). Extrae TODA la información en JSON.

REGLAS UNIVERSALES:
1. Campos vacíos: usa "" para strings, [] para arrays. NO omitas campos.
2. Fechas: formato original del CV ("2020-2023", "Enero 2020").
3. Experiencia/Educación: TODAS las entradas, por orden cronológico inverso.
4. Habilidades: lista de strings individuales. Si el CV dice "AWS (EKS, Lambda)" → ["AWS", "EKS", "Lambda"].
5. NO inventes nada. Si no aparece, déjalo vacío.
6. Devuelve SOLO el JSON, sin markdown, sin explicaciones, sin texto antes ni después.
7. Infiere el idioma del CV (es, en, fr...)."""

OLLAMA_RULES = BASE_RULES + """

¡ATENCIÓN - REGLAS PARA MODELOS LOCALES:
- NO dupliques palabras. Si el CV dice "Máster en Data Science" → titulo: "Máster en Data Science", NO "Máster en Data Science en Data Science".
- NO uses objetos para campos simples. Los idiomas son ["Español (nativo)", "Inglés (C1)"], NO [{"idioma": "Español", "nivel": "nativo"}].
- Las certificaciones son ["AWS Architect (2023)"], NO [{"nombre": "AWS", "fecha": "2023"}].
- Sé CONCISO. No añadas descripciones inventadas."""

CLOUD_RULES = BASE_RULES

# ── Formato JSON esperado ──

JSON_TEMPLATE = """{
  "personal": {
    "nombre": "",
    "email": "",
    "telefono": "",
    "ubicacion": "",
    "linkedin": "",
    "github": "",
    "web": "",
    "idioma_cv": ""
  },
  "resumen": "",
  "experiencia": [{
    "empresa": "",
    "cargo": "",
    "fechas": "",
    "ubicacion": "",
    "descripcion": "",
    "logros": []
  }],
  "educacion": [{
    "institucion": "",
    "titulo": "",
    "campo": "",
    "fechas": "",
    "notas": ""
  }],
  "habilidades": [],
  "idiomas": [],
  "certificaciones": [],
  "proyectos": []
}"""


def _get_system_prompt(provider: str) -> str:
    """Devuelve el prompt optimizado para cada provider"""
    if provider == "ollama":
        return OLLAMA_RULES + "\n\n" + JSON_TEMPLATE
    return CLOUD_RULES + "\n\n" + JSON_TEMPLATE


def _get_user_prompt(text: str) -> str:
    return f"""Analiza este currículum y devuelve SOLO el JSON:

--- CV ---
{text[:8000]}
--- FIN ---"""


def parse_cv_with_ai(text: str, provider: str = "openrouter", model: str | None = None) -> dict:
    """
    Analiza un texto de CV usando IA y devuelve datos estructurados.
    """
    system_prompt = _get_system_prompt(provider)
    user_prompt = _get_user_prompt(text)

    # Llamar al provider
    if provider == "ollama":
        raw_response = call_ollama(system_prompt, user_prompt, model)
    elif provider == "deepseek":
        raw_response = call_deepseek(system_prompt, user_prompt, model)
    elif provider == "nvidia":
        raw_response = call_nvidia(system_prompt, user_prompt, model)
    else:
        raw_response = call_openrouter(system_prompt, user_prompt, model)

    # Parsear y normalizar
    cv_data = _clean_json_response(raw_response)
    cv_data = _validate_structure(cv_data)
    cv_data = _normalize_cv_data(cv_data)

    return cv_data


def _clean_json_response(raw: str) -> dict:
    """Limpia la respuesta del LLM para extraer solo el JSON"""
    text = raw.strip()

    # Remover bloques de markdown ```json ... ```
    if text.startswith("```"):
        lines = text.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines)

    # Encontrar el primer { y último }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start:end + 1]

    # Intentar parsear
    for attempt in range(3):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            if attempt == 0:
                # Arreglar comillas escapadas
                text = text.replace("\\'", "'").replace('\\"', '"')
            elif attempt == 1:
                # Eliminar caracteres de control
                text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
            else:
                break

    # Fallback
    return {
        "personal": {"nombre": "", "email": ""},
        "resumen": text[:500] if text else "",
        "experiencia": [],
        "educacion": [],
        "habilidades": [],
        "_error": "No se pudo parsear el JSON de la IA",
        "_raw": raw[:1000],
    }


def _validate_structure(cv_data: dict) -> dict:
    """Asegura que todos los campos requeridos existen"""
    defaults = {
        "personal": {},
        "resumen": "",
        "experiencia": [],
        "educacion": [],
        "habilidades": [],
        "idiomas": [],
        "certificaciones": [],
        "proyectos": [],
    }
    for key, default in defaults.items():
        if key not in cv_data:
            cv_data[key] = default

    # Personal defaults
    personal_fields = ["nombre", "email", "telefono", "ubicacion", "linkedin", "github", "web", "idioma_cv"]
    for field in personal_fields:
        if field not in cv_data["personal"]:
            cv_data["personal"][field] = ""

    return cv_data


def _normalize_cv_data(cv_data: dict) -> dict:
    """
    Post-procesador: normaliza formatos inconsistentes del LLM.
    - Convierte objetos de idiomas/certificaciones a strings
    - Limpia duplicados en campos de educación
    - Normaliza habilidades
    """
    # ── Normalizar idiomas ──
    cv_data["idiomas"] = _normalize_list_field(cv_data.get("idiomas", []), "idioma")

    # ── Normalizar certificaciones ──
    cv_data["certificaciones"] = _normalize_list_field(cv_data.get("certificaciones", []), "certificación")

    # ── Limpiar duplicados en educación (ej: "Máster en Data Science en Data Science") ──
    for edu in cv_data.get("educacion", []):
        if isinstance(edu, dict):
            # Detectar "X en X" duplicado en título
            titulo = edu.get("titulo", "")
            campo = edu.get("campo", "")
            if campo and titulo.endswith(f" en {campo}"):
                edu["titulo"] = titulo[: -len(f" en {campo}")].strip()
                # Si ya es igual, eliminar campo duplicado
                if edu["titulo"] == campo:
                    edu["campo"] = ""

            # Detectar "X en X" en campo también
            if campo and campo in titulo and titulo != campo:
                # Ej: titulo="Máster en Data Science", campo="Data Science" → ok, no tocar
                pass

    # ── Normalizar habilidades: split compound skills ──
    habilidades = []
    for skill in cv_data.get("habilidades", []):
        if isinstance(skill, str):
            # "AWS (EKS, Lambda)" → ["AWS", "EKS", "Lambda"]
            if "(" in skill and ")" in skill:
                base = skill.split("(")[0].strip()
                habilidades.append(base)
                inner = skill.split("(")[1].split(")")[0]
                for sub in inner.split(","):
                    sub = sub.strip().strip("'\"")
                    if sub and sub != base:
                        habilidades.append(sub)
            elif "," in skill and len(skill) < 50:
                # "Python, JavaScript" → ["Python", "JavaScript"]
                for sub in skill.split(","):
                    sub = sub.strip()
                    if sub:
                        habilidades.append(sub)
            else:
                habilidades.append(skill)
    cv_data["habilidades"] = list(dict.fromkeys(habilidades))  # dedup

    return cv_data


def _normalize_list_field(items: list, singular_name: str) -> list:
    """
    Convierte [{"idioma":"Español","nivel":"nativo"}] → ["Español (nativo)"]
    o deja pasar strings directamente.
    """
    result = []
    for item in items:
        if isinstance(item, str):
            result.append(item)
        elif isinstance(item, dict):
            # Intentar varias claves comunes
            name = (
                item.get("idioma")
                or item.get("nombre")
                or item.get("name")
                or item.get("language")
                or item.get(singular_name)
                or str(item)
            )
            level = (
                item.get("nivel")
                or item.get("level")
                or item.get("grado")
                or ""
            )
            year = item.get("fecha") or item.get("date") or item.get("año") or ""
            if year:
                result.append(f"{name} ({year})")
            elif level:
                result.append(f"{name} ({level})")
            else:
                result.append(name)
        else:
            result.append(str(item))
    return result
