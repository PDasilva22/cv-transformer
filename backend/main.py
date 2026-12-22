"""
CV Transformer Pro — Backend Principal v2.0
FastAPI: logging, error handling, multi-provider, health, analytics
"""
import os
import uuid
import json
import logging
import time
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import asyncio

from extractor import extract_text_from_pdf, extract_metadata
from parser import parse_cv_with_ai
from providers.ollama import list_ollama_models
from generators.harvard_pdf import generate_harvard_pdf
from generators.harvard_docx import generate_harvard_docx
from generators.harvard_md import generate_harvard_md, extract_text_from_markdown
from generators.harvard_latex import generate_harvard_latex
from generators.templates import list_templates
from share import SHARES
from linkedin_import import LinkedInImportError, MAX_ZIP_BYTES, importar_linkedin

# ── Logging ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger("cv-transformer")

# ── App ──
app = FastAPI(
    title="CV Transformer Pro",
    version="2.0.0",
    description="Transforma currículums PDF en formato Harvard con IA multi-provider",
    docs_url="/docs",
    redoc_url=None,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directories
BASE_DIR = Path(__file__).parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# Static files
frontend_path = BASE_DIR / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

# In-memory analytics
analytics = {"total_transforms": 0, "total_errors": 0, "by_provider": {}}


# ── Middleware ──
@app.middleware("http")
async def add_timing_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{elapsed:.3f}s"
    return response


# ── Routes ──

@app.get("/", response_class=HTMLResponse)
async def root():
    index_path = frontend_path / "index.html"
    if index_path.exists():
        return index_path.read_text(encoding="utf-8")
    return "<h1>CV Transformer Pro API</h1><p>Frontend no encontrado. Ve a <a href='/docs'>/docs</a></p>"


@app.get("/api/health")
async def health():
    """Health check con métricas del sistema"""
    return {
        "status": "ok",
        "version": "2.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "analytics": analytics,
        "providers": {
            "openrouter": "configured" if os.environ.get("OPENROUTER_API_KEY") else "missing_key",
            "deepseek": "configured" if os.environ.get("DEEPSEEK_API_KEY") else "missing_key",
            "nvidia": "configured" if os.environ.get("NVIDIA_API_KEY") else "missing_key",
            "ollama": "available" if list_ollama_models() else "not_running",
        },
    }


@app.get("/api/providers")
async def list_providers():
    """Lista los providers disponibles y su estado"""
    providers = {
        "openrouter": {
            "name": "OpenRouter",
            "default_model": "google/gemini-2.5-flash-lite",
            "cost": "free",
            "status": "configured" if os.environ.get("OPENROUTER_API_KEY") else "needs_key",
            "icon": "🌐",
        },
        "ollama": {
            "name": "Ollama",
            "default_model": "llama3.2",
            "cost": "free",
            "status": "available" if list_ollama_models() else "not_running",
            "icon": "🖥️",
            "models": list_ollama_models(),
        },
        "deepseek": {
            "name": "DeepSeek",
            "default_model": "deepseek-chat",
            "cost": "paid",
            "status": "configured" if os.environ.get("DEEPSEEK_API_KEY") else "needs_key",
            "icon": "🐋",
        },
        "nvidia": {
            "name": "NVIDIA NIM",
            "default_model": "nvidia/llama-3.1-nemotron-70b-instruct",
            "cost": "free",
            "status": "configured" if os.environ.get("NVIDIA_API_KEY") else "needs_key",
            "icon": "🎮",
        },
    }
    return providers


@app.post("/api/transform")
async def transform_cv(
    file: UploadFile = File(...),
    provider: str = Form("openrouter"),
    model: Optional[str] = Form(None),
    output_format: str = Form("pdf"),
):
    """Endpoint principal: subir PDF → extraer → analizar con IA → generar Harvard"""
    job_id = uuid.uuid4().hex[:12]
    logger.info(f"[{job_id}] Nueva transformación: {file.filename} | provider={provider} | format={output_format}")

    # Validar archivo
    if not file.filename:
        raise HTTPException(400, "Nombre de archivo requerido")
    ext = file.filename.lower().rsplit(".", 1)[-1] if "." in file.filename else ""
    if ext not in ("pdf", "md", "markdown"):
        analytics["total_errors"] += 1
        raise HTTPException(400, "Solo se aceptan archivos PDF o Markdown (.md)")

    # Validar tamaño
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        analytics["total_errors"] += 1
        raise HTTPException(400, "Archivo demasiado grande. Máximo 10MB.")
    if len(content) < 100:
        analytics["total_errors"] += 1
        raise HTTPException(400, "El archivo está vacío o corrupto.")

    # Guardar
    upload_path = UPLOAD_DIR / f"{job_id}_{file.filename}"
    with open(upload_path, "wb") as f:
        f.write(content)
    logger.info(f"[{job_id}] Archivo guardado: {len(content)} bytes, ext={ext}")

    # Extraer texto según formato
    try:
        if ext == "md" or ext == "markdown":
            raw_text = extract_text_from_markdown(str(upload_path))
            metadata = {"pages": 1, "format": "Markdown", "file_size": len(content)}
            logger.info(f"[{job_id}] Markdown extraído: {len(raw_text)} chars")
        else:
            raw_text = extract_text_from_pdf(str(upload_path))
            metadata = extract_metadata(str(upload_path))
            logger.info(f"[{job_id}] Texto extraído: {len(raw_text)} chars, {metadata.get('pages', '?')} páginas")
    except Exception as e:
        logger.error(f"[{job_id}] Error extrayendo texto: {e}")
        cleanup(upload_path)
        analytics["total_errors"] += 1
        raise HTTPException(500, f"Error al extraer texto del PDF: {e}")

    if not raw_text or len(raw_text.strip()) < 50:
        cleanup(upload_path)
        analytics["total_errors"] += 1
        raise HTTPException(400, "El PDF no contiene suficiente texto. ¿Es un documento escaneado? Prueba con OCR.")

    # Parsear con IA
    try:
        cv_data = parse_cv_with_ai(raw_text, provider=provider, model=model)
        logger.info(f"[{job_id}] CV analizado: {cv_data.get('personal', {}).get('nombre', '?')}")
    except Exception as e:
        logger.error(f"[{job_id}] Error de IA: {e}")
        cleanup(upload_path)
        analytics["total_errors"] += 1
        raise HTTPException(500, f"Error al analizar el CV: {e}")

    # Generar documento
    output_path = OUTPUT_DIR / f"{job_id}_harvard"
    try:
        fmt = output_format.lower()
        if fmt == "docx":
            result_path = generate_harvard_docx(cv_data, str(output_path) + ".docx")
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            filename = f"CV_Harvard_{cv_data.get('personal', {}).get('nombre', 'output')}.docx"
        elif fmt == "md":
            result_path = generate_harvard_md(cv_data, str(output_path) + ".md")
            media_type = "text/markdown; charset=utf-8"
            filename = f"CV_Harvard_{cv_data.get('personal', {}).get('nombre', 'output')}.md"
        elif fmt == "json":
            result_path = str(output_path) + ".json"
            with open(result_path, "w", encoding="utf-8") as f:
                json.dump(cv_data, f, indent=2, ensure_ascii=False)
            media_type = "application/json"
            filename = f"CV_Harvard_{cv_data.get('personal', {}).get('nombre', 'output')}.json"
        else:
            result_path = generate_harvard_pdf(cv_data, str(output_path) + ".pdf")
            media_type = "application/pdf"
            filename = f"CV_Harvard_{cv_data.get('personal', {}).get('nombre', 'output')}.pdf"
        logger.info(f"[{job_id}] Documento generado: {result_path}")
    except Exception as e:
        logger.error(f"[{job_id}] Error generando documento: {e}")
        cleanup(upload_path)
        analytics["total_errors"] += 1
        raise HTTPException(500, f"Error al generar el documento: {e}")

    # Limpiar
    cleanup(upload_path)

    # Analytics
    analytics["total_transforms"] += 1
    analytics["by_provider"][provider] = analytics["by_provider"].get(provider, 0) + 1

    # Sanitizar filename (remover chars no ASCII)
    safe_filename = filename.encode("ascii", "ignore").decode().replace(" ", "_")[:100]

    return FileResponse(
        result_path,
        media_type=media_type,
        filename=safe_filename,
        headers={
            "X-Job-ID": job_id,
            "X-CV-Name": str(cv_data.get("personal", {}).get("nombre", ""))[:100],
        },
    )


@app.get("/api/preview/{job_id}")
async def preview_cv(job_id: str):
    """Previsualizar un CV generado"""
    pdf_path = OUTPUT_DIR / f"{job_id}_harvard.pdf"
    if pdf_path.exists():
        return FileResponse(pdf_path, media_type="application/pdf")
    docx_path = OUTPUT_DIR / f"{job_id}_harvard.docx"
    if docx_path.exists():
        return FileResponse(
            docx_path,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    raise HTTPException(404, "Documento no encontrado")


@app.post("/api/parse-text")
async def parse_text_endpoint(
    text: str = Form(...),
    provider: str = Form("openrouter"),
    model: Optional[str] = Form(None),
):
    """Endpoint de debug: analizar texto de CV sin archivo PDF"""
    try:
        cv_data = parse_cv_with_ai(text, provider=provider, model=model)
        return JSONResponse({"success": True, "data": cv_data})
    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


@app.get("/api/analytics")
async def get_analytics():
    """Estadísticas de uso"""
    return {
        "total_transforms": analytics["total_transforms"],
        "total_errors": analytics["total_errors"],
        "by_provider": analytics["by_provider"],
        "success_rate": (
            round(analytics["total_transforms"] / max(analytics["total_transforms"] + analytics["total_errors"], 1) * 100, 1)
        ),
    }


@app.post("/api/transform/stream")
async def transform_stream(
    file: UploadFile = File(...),
    provider: str = Form("openrouter"),
    model: Optional[str] = Form(None),
    output_format: str = Form("md"),
):
    """Transforma con streaming SSE del progreso en tiempo real"""
    async def event_stream():
        job_id = uuid.uuid4().hex[:12]
        yield f"data: {json.dumps({'event': 'start', 'job_id': job_id, 'filename': file.filename})}\n\n"

        # Validar
        ext = file.filename.lower().rsplit(".", 1)[-1] if "." in file.filename else ""
        if ext not in ("pdf", "md", "markdown"):
            yield f"data: {json.dumps({'event': 'error', 'message': 'Formato no soportado'})}\n\n"
            return

        content = await file.read()
        upload_path = UPLOAD_DIR / f"{job_id}_{file.filename}"

        # Extracción
        yield f"data: {json.dumps({'event': 'progress', 'stage': 'extracting', 'progress': 15})}\n\n"
        await asyncio.sleep(0.1)

        try:
            with open(upload_path, "wb") as f:
                f.write(content)
            if ext in ("md", "markdown"):
                raw_text = extract_text_from_markdown(str(upload_path))
            else:
                raw_text = extract_text_from_pdf(str(upload_path))
        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'message': str(e)})}\n\n"
            return
        finally:
            # Con el texto extraído ya no hace falta: se borra también si algo falla después
            cleanup(upload_path)

        if not raw_text or len(raw_text.strip()) < 50:
            yield f"data: {json.dumps({'event': 'error', 'message': 'Texto insuficiente en el documento'})}\n\n"
            return

        # Análisis IA
        yield f"data: {json.dumps({'event': 'progress', 'stage': 'analyzing', 'progress': 40})}\n\n"
        try:
            cv_data = parse_cv_with_ai(raw_text, provider=provider, model=model)
        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'message': f'Error IA: {e}'})}\n\n"
            return

        # Generación
        yield f"data: {json.dumps({'event': 'progress', 'stage': 'generating', 'progress': 70, 'cv_data': cv_data})}\n\n"
        output_path = OUTPUT_DIR / f"{job_id}_harvard"
        try:
            fmt = output_format.lower()
            if fmt == "docx":
                result_path = generate_harvard_docx(cv_data, str(output_path) + ".docx")
            elif fmt == "json":
                result_path = str(output_path) + ".json"
                with open(result_path, "w", encoding="utf-8") as f:
                    json.dump(cv_data, f, indent=2, ensure_ascii=False)
            else:
                result_path = generate_harvard_md(cv_data, str(output_path) + ".md")
        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'message': f'Error generando: {e}'})}\n\n"
            return

        yield f"data: {json.dumps({'event': 'complete', 'job_id': job_id, 'progress': 100, 'result_url': f'/api/preview/{job_id}'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/transform/batch")
