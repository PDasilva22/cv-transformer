"""
Importador de perfiles de LinkedIn.

Convierte los archivos que el propio usuario descarga de LinkedIn a la
estructura de CV del proyecto (la de parser.JSON_TEMPLATE):

- ZIP de «Descargar tus datos»: parser determinista de los CSV, sin IA.
- PDF de «Guardar como PDF»: extractor.py + parser.py (requiere un provider).

No accede a LinkedIn ni usa credenciales. El ZIP se trata como no fiable:
nunca se escribe en disco y solo se leen, con límites, los CSV conocidos.
"""
from __future__ import annotations

import csv
import io
import os
import re
import tempfile
import unicodedata
import zipfile
import zlib
from pathlib import PurePosixPath

# ── Límites ──
MAX_ZIP_BYTES = 50 * 1024 * 1024        # la exportación completa incluye mensajes, contactos…
MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_ENTRADAS = 5000
MAX_DIRECTORIO_BYTES = 2 * 1024 * 1024  # directorio central del ZIP
MAX_CSV_BYTES = 5 * 1024 * 1024         # por CSV, ya descomprimido
MAX_FILAS = 1000                        # por CSV

ACTUALIDAD = "Presente"


class LinkedInImportError(ValueError):
    """El archivo no se puede importar. El mensaje es apto para el usuario."""


# ── CSV conocidos: campo interno → cabeceras aceptadas ──
# LinkedIn solo documenta las columnas de Profile, así que se buscan por
# nombre (nunca por posición) y se aceptan variantes en inglés y español.
ARCHIVOS = {
    "profile": {
        "nombre": ("first name", "nombre"),
        "apellidos": ("last name", "apellidos", "apellido"),
        "titular": ("headline", "titular"),
        "resumen": ("summary", "extracto", "resumen", "acerca de"),
        "ubicacion": ("geo location", "location", "ubicacion geografica", "ubicacion"),
        "webs": ("websites", "sitios web"),
    },
    "positions": {
        "empresa": ("company name", "company", "nombre de la empresa", "empresa"),
        "cargo": ("title", "position", "cargo", "puesto"),
        "descripcion": ("description", "descripcion"),
        "ubicacion": ("location", "ubicacion"),
        "inicio": ("started on", "start date", "fecha de inicio", "inicio"),
        "fin": ("finished on", "end date", "fecha de finalizacion", "fecha de fin", "fin"),
    },
    "education": {
        "institucion": ("school name", "school", "nombre de la institucion", "institucion", "centro educativo"),
        "titulo": ("degree name", "degree", "titulacion", "titulo"),
        "campo": ("field of study", "disciplina academica", "campo de estudio"),
        "inicio": ("start date", "started on", "fecha de inicio", "inicio"),
        "fin": ("end date", "finished on", "fecha de finalizacion", "fecha de fin", "fin"),
        "notas": ("notes", "description", "notas", "descripcion"),
        "actividades": ("activities", "activities and societies", "actividades"),
    },
    "skills": {"nombre": ("name", "skill", "nombre", "aptitud")},
    "languages": {
        "nombre": ("name", "language", "nombre", "idioma"),
        "nivel": ("proficiency", "competencia", "nivel"),
    },
    "certifications": {
        "nombre": ("name", "nombre"),
        "entidad": ("authority", "issuing organization", "entidad", "empresa emisora"),
        "inicio": ("started on", "start date", "fecha de inicio", "fecha de expedicion"),
    },
    "projects": {
        "nombre": ("title", "name", "titulo", "nombre"),
        "descripcion": ("description", "descripcion"),
        "url": ("url",),
        "inicio": ("started on", "start date", "fecha de inicio", "inicio"),
        "fin": ("finished on", "end date", "fecha de finalizacion", "fecha de fin", "fin"),
    },
    "email addresses": {
        "email": ("email address", "email", "direccion de correo electronico", "correo electronico"),
        "confirmado": ("confirmed", "confirmado", "confirmada"),
        "principal": ("primary", "principal"),
    },
    "phonenumbers": {
        "prefijo": ("extension",),
        "numero": ("number", "phone number", "numero", "numero de telefono"),
    },
}

