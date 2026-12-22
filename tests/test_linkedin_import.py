"""Tests del importador de LinkedIn. Todos los datos son inventados."""
import io
import struct
import sys
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import linkedin_import as li
import main
from generators.harvard_docx import generate_harvard_docx
from generators.harvard_latex import generate_harvard_latex
from generators.harvard_md import generate_harvard_md
from generators.harvard_pdf import _build_harvard_html
from sample_data import SAMPLE_CV

FIXTURES = Path(__file__).parent / "fixtures"
client = TestClient(main.app)


def hacer_zip(archivos: dict, compresion=zipfile.ZIP_DEFLATED) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compresion) as zf:
        for nombre, contenido in archivos.items():
            zf.writestr(nombre, contenido)
    return buf.getvalue()


def zip_fixture(idioma: str, prefijo: str = "") -> bytes:
    carpeta = FIXTURES / f"linkedin_{idioma}"
    return hacer_zip({prefijo + p.name: p.read_bytes() for p in carpeta.glob("*.csv")})


def con_puestos(filas: str, cabecera="Company Name,Title,Description,Location,Started On,Finished On"):
    return li.importar_zip(hacer_zip({"Positions.csv": f"{cabecera}\n{filas}\n"}))


def test_zip_parcial_explica_que_falta_y_como_conseguirlo():
    """Al marcar solo «Perfil», LinkedIn envía un ZIP con Profile.csv y nada más."""
    perfil = (FIXTURES / "linkedin_es" / "Profile.csv").read_bytes()
    cv, avisos = li.importar_zip(hacer_zip({"Profile.csv": perfil}))
    assert cv["personal"]["nombre"] and not cv["experiencia"]
    parcial = [a for a in avisos if "ZIP parcial" in a]
    assert len(parcial) == 1
    for seccion in ("experiencia", "formación", "habilidades", "idiomas", "certificaciones", "email", "teléfono"):
        assert seccion in parcial[0]
    assert "archivo completo" in parcial[0]
    assert not any("no incluye" in a and ".csv" in a for a in avisos)


def test_zip_completo_no_se_marca_como_parcial():
    _, avisos = li.importar_zip(zip_fixture("es"))
    assert not any("parcial" in a for a in avisos)


@pytest.fixture
def cv_es():
    return li.importar_zip(zip_fixture("es"))[0]


class TestZipEspanol:
    def test_personal(self, cv_es):
        assert cv_es["personal"] == {
            "nombre": "Lucía Ficticia Peña",
            "email": "lucia@example.com",
            "telefono": "+34 600 000 000",
            "ubicacion": "Málaga, España",
            "linkedin": "",
            "github": "https://github.com/lucia-ficticia",
            "web": "https://lucia.example.com",
            "idioma_cv": "es",
        }

    def test_no_importa_datos_privados(self, cv_es):
        assert "Calle Inventada" not in str(cv_es) and "1990" not in str(cv_es)

    def test_experiencia(self, cv_es):
        actual, anterior = cv_es["experiencia"]
        assert actual["empresa"] == "Nube Inventada"
        assert actual["fechas"] == "ene 2020 - Presente"
        assert actual["descripcion"] == "Responsable de la plataforma de datos."
        assert actual["logros"] == ["Reduje un 40 % el coste de los procesos",
                                    "Coordiné un equipo de 4 personas"]
        assert anterior["fechas"] == "sept 2016 - dic 2019"

    def test_resto_de_secciones(self, cv_es):
        assert cv_es["educacion"] == [{
            "institucion": "Universidad Ficticia del Sur",
            "titulo": "Grado, Ingeniería Informática",
            "campo": "",
            "fechas": "2012 - 2016",
            "notas": "Matrícula de honor en el TFG\nClub de robótica",
        }]
        assert cv_es["habilidades"] == ["Python", "SQL", "Comunicación, liderazgo"]
        assert cv_es["idiomas"] == ["Español (nativo o bilingüe)",
                                    "Inglés (competencia profesional completa)", "Esperanto"]
        assert cv_es["certificaciones"] == ["Certificado Inventado de Datos — Academia Ficticia (2021)"]
        assert cv_es["proyectos"][0]["nombre"] == "Mapa de datos abiertos (feb 2022 - jun 2022)"

    def test_misma_estructura_que_el_ejemplo(self, cv_es):
        assert cv_es.keys() == SAMPLE_CV.keys()
        assert cv_es["personal"].keys() == SAMPLE_CV["personal"].keys()
        for seccion in ("experiencia", "educacion"):
            assert cv_es[seccion][0].keys() == SAMPLE_CV[seccion][0].keys()