async def transform_batch(
    files: list[UploadFile] = File(...),
    provider: str = Form("openrouter"),
    model: Optional[str] = Form(None),
    output_format: str = Form("md"),
):
    """Procesa múltiples CVs en lote"""
    results = []
    for file in files:
        try:
            content = await file.read()
            ext = file.filename.lower().rsplit(".", 1)[-1] if "." in file.filename else ""

            # Guardar y extraer; la subida se borra siempre, aunque falle la extracción
            upload_path = UPLOAD_DIR / f"batch_{uuid.uuid4().hex[:8]}_{file.filename}"
            try:
                with open(upload_path, "wb") as f:
                    f.write(content)
                if ext in ("md", "markdown"):
                    raw_text = extract_text_from_markdown(str(upload_path))
                else:
                    raw_text = extract_text_from_pdf(str(upload_path))
            finally:
                cleanup(upload_path)

            # Parsear
            cv_data = parse_cv_with_ai(raw_text, provider=provider, model=model)

            # Generar
            job_id = uuid.uuid4().hex[:12]
            output_path = OUTPUT_DIR / f"batch_{job_id}"
            if output_format.lower() == "json":
                result_path = str(output_path) + ".json"
                with open(result_path, "w", encoding="utf-8") as f:
                    json.dump(cv_data, f, indent=2, ensure_ascii=False)
            else:
                result_path = generate_harvard_md(cv_data, str(output_path) + ".md")

            results.append({
                "filename": file.filename,
                "status": "success",
                "nombre": cv_data.get("personal", {}).get("nombre", "?"),
                "job_id": job_id,
                "preview_url": f"/api/preview/{job_id}",
            })
        except Exception as e:
            results.append({
                "filename": file.filename if file.filename else "unknown",
                "status": "error",
                "error": str(e),
            })

    analytics["total_transforms"] += len([r for r in results if r["status"] == "success"])
    return JSONResponse({"total": len(files), "results": results})