# Columna sin la cual una fila no aporta nada (sirve para reconocer la cabecera)
CLAVES = {
    "profile": ("nombre", "apellidos"),
    "positions": ("empresa", "cargo"),
    "education": ("institucion", "titulo"),
    "skills": ("nombre",),
    "languages": ("nombre",),
    "certifications": ("nombre",),
    "projects": ("nombre",),
    "email addresses": ("email",),
    "phonenumbers": ("numero",),
}

NOMBRES_ALTERNATIVOS = {
    "phone numbers": "phonenumbers",
    "perfil": "profile",
    "puestos": "positions",
    "educacion": "education",
    "formacion": "education",
    "aptitudes": "skills",
    "idiomas": "languages",
    "certificaciones": "certifications",
    "proyectos": "projects",
}

# Están en la exportación, pero la estructura de CV no tiene sección para ellos
SIN_SECCION = {
    "volunteering": "voluntariado",
    "honors": "reconocimientos",
    "publications": "publicaciones",
    "courses": "cursos",
    "patents": "patentes",
    "organizations": "organizaciones",
    "test scores": "resultados de exámenes",
}

# Nombre de cada sección en el aviso de exportación parcial
SECCIONES = {
    "positions": "experiencia",
    "education": "formación",
    "skills": "habilidades",
    "languages": "idiomas",
    "certifications": "certificaciones",
    "email addresses": "email",
    "phonenumbers": "teléfono",
}

NIVELES = {
    "native or bilingual": "nativo o bilingüe",
    "full professional": "competencia profesional completa",
    "professional working": "competencia básica profesional",
    "limited working": "competencia básica limitada",
    "elementary": "competencia básica",
}

MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic")
_PREFIJOS_MES = {
    "jan": 1, "ene": 1, "feb": 2, "mar": 3, "apr": 4, "abr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "ago": 8, "sep": 9, "set": 9, "oct": 10, "nov": 11, "dec": 12, "dic": 12,
}


# ── Utilidades de texto y fechas ──

def _clave(texto: str) -> str:
    """Minúsculas, sin acentos y con los separadores unificados."""
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[\s_]+", " ", texto).strip().lower()


def _limpiar(texto: str) -> str:
    """Quita caracteres de control (salvo saltos de línea) y espacios sobrantes."""
    texto = (texto or "").replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    texto = re.sub(r"[\x00-\x09\x0b-\x1f\x7f-\x9f\u200b\ufeff]", "", texto)
    lineas = [re.sub(r"[ \u00a0]+", " ", linea).strip() for linea in texto.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lineas)).strip()


def _parse_fecha(texto: str) -> tuple[int, int] | None:
    """Devuelve (año, mes), con mes 0 si solo hay año; None si no se entiende."""
    t = _clave(texto)
    m = re.fullmatch(r"(\d{4})(?:[-/.](\d{1,2})(?:[-/.]\d{1,2})?)?", t)
    if m:
        anio, mes = int(m[1]), int(m[2] or 0)
    elif m := re.fullmatch(r"(?:\d{1,2}[-/.])?(\d{1,2})[-/.](\d{4})", t):
        anio, mes = int(m[2]), int(m[1])
        # 12/31/2020 o 31/12/2020: el mes es ambiguo, basta con el año
        if t.count("/") + t.count("-") + t.count(".") == 2:
            mes = 0
    elif m := re.fullmatch(r"(?:\d{1,2} )?(?:de )?([a-z]{3,10})\.?(?: \d{1,2},?)?,? (?:de )?(\d{4})", t):
        mes = _PREFIJOS_MES.get(m[1][:3], -1)
        anio = int(m[2])
    else:
        return None
    if not (1900 <= anio <= 2100 and 0 <= mes <= 12):
        return None
    return anio, mes