class TestZipIngles:
    def test_importacion(self):
        cv, avisos = li.importar_zip(zip_fixture("en", prefijo="Basic_LinkedInDataExport/"))
        assert cv["personal"]["nombre"] == "Sam Placeholder"
        assert cv["resumen"] == "Product Designer at Madeup Labs"  # sin Summary: titular
        actual, anterior = cv["experiencia"]
        assert actual["fechas"] == "mar 2021 - Presente"
        assert actual["logros"][0] == 'Led the redesign of the "Atlas" app'
        assert anterior["fechas"] == "2018 - feb 2021"
        assert anterior["descripcion"] == "Worked on brand - and web - projects."
        assert cv["educacion"][0]["fechas"] == "sept 2014 - jun 2018"
        assert cv["idiomas"] == ["English (nativo o bilingüe)", "Irish (competencia básica limitada)"]
        assert any("voluntariado" in a for a in avisos)


class TestFechas:
    @pytest.mark.parametrize("texto,esperado", [
        ("Jan 2020", "ene 2020"), ("January 2020", "ene 2020"), ("sept. 2020", "sept 2020"),
        ("Aug 2020", "ago 2020"), ("agosto de 2020", "ago 2020"), ("2020", "2020"),
        ("2020-03", "mar 2020"), ("2020-03-15", "mar 2020"), ("03/2020", "mar 2020"),
        ("Jan 5, 2020", "ene 2020"), ("31 de diciembre de 2020", "dic 2020"),
        ("12/31/2020", "2020"), ("2020-13", "2020-13"), ("verano 2020", "verano 2020"), ("", ""),
    ])
    def test_formato(self, texto, esperado):
        assert li._formato_fecha(texto) == esperado

    def test_rangos_parciales(self):
        assert li._rango("2015", "") == "2015"
        assert li._rango("", "2016") == "2016"
        assert li._rango("", "", abierto=True) == ""
        assert li._rango("2015", "2015") == "2015"
        assert li._rango("2015", "Present") == "2015 - Presente"

    def test_orden(self):
        cv, _ = con_puestos("SinFecha,,,,,\nVieja,,,,2001,2002\nActual,,,,2010,\nReciente,,,,2003,2020")
        assert [e["empresa"] for e in cv["experiencia"]] == ["Actual", "Reciente", "Vieja", "SinFecha"]


class TestCsvImperfectos:
    def test_archivos_ausentes(self):
        cv, avisos = con_puestos("Ejemplo SA,Dev,,,2020,")
        assert cv["experiencia"][0]["empresa"] == "Ejemplo SA"
        assert cv["educacion"] == [] and cv["personal"]["nombre"] == ""
        assert any("Profile.csv" in a for a in avisos)

    def test_faltan_columnas(self):
        cv, _ = con_puestos("Dev,Ejemplo SA", cabecera="Title,Company Name")
        assert cv["experiencia"][0] == {"empresa": "Ejemplo SA", "cargo": "Dev", "fechas": "",
                                        "ubicacion": "", "descripcion": "", "logros": []}

    def test_filas_cortas_y_vacias(self):
        cv, _ = con_puestos("Ejemplo SA\n\n,,,,,\n")
        assert len(cv["experiencia"]) == 1

    def test_cabeceras_en_espanol_y_punto_y_coma(self):
        cv, _ = con_puestos("Ejemplo SA;Dev;2020", cabecera="Nombre de la empresa;Cargo;Fecha de inicio")
        assert cv["experiencia"][0]["fechas"] == "2020 - Presente"

    def test_notas_antes_de_la_cabecera(self):
        cv, _ = con_puestos("Name,Title,Company\nx,Dev,Ejemplo SA", cabecera="Notes:\nTexto libre\n")
        assert cv["experiencia"][0]["empresa"] == "Ejemplo SA"

    def test_columnas_desconocidas(self):
        datos = hacer_zip({"Positions.csv": "Foo,Bar\n1,2\n", "Profile.csv": "First Name\nLucía\n"})
        cv, avisos = li.importar_zip(datos)
        assert cv["experiencia"] == []
        assert any("Positions.csv" in a for a in avisos)

    @pytest.mark.parametrize("codificacion", ["utf-8", "utf-8-sig", "utf-16", "cp1252"])
    def test_codificaciones(self, codificacion):
        datos = "First Name,Last Name\nLucía,Peña\n".encode(codificacion)
        assert li.importar_zip(hacer_zip({"Profile.csv": datos}))[0]["personal"]["nombre"] == "Lucía Peña"

    def test_caracteres_de_control(self):
        cv, _ = con_puestos("Ejem\x00plo\x07 SA,Dev,,,,")
        assert cv["experiencia"][0]["empresa"] == "Ejemplo SA"

    def test_demasiadas_filas(self):
        cv, avisos = con_puestos("Ejemplo SA,,,,,\n" * (li.MAX_FILAS + 5))
        assert len(cv["experiencia"]) == li.MAX_FILAS
        assert any("filas" in a for a in avisos)