@app.get("/api/sample-preview")
async def sample_preview(format: str = "pdf"):
    """Devuelve un CV Harvard de ejemplo para preview"""
    try:
        from sample_data import SAMPLE_CV
        from generators.harvard_md import generate_harvard_md
        from generators.harvard_pdf import generate_harvard_pdf

        output_path = OUTPUT_DIR / "sample_harvard"
        if format == "md":
            result = generate_harvard_md(SAMPLE_CV, str(output_path) + ".md")
            return FileResponse(result, media_type="text/markdown; charset=utf-8")
        elif format == "json":
            return JSONResponse(SAMPLE_CV)
        else:
            result = generate_harvard_pdf(SAMPLE_CV, str(output_path) + ".pdf")
            return FileResponse(result, media_type="application/pdf")
    except Exception as e:
        # Fallback: JSON
        from sample_data import SAMPLE_CV
        return JSONResponse(SAMPLE_CV)


@app.post("/api/build")
async def build_cv(data: dict):
    """Crea un CV Harvard desde cero con datos proporcionados por formulario"""
    try:
        job_id = uuid.uuid4().hex[:12]
        output_format = data.get("output_format", "pdf")
        template = data.get("template", "harvard")
        output_path = OUTPUT_DIR / f"built_{job_id}"

        if output_format == "md":
            result_path = generate_harvard_md(data, str(output_path) + ".md")
            media_type = "text/markdown; charset=utf-8"
        elif output_format == "docx":
            result_path = generate_harvard_docx(data, str(output_path) + ".docx")
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        elif output_format == "json":
            result_path = str(output_path) + ".json"
            with open(result_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            media_type = "application/json"
        elif output_format == "tex":
            result_path = str(output_path) + ".tex"
            with open(result_path, "w", encoding="utf-8") as f:
                f.write(generate_harvard_latex(data))
            media_type = "application/x-tex"
        else:
            result_path = generate_harvard_pdf(data, str(output_path) + ".pdf",
                                              template=template)
            media_type = "application/pdf"
        analytics["total_transforms"] += 1
        return FileResponse(result_path, media_type=media_type,
            filename=f"CV_Harvard_{data.get('personal', {}).get('nombre', 'output')}.{output_format}")

    except Exception as e:
        raise HTTPException(500, f"Error al generar CV: {e}")


@app.post("/api/import/linkedin")
def import_linkedin(
    file: UploadFile = File(...),
    provider: str = Form("openrouter"),
    model: Optional[str] = Form(None),
):
    """
    Importa el ZIP de datos (sin IA) o el PDF de perfil (con IA) de LinkedIn.
    Devuelve los datos para revisarlos; el CV se genera después con /api/build.
    """
    # Endpoint síncrono: FastAPI lo ejecuta en un hilo y no bloquea el servidor
    content = file.file.read(MAX_ZIP_BYTES + 1)
    try:
        origen, cv, avisos = importar_linkedin(content, provider, model)
    except LinkedInImportError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        # Sin datos del perfil en el log
        logger.error(f"Error importando de LinkedIn: {type(e).__name__}")
        raise HTTPException(502, "La IA no ha podido analizar el PDF. Comprueba el proveedor "
                                 "elegido o importa el ZIP, que no necesita IA.")
    return {"origen": origen, "cv": cv, "avisos": avisos}


@app.post("/api/enhance")
async def enhance_cv(
    text: str = Form(...),
    provider: str = Form("openrouter"),
    model: Optional[str] = Form(None),
):
    """Analiza un CV y sugiere mejoras profesionales"""
    system_prompt = """Eres un experto en revisión de currículums (CVs) y reclutamiento.
Analiza el CV proporcionado y sugiere mejoras profesionales. Sé específico y accionable.

Devuelve un JSON con esta estructura:
{
  "puntuacion": 7,                   // 1-10
  "fortalezas": ["Punto fuerte 1"],
  "mejoras": ["Área a mejorar 1"],
  "verbos_sugeridos": {              // Verbos de acción más impactantes
    "original": ["verbo1", "verbo2"],
    "sugerido": ["VerboMejor1", "VerboMejor2"]
  },
  "metricas_faltantes": ["Frase sin métrica que debería cuantificarse"],
  "keywords_ats": ["palabra clave ATS que falta 1"],
  "resumen_mejorado": "Versión mejorada del resumen profesional (opcional)",
  "notas": "Consejo general"
}"""

    user_prompt = f"""Analiza este CV y sugiere mejoras:

--- CV ---
{text[:8000]}
--- FIN ---"""

    try:
        raw = ""
        if provider == "ollama":
            from providers.ollama import call_ollama
            raw = call_ollama(system_prompt, user_prompt, model)
        elif provider == "deepseek":
            from providers.deepseek import call_deepseek
            raw = call_deepseek(system_prompt, user_prompt, model)
        else:
            from providers.openrouter import call_openrouter
            raw = call_openrouter(system_prompt, user_prompt, model)

        # Parsear
        from parser import _clean_json_response
        feedback = _clean_json_response(raw)
        return JSONResponse({"success": True, "feedback": feedback})

    except Exception as e:
        return JSONResponse({"success": False, "error": str(e)}, status_code=500)


def cleanup(filepath):
    """Eliminar archivo temporal de forma segura"""
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except Exception as e:
        logger.warning(f"Error limpiando {filepath}: {e}")


if __name__ == "__main__":
    import uvicorn
    logger.info("Iniciando CV Transformer Pro v2.0 en puerto 8009")
    uvicorn.run(app, host="127.0.0.1", port=8009)


@app.get("/api/templates")
async def api_templates():
    """Plantillas de estilo disponibles."""
    return {"templates": list_templates()}


# ── Enlaces temporales para compartir ──────────────────────────────

@app.post("/api/share")
async def create_share(payload: dict):
    """Crea un enlace temporal para un CV generado.

    Body: {"job_id": "...", "filename": "CV.pdf", "ttl_minutes": 60}
    """
    job_id = payload.get("job_id")
    if not job_id:
        raise HTTPException(400, "job_id requerido")
    filename = payload.get("filename", f"{job_id}.pdf")

    # buscar el archivo generado (built_<job_id>.*)
    candidates = sorted(OUTPUT_DIR.glob(f"built_{job_id}.*"))
    if not candidates:
        raise HTTPException(404, "CV no encontrado")
    path = candidates[-1]

    ttl = int(payload.get("ttl_minutes", 60))
    token, expires = SHARES.create(str(path), filename, ttl)
    from datetime import datetime, timezone
    return {"share_url": f"/api/share/{token}",
            "expires_at": datetime.fromtimestamp(
                expires, tz=timezone.utc).isoformat()}


@app.get("/api/share/{token}")
async def get_shared(token: str):
    """Sirve el CV compartido mientras el enlace no haya expirado."""
    share = SHARES.resolve(token)
    if share is None:
        # expirado o inexistente: mismo 404, sin distinguir
        raise HTTPException(404, "Enlace no disponible")
    from pathlib import Path as _P
    if not _P(share.path).exists():
        raise HTTPException(404, "Enlace no disponible")
    return FileResponse(share.path, filename=share.filename)