def _formato_fecha(texto: str) -> str:
    fecha = _parse_fecha(texto)
    if fecha is None:
        return _limpiar(texto).replace("\n", " ")  # mejor el original que perder el dato
    anio, mes = fecha
    return f"{MESES[mes - 1]} {anio}" if mes else str(anio)


def _es_actual(texto: str) -> bool:
    return _clave(texto) in ("present", "presente", "actualidad", "current", "actual")


def _rango(inicio: str, fin: str, abierto: bool = False) -> str:
    """Rango legible. `abierto`: sin fecha de fin significa que sigue en curso."""
    desde = _formato_fecha(inicio)
    if _es_actual(fin) or (abierto and desde and not fin.strip()):
        hasta = ACTUALIDAD
    else:
        hasta = _formato_fecha(fin)
    if desde and hasta and desde != hasta:
        return f"{desde} - {hasta}"
    return desde or hasta


def _orden(fila: dict) -> tuple:
    """Clave para ordenar de más reciente a más antiguo; sin fechas, al final."""
    inicio = _parse_fecha(fila["inicio"])
    fin = _parse_fecha(fila["fin"])
    if fin is None and inicio is not None and (not fila["fin"].strip() or _es_actual(fila["fin"])):
        fin = (9999, 0)
    return fin or inicio or (0, 0), inicio or (0, 0)


def _separar_logros(texto: str) -> tuple[str, list[str]]:
    """Las líneas con viñeta pasan a logros; el resto queda como descripción."""
    descripcion, logros = [], []
    for linea in texto.split("\n"):
        m = re.match(r"(?:[•●▪◦‣·✓✔➤►]\s*|[-–—*]\s+)(.+)", linea)
        if m:
            logros.append(m[1].strip())
        else:
            descripcion.append(linea)
    return _limpiar("\n".join(descripcion)), logros


def _unicos(textos) -> list[str]:
    vistos = {}
    for texto in textos:
        if texto:
            vistos.setdefault(texto.casefold(), texto)
    return list(vistos.values())


# ── Lectura del ZIP ──

def _comprobar_directorio(datos: bytes) -> None:
    """
    Mira el tamaño del índice antes de que zipfile lo cargue en memoria:
    50 MB de entradas vacías se convertirían en más de un millón de objetos.
    """
    cola = datos[-(65535 + 22):]
    pos = cola.rfind(b"PK\x05\x06")
    if pos == -1 or len(cola) < pos + 22:
        raise LinkedInImportError("El archivo no es un ZIP válido o está dañado.")
    tamano = int.from_bytes(cola[pos + 12:pos + 16], "little")
    es_zip64 = pos >= 20 and cola[pos - 20:pos - 16] == b"PK\x06\x07"
    if es_zip64 or tamano > MAX_DIRECTORIO_BYTES:
        raise LinkedInImportError("El ZIP contiene demasiados archivos.")