class TestZipNoFiable:
    def rechaza(self, datos, mensaje):
        with pytest.raises(li.LinkedInImportError, match=mensaje):
            li.importar_zip(datos)

    def test_no_es_zip(self):
        self.rechaza(b"PK\x03\x04 basura", "ZIP válido")

    def test_truncado(self):
        self.rechaza(zip_fixture("es")[:-40], "ZIP válido")

    def test_datos_corruptos(self):
        datos = bytearray(hacer_zip({"Profile.csv": "First Name\n" + "Lucía\n" * 50}))
        datos[45:55] = b"\xff" * 10
        self.rechaza(bytes(datos), "ZIP válido")

    def test_desplazamiento_imposible(self):
        datos = bytearray(zip_fixture("es"))
        fin = datos.rfind(b"PK\x05\x06")
        datos[fin + 16:fin + 20] = struct.pack("<I", 0x7FFFFFFF)
        self.rechaza(bytes(datos), "ZIP válido")

    def test_zip_ajeno(self):
        self.rechaza(hacer_zip({"foto.txt": "hola"}), "no parece una exportación")

    def test_sin_datos(self):
        self.rechaza(hacer_zip({"Profile.csv": "First Name,Last Name\n"}), "No se han encontrado datos")

    def test_tamano_maximo(self, monkeypatch):
        monkeypatch.setattr(li, "MAX_ZIP_BYTES", 100)
        self.rechaza(zip_fixture("es"), "50 MB")

    def test_bomba_de_descompresion(self):
        datos = hacer_zip({"Profile.csv": b"a" * (li.MAX_CSV_BYTES + 1)})
        assert len(datos) < 50_000
        self.rechaza(datos, "demasiado grande")

    def test_tamano_declarado_falso(self):
        """El tamaño declarado en el índice no sirve para saltarse el límite."""
        datos = bytearray(hacer_zip({"Profile.csv": b"a" * (li.MAX_CSV_BYTES + 1)}))
        indice = datos.rfind(b"PK\x01\x02")
        datos[indice + 24:indice + 28] = struct.pack("<I", 10)
        with pytest.raises(li.LinkedInImportError):
            li.importar_zip(bytes(datos))

    def test_demasiadas_entradas(self, monkeypatch):
        monkeypatch.setattr(li, "MAX_ENTRADAS", 3)
        self.rechaza(zip_fixture("es"), "demasiados archivos")

    def test_indice_enorme(self, monkeypatch):
        monkeypatch.setattr(li, "MAX_DIRECTORIO_BYTES", 100)
        self.rechaza(zip_fixture("es"), "demasiados archivos")

    @pytest.mark.parametrize("metodo", [zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA])
    def test_compresion_no_admitida(self, metodo):
        self.rechaza(hacer_zip({"Profile.csv": "First Name\nX\n"}, metodo), "compresión")

    def test_cifrado(self):
        datos = bytearray(hacer_zip({"Profile.csv": "First Name\nX\n"}))
        datos[datos.rfind(b"PK\x01\x02") + 8] |= 1
        self.rechaza(bytes(datos), "contraseña")

    def test_rutas_peligrosas_se_ignoran(self):
        malo = "First Name\nIntruso\n"
        cv, _ = li.importar_zip(hacer_zip({
            "../Profile.csv": malo, "/Profile.csv": malo, "..\\Profile.csv": malo,
            "__MACOSX/Profile.csv": malo, "export/Profile.csv": "First Name\nLucía\n",
        }))
        assert cv["personal"]["nombre"] == "Lucía"

    def test_no_escribe_en_disco(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        li.importar_zip(zip_fixture("es"))
        assert list(tmp_path.iterdir()) == []


class TestGeneradores:
    """El CV importado llega completo a todos los formatos."""
    ESPERADO = ("Lucía Ficticia Peña", "Nube Inventada", "Ingeniera de datos sénior",
                "ene 2020 - Presente", "Coordiné un equipo", "Universidad Ficticia del Sur",
                "Python", "Esperanto", "Academia Ficticia", "Mapa de datos abiertos")

    def test_html(self, cv_es):
        html = _build_harvard_html(cv_es)
        for texto in self.ESPERADO:
            assert texto in html
        assert "I+D &amp; analítica" in html and "&lt;procesos&gt;" in html

    def test_html_no_admite_etiquetas(self):
        html = _build_harvard_html({
            "personal": {"nombre": "<img src='file:///x'>", "web": 'https://a.example/"><b>'},
            "habilidades": ["<script>"], "proyectos": [{"nombre": "<i>"}]})
        assert "<img" not in html and "<b>" not in html and "<script" not in html and "<i>" not in html

    def test_enlace_sin_esquema(self):
        html = _build_harvard_html({"personal": {"linkedin": "linkedin.com/in/ejemplo"}})
        assert 'href="https://linkedin.com/in/ejemplo"' in html

    def test_markdown(self, cv_es, tmp_path):
        texto = Path(generate_harvard_md(cv_es, str(tmp_path / "cv.md"))).read_text(encoding="utf-8")
        assert all(t in texto for t in self.ESPERADO)

    def test_docx(self, cv_es, tmp_path):
        from docx import Document
        doc = Document(generate_harvard_docx(cv_es, str(tmp_path / "cv.docx")))
        texto = "\n".join(p.text for p in doc.paragraphs)
        assert all(t in texto for t in self.ESPERADO)

    def test_latex(self, cv_es):
        tex = generate_harvard_latex(cv_es)
        assert all(t in tex for t in self.ESPERADO)

    def test_latex_con_el_cv_de_ejemplo(self):
        assert "TechGlobal Solutions" in generate_harvard_latex(SAMPLE_CV)


class TestEndpoint:
    def subir(self, datos, nombre="export.zip", **form):
        return client.post("/api/import/linkedin", files={"file": (nombre, datos)}, data=form)

    @pytest.mark.parametrize("formato", ["pdf", "docx", "md", "tex", "json"])
    def test_importar_y_generar(self, formato, tmp_path, monkeypatch):
        monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)
        resp = self.subir(zip_fixture("es"))
        assert resp.status_code == 200
        assert resp.json()["origen"] == "zip"
        built = client.post("/api/build", json={**resp.json()["cv"], "output_format": formato})
        assert built.status_code == 200 and len(built.content) > 500

    @pytest.mark.parametrize("plantilla", ["harvard", "modern", "creative", "academic"])
    def test_plantillas(self, plantilla, cv_es, tmp_path, monkeypatch):
        fitz = pytest.importorskip("fitz")
        monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path)
        resp = client.post("/api/build", json={**cv_es, "template": plantilla})
        texto = "".join(p.get_text() for p in fitz.open(stream=resp.content, filetype="pdf"))
        assert "Nube Inventada" in texto and "Mapa de datos abiertos" in texto
        # Empresa y fecha separadas, y nada pegado al borde de la página
        doc = fitz.open(stream=resp.content, filetype="pdf")
        palabras = [w for p in doc for w in p.get_text("words")]
        assert "Inventadaene" not in [w[4] for w in palabras]
        assert min(w[0] for w in palabras) > 20

    def test_errores_400(self):
        assert self.subir(b"hola").status_code == 400
        assert self.subir(b"").status_code == 400
        resp = self.subir(b"PK\x03\x04")
        assert resp.status_code == 400 and "ZIP" in resp.json()["detail"]
        assert self.subir(b"%PDF-1.7 roto", "p.pdf").status_code == 400

    def pdf(self):
        fitz = pytest.importorskip("fitz")
        doc = fitz.open()
        doc.new_page().insert_text((72, 72), "Sam Placeholder\nProduct Designer\nExperience\nMadeup Labs, 2021 - Present")
        return doc.tobytes()

    def test_pdf_usa_el_parser_con_ia(self, monkeypatch):
        llamada = {}

        def falso(texto, provider, model):
            llamada.update(texto=texto, provider=provider)
            return {"personal": {"nombre": "Sam Placeholder"}}
        monkeypatch.setattr("parser.parse_cv_with_ai", falso)
        resp = self.subir(self.pdf(), "Profile.pdf", provider="ollama")
        assert resp.status_code == 200
        assert resp.json()["origen"] == "pdf" and resp.json()["avisos"]
        assert "Madeup Labs" in llamada["texto"] and llamada["provider"] == "ollama"

    @pytest.mark.parametrize("fallo", ["excepcion", "json"])
    def test_pdf_con_fallo_de_la_ia(self, monkeypatch, fallo):
        def falso(*args, **kwargs):
            if fallo == "excepcion":
                raise RuntimeError("clave-secreta")
            return {"_error": "x", "_raw": "clave-secreta"}
        monkeypatch.setattr("parser.parse_cv_with_ai", falso)
        resp = self.subir(self.pdf(), "Profile.pdf")
        assert resp.status_code == 502 and "clave-secreta" not in resp.text