def _localizar_csv(zf: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    """Mapa {nombre normalizado: entrada}; si se repite, gana la menos profunda."""
    encontrados: dict[str, tuple[int, zipfile.ZipInfo]] = {}
    for info in zf.infolist():
        ruta = PurePosixPath(info.filename.replace("\\", "/"))
        if info.is_dir() or ruta.is_absolute() or ".." in ruta.parts or "__MACOSX" in ruta.parts:
            continue
        if ruta.suffix.lower() != ".csv" or ruta.name.startswith("."):
            continue
        nombre = _clave(ruta.stem)
        nombre = NOMBRES_ALTERNATIVOS.get(nombre, nombre)
        if nombre not in ARCHIVOS and nombre not in SIN_SECCION:
            continue
        nivel = len(ruta.parts)
        if nombre not in encontrados or nivel < encontrados[nombre][0]:
            encontrados[nombre] = (nivel, info)
    return {nombre: info for nombre, (_, info) in encontrados.items()}


def _leer_entrada(zf: zipfile.ZipFile, info: zipfile.ZipInfo) -> bytes:
    nombre = PurePosixPath(info.filename.replace("\\", "/")).name
    if info.flag_bits & 0x1:
        raise LinkedInImportError("El ZIP está protegido con contraseña. Descárgalo de nuevo desde LinkedIn.")
    # Con bz2 y lzma, zipfile no limita lo que descomprime en cada lectura
    if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        raise LinkedInImportError(f"{nombre} usa un método de compresión no admitido.")
    # El tamaño declarado puede mentir: el límite se aplica a lo leído de verdad
    with zf.open(info) as f:
        datos = f.read(MAX_CSV_BYTES + 1)
    if len(datos) > MAX_CSV_BYTES:
        raise LinkedInImportError(f"{nombre} es demasiado grande para ser un archivo de perfil.")
    return datos


def _decodificar(datos: bytes) -> str:
    if datos.startswith((b"\xff\xfe", b"\xfe\xff")):
        return datos.decode("utf-16", errors="replace")
    try:
        return datos.decode("utf-8-sig")
    except UnicodeDecodeError:
        return datos.decode("cp1252", errors="replace")


def _leer_filas(datos: bytes, tipo: str, avisos: list[str]) -> list[dict]:
    """Filas del CSV como dicts con todos los campos de `tipo` (vacíos si faltan)."""
    texto = _decodificar(datos).replace("\x00", "")
    campos = ARCHIVOS[tipo]
    etiqueta = tipo.title().replace("Phonenumbers", "PhoneNumbers") + ".csv"

    for separador in (",", ";", "\t"):
        columnas: dict[str, int] | None = None
        filas: list[dict] = []
        try:
            for n, celdas in enumerate(csv.reader(io.StringIO(texto, newline=""), delimiter=separador)):
                if columnas is None:
                    if n >= 10:  # puede haber notas antes de la cabecera
                        break
                    cabecera = [_clave(c) for c in celdas]
                    halladas = {
                        campo: cabecera.index(alias)
                        for campo, variantes in campos.items()
                        for alias in reversed(variantes) if alias in cabecera
                    }
                    if any(c in halladas for c in CLAVES[tipo]):
                        columnas = halladas
                    continue
                fila = {
                    campo: _limpiar(celdas[columnas[campo]])
                    if campo in columnas and columnas[campo] < len(celdas) else ""
                    for campo in campos
                }
                if not any(fila[c] for c in CLAVES[tipo]):
                    continue
                if len(filas) >= MAX_FILAS:
                    avisos.append(f"{etiqueta} tiene más de {MAX_FILAS} filas; solo se han importado las primeras.")
                    break
                filas.append(fila)
        except csv.Error:
            avisos.append(f"{etiqueta} está dañado; puede que falten datos.")
        if columnas is not None:
            return filas

    if texto.strip():
        avisos.append(f"No se reconocen las columnas de {etiqueta}; se ha omitido.")
    return []


# ── Conversión a la estructura de CV ──

def _web_y_github(celda: str) -> tuple[str, str]:
    """«[PORTFOLIO:https://a.dev,OTHER:https://github.com/x]» → (web, github)"""
    web = github = ""
    for url in re.findall(r"https?://[^\s,\]\"<>]+", celda):
        if re.match(r"https?://(www\.)?github\.com/", url, re.I):
            github = github or url
        else:
            web = web or url
    return web, github


def _email(filas: list[dict]) -> str:
    def puntos(fila):
        si = ("yes", "si", "true")
        return (_clave(fila["principal"]) in si, _clave(fila["confirmado"]) in si)
    return max(filas, key=puntos)["email"] if filas else ""


def _telefono(filas: list[dict]) -> str:
    if not filas:
        return ""
    prefijo = filas[0]["prefijo"].lstrip("+")
    numero = filas[0]["numero"]
    return f"+{prefijo} {numero}" if prefijo.isdigit() and not numero.startswith("+") else numero


def _nivel(texto: str) -> str:
    clave = re.sub(r" (proficiency|competence)$", "", _clave(texto))
    return NIVELES.get(clave, texto)


def _construir_cv(tablas: dict[str, list[dict]]) -> dict:
    perfil = (tablas["profile"] or [dict.fromkeys(ARCHIVOS["profile"], "")])[0]
    web, github = _web_y_github(perfil["webs"])

    experiencia = []
    for f in sorted(tablas["positions"], key=_orden, reverse=True):
        descripcion, logros = _separar_logros(f["descripcion"])
        experiencia.append({
            "empresa": f["empresa"],
            "cargo": f["cargo"],
            "fechas": _rango(f["inicio"], f["fin"], abierto=True),
            "ubicacion": f["ubicacion"],
            "descripcion": descripcion,
            "logros": logros,
        })

    educacion = []
    for f in sorted(tablas["education"], key=_orden, reverse=True):
        educacion.append({
            "institucion": f["institucion"],
            "titulo": f["titulo"],
            "campo": f["campo"],
            "fechas": _rango(f["inicio"], f["fin"]),
            "notas": "\n".join(x for x in (f["notas"], f["actividades"]) if x),
        })

    certificaciones = []
    for f in tablas["certifications"]:
        texto = f["nombre"] + (f" — {f['entidad']}" if f["entidad"] else "")
        fecha = _parse_fecha(f["inicio"])
        certificaciones.append(texto + (f" ({fecha[0]})" if fecha else ""))

    proyectos = []
    for f in sorted(tablas["projects"], key=_orden, reverse=True):
        fechas = _rango(f["inicio"], f["fin"])
        proyectos.append({
            "nombre": f["nombre"] + (f" ({fechas})" if fechas else ""),
            "descripcion": "\n".join(x for x in (f["descripcion"], f["url"]) if x),
        })

    return {
        "personal": {
            "nombre": f"{perfil['nombre']} {perfil['apellidos']}".strip(),
            "email": _email(tablas["email addresses"]),
            "telefono": _telefono(tablas["phonenumbers"]),
            "ubicacion": perfil["ubicacion"],
            "linkedin": "",  # la URL pública no viene en la exportación
            "github": github,
            "web": web,
            # Los generadores rotulan en español: fechas y niveles también
            "idioma_cv": "es",
        },
        "resumen": perfil["resumen"] or perfil["titular"],
        "experiencia": experiencia,
        "educacion": educacion,
        "habilidades": _unicos(f["nombre"] for f in tablas["skills"]),
        "idiomas": _unicos(
            f["nombre"] + (f" ({_nivel(f['nivel'])})" if f["nivel"] else "")
            for f in tablas["languages"]
        ),
        "certificaciones": _unicos(certificaciones),
        "proyectos": proyectos,
    }


# ── API del módulo ──

def importar_zip(datos: bytes) -> tuple[dict, list[str]]:
    """Convierte el ZIP de la exportación de LinkedIn en (cv, avisos)."""
    if len(datos) > MAX_ZIP_BYTES:
        raise LinkedInImportError("El ZIP supera el máximo de 50 MB. Pide a LinkedIn solo los datos del perfil.")
    _comprobar_directorio(datos)

    avisos: list[str] = []
    tablas: dict[str, list[dict]] = {tipo: [] for tipo in ARCHIVOS}
    try:
        with zipfile.ZipFile(io.BytesIO(datos)) as zf:
            if len(zf.infolist()) > MAX_ENTRADAS:
                raise LinkedInImportError("El ZIP contiene demasiados archivos.")
            encontrados = _localizar_csv(zf)
            if not any(t in encontrados for t in ("profile", "positions", "education")):
                raise LinkedInImportError(
                    "Este ZIP no parece una exportación de LinkedIn: faltan Profile.csv, "
                    "Positions.csv y Education.csv."
                )
            for tipo in ARCHIVOS:
                if tipo in encontrados:
                    tablas[tipo] = _leer_filas(_leer_entrada(zf, encontrados[tipo]), tipo, avisos)
    except LinkedInImportError:
        raise
    # ValueError: zipfile lo lanza con desplazamientos imposibles en el índice
    except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, ValueError) as e:
        raise LinkedInImportError("El archivo no es un ZIP válido o está dañado.") from e

    if "positions" not in encontrados and "education" not in encontrados:
        # Pasa al marcar solo «Perfil» en LinkedIn: el ZIP trae únicamente Profile.csv
        faltan = [texto for tipo, texto in SECCIONES.items() if tipo not in encontrados]
        avisos.append(
            f"LinkedIn te ha enviado un ZIP parcial, sin estos datos: {', '.join(faltan)}. "
            "Pide el archivo completo en «Descargar tus datos» (puede tardar 24 horas) e impórtalo, "
            "o complétalos a mano."
        )
    else:
        for tipo, archivo in (("profile", "Profile.csv"), ("positions", "Positions.csv"),
                              ("education", "Education.csv")):
            if tipo not in encontrados:
                avisos.append(f"El ZIP no incluye {archivo}; completa esos datos a mano.")
    avisos.append("LinkedIn no incluye en el ZIP la dirección de tu perfil; añádela a mano si la quieres en el CV.")
    omitidos = [texto for clave, texto in SIN_SECCION.items() if clave in encontrados]
    if omitidos:
        avisos.append(f"El CV no tiene sección para: {', '.join(omitidos)}. No se han importado.")

    cv = _construir_cv(tablas)
    if not (cv["personal"]["nombre"] or cv["experiencia"] or cv["educacion"]):
        raise LinkedInImportError("No se han encontrado datos de perfil en el ZIP.")
    return cv, list(dict.fromkeys(avisos))


def importar_pdf(datos: bytes, provider: str = "openrouter", model: str | None = None) -> tuple[dict, list[str]]:
    """Convierte el PDF de «Guardar como PDF» en (cv, avisos) usando la IA."""
    # Importación diferida: el ZIP funciona sin PyMuPDF ni providers
    from extractor import extract_text_from_pdf
    from parser import parse_cv_with_ai

    if len(datos) > MAX_PDF_BYTES:
        raise LinkedInImportError("El PDF supera el máximo de 10 MB.")
    fd, ruta = tempfile.mkstemp(suffix=".pdf")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(datos)
        try:
            texto = extract_text_from_pdf(ruta)
        except Exception as e:
            raise LinkedInImportError("No se puede leer el PDF: está dañado o protegido.") from e
    finally:
        os.unlink(ruta)
    if len(texto.strip()) < 50:
        raise LinkedInImportError("El PDF no contiene suficiente texto.")

    avisos = ["Datos extraídos con IA: revísalos con atención antes de generar el CV."]
    if len(texto) > 8000:  # recorte de parser._get_user_prompt
        avisos.append("El perfil es largo y la IA solo ha leído el principio; comprueba el final o usa el ZIP.")
    cv = parse_cv_with_ai(texto, provider=provider, model=model)
    if cv.get("_error"):
        raise RuntimeError(cv["_error"])
    return cv, avisos


def importar_linkedin(datos: bytes, provider: str = "openrouter",
                      model: str | None = None) -> tuple[str, dict, list[str]]:
    """Detecta el tipo por contenido, no por extensión. Devuelve (origen, cv, avisos)."""
    if datos.startswith(b"PK"):
        return ("zip", *importar_zip(datos))
    if b"%PDF-" in datos[:1024]:
        return ("pdf", *importar_pdf(datos, provider, model))
    raise LinkedInImportError("Sube el ZIP de tus datos de LinkedIn o el PDF de tu perfil.")
