# 🎓 CV Transformer Pro

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0-crimson?style=for-the-badge" alt="Version">
  <img src="https://img.shields.io/badge/tests-153%20passed-brightgreen?style=for-the-badge" alt="Tests">
  <img src="https://img.shields.io/badge/coverage-79%25-yellow?style=for-the-badge" alt="Coverage">
  <img src="https://img.shields.io/badge/python-3.12-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-lightgrey?style=for-the-badge" alt="License">
</p>

<p align="center">
  <b>IA multi-provider que transforma, crea y mejora currículums en formato Harvard.</b><br>
  <i>PDF · DOCX · Markdown · JSON — con Ollama, OpenRouter, DeepSeek o NVIDIA.</i>
</p>

---

## 🧠 ¿Qué es CV Transformer?

**CV Transformer** es una plataforma completa de currículums potenciada por inteligencia artificial. 
Sube tu CV en PDF o Markdown, y la IA lo analiza, extrae cada detalle y genera un currículum profesional 
en **formato Harvard** impecable. Pero no se queda ahí — también puedes **crear uno desde cero** con un wizard 
guiado, o **mejorar tu CV actual** con sugerencias accionables de la IA.

### ✨ Cuatro modos, un solo motor

| Modo | Descripción | Resultado |
|---|---|---|
| 🔄 **Transformar** | Sube un CV y la IA lo convierte a Harvard | PDF, DOCX, MD o JSON |
| ✏️ **Crear nuevo** | Wizard de 3 pasos para construir tu CV desde cero | Documento Harvard profesional |
| 💼 **LinkedIn** | Importa los datos que descargas de LinkedIn y revísalos antes de generar | PDF, DOCX, MD, LaTeX o JSON |
| 🌟 **Mejorar** | La IA analiza tu CV y te dice qué cambiar | Puntuación, fortalezas, mejoras, verbos, keywords |

---

## 🏗️ Arquitectura

```mermaid
graph TB
    subgraph Frontend["🖥️ Frontend — Vanilla HTML/CSS/JS"]
        UI["Panel Principal<br/>Arrastra PDF/MD · Wizard · Mejoras"]
        PREVIEW["Preview PDF en vivo"]
        DIFF["Diff2HTML — Comparativa antes/después"]
    end

    subgraph API["⚡ FastAPI Backend — puerto 8009"]
        ROUTER["Router REST + SSE Streaming"]
        HEALTH["/api/health · /api/providers"]
        TRANSFORM["/api/transform<br/>/api/transform/stream<br/>/api/transform/batch"]
        BUILD["/api/build · /api/enhance<br/>/api/sample-preview"]
    end

    subgraph Pipeline["🔧 Pipeline de Procesamiento"]
        EXTRACT["📄 Extractor<br/>PDF → PyMuPDF<br/>MD → texto plano"]
        PARSE["🤖 Parser IA<br/>Prompt engineering<br/>por provider"]
        NORMALIZE["🔍 Post-procesador<br/>Normaliza idiomas<br/>Dedup certificaciones<br/>Split habilidades"]
    end

    subgraph Generators["📦 Generadores de Documento"]
        PDF_GEN["📕 Harvard PDF<br/>WeasyPrint + CSS"]
        DOCX_GEN["📘 Harvard DOCX<br/>python-docx"]
        MD_GEN["📝 Harvard MD<br/>Markdown estructurado"]
        JSON_GEN["📋 JSON<br/>Datos estructurados"]
    end

    subgraph Providers["🌐 Multi-Provider IA"]
        OLLAMA["🖥️ Ollama<br/>gemma4 · llama3.2<br/>qwen · mistral"]
        OPENROUTER["🌐 OpenRouter<br/>gemini-2.5-flash-lite<br/>+200 modelos"]
        DEEPSEEK["🐋 DeepSeek<br/>deepseek-chat"]
        NVIDIA["🎮 NVIDIA NIM<br/>nemotron-70b"]
    end

    UI -->|"upload PDF/MD"| TRANSFORM
    UI -->|"wizard datos"| BUILD
    UI -->|"texto CV"| ROUTER
    TRANSFORM --> EXTRACT
    BUILD --> PDF_GEN
    ROUTER --> PARSE
    EXTRACT --> PARSE
    PARSE --> NORMALIZE
    NORMALIZE --> PDF_GEN
    NORMALIZE --> DOCX_GEN
    NORMALIZE --> MD_GEN
    NORMALIZE --> JSON_GEN
    PDF_GEN -->|"FileResponse"| UI
    DOCX_GEN -->|"FileResponse"| UI
    MD_GEN -->|"FileResponse"| UI
    JSON_GEN -->|"JSONResponse"| UI
    PARSE -.->|"llama a"| OLLAMA
    PARSE -.->|"llama a"| OPENROUTER
    PARSE -.->|"llama a"| DEEPSEEK
    PARSE -.->|"llama a"| NVIDIA

    style Frontend fill:#1a1a2e,stroke:#a41e2b,color:#eee
    style API fill:#16213e,stroke:#e94560,color:#eee
    style Pipeline fill:#0f3460,stroke:#a41e2b,color:#eee
    style Generators fill:#1a1a2e,stroke:#e94560,color:#eee
    style Providers fill:#16213e,stroke:#a41e2b,color:#eee
```

---

## 🚀 Instalación rápida

```bash
# Clonar
git clone https://github.com/PDasilva22/cv-transformer.git
cd cv-transformer

# Entorno virtual
python3 -m venv venv && source venv/bin/activate

# Dependencias
pip install -r backend/requirements.txt

# Iniciar
./start.sh
# → http://localhost:8009
```

### 🔑 Configurar providers (opcional)

```bash
# OpenRouter (gratis, recomendado)
export OPENROUTER_API_KEY="sk-or-v1-..."

# DeepSeek
export DEEPSEEK_API_KEY="sk-..."

# NVIDIA NIM (gratis)
export NVIDIA_API_KEY="nvapi-..."

# Ollama (local, sin API key)
ollama pull gemma4:9b    # recomendado
ollama pull llama3.2     # fallback ligero
```

> 💡 **Sin API keys, Ollama funciona 100% local y gratis.**

---

## 📡 API Endpoints

### 🔄 Transformación

| Endpoint | Método | Descripción |
|---|---|---|
| `/api/transform` | `POST` | Sube CV → devuelve documento Harvard |
| `/api/transform/stream` | `POST` | Igual pero con **SSE streaming** en tiempo real |
| `/api/transform/batch` | `POST` | Procesa **múltiples CVs** en lote |
| `/api/preview/{job_id}` | `GET` | Previsualiza CV generado (PDF) |

### ✏️ Creación y mejora

| Endpoint | Método | Descripción |
|---|---|---|
| `/api/build` | `POST` | Crea CV Harvard desde datos JSON |
| `/api/import/linkedin` | `POST` | Importa el ZIP o PDF de LinkedIn → datos JSON para `/api/build` |
| `/api/enhance` | `POST` | Analiza CV y sugiere **mejoras profesionales** |
| `/api/sample-preview` | `GET` | CV Harvard de ejemplo (`?format=pdf\|md\|json`) |

### 🔧 Utilidades

| Endpoint | Método | Descripción |
|---|---|---|
| `/api/health` | `GET` | Health check + métricas del sistema |
| `/api/providers` | `GET` | Lista providers con estado y modelos |
| `/api/parse-text` | `POST` | Debug: parsea texto sin archivo |
| `/api/analytics` | `GET` | Estadísticas de uso |
| `/api/share` | `POST` | Crea enlace temporal (TTL 1min–24h) |
| `/api/share/{token}` | `GET` | Descarga el CV compartido (404 al expirar) |

### 📋 Ejemplos rápidos

```bash
# Transformar PDF a Harvard
curl -X POST http://localhost:8009/api/transform \
  -F "file=@mi-cv.pdf" \
  -F "provider=ollama" \
  -F "output_format=pdf" \
  -o cv-harvard.pdf

# Mejorar CV existente
curl -X POST http://localhost:8009/api/enhance \
  -F "text=$(cat mi-cv.txt)" \
  -F "provider=openrouter"

# Ver ejemplo
curl "http://localhost:8009/api/sample-preview?format=pdf" -o ejemplo.pdf

# Crear desde cero
curl -X POST http://localhost:8009/api/build \
  -H "Content-Type: application/json" \
  -d '{"personal":{"nombre":"Ana Torres","email":"ana@email.com"},"experiencia":[...]}' \
  -o mi-cv.pdf
```

---

## 💼 Importar desde LinkedIn

La app no se conecta a LinkedIn ni pide tu cuenta: importa archivos que descargas tú.

| Archivo | Cómo conseguirlo | IA |
|---|---|---|
| **ZIP de tus datos** (recomendado) | Desde un ordenador: *Yo → Ajustes y privacidad → Privacidad de datos → Descargar tus datos*. Pide el archivo completo (la opción más amplia); LinkedIn te avisará por correo y puede tardar 24 horas. Si marcas solo *Perfil*, llegará sin experiencia, formación ni contacto ([ayuda](https://www.linkedin.com/help/linkedin/answer/a1339364)) | No |
| **PDF del perfil** | Desde un ordenador, en tu perfil: *Más* o *Recursos → Guardar en PDF*. LinkedIn solo lo ofrece con el perfil en inglés ([ayuda](https://www.linkedin.com/help/linkedin/answer/a541960)) | Sí |

Sube el archivo en la pestaña **LinkedIn**, revisa los datos y genera el CV. Por API:

```bash
curl -X POST http://localhost:8009/api/import/linkedin -F "file=@linkedin.zip"
# → {"origen": "zip", "cv": {...}, "avisos": [...]}   (envía "cv" a /api/build)
```

- Se importan perfil, puestos, formación, aptitudes, idiomas, certificaciones, proyectos, correo y teléfono. Dirección, fecha de nacimiento, mensajes y contactos no se leen o se descartan.
- La URL pública de tu perfil no viene en el ZIP; añádela en la revisión.
- Fechas y niveles de idioma se escriben en español, como los títulos del documento.
- El ZIP se lee en memoria y con límites: 50 MB en total y 5 MB por CSV descomprimido.
- **Por qué no hay botón «Conectar con LinkedIn»:** su [API abierta](https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/sign-in-with-linkedin-v2) solo da nombre, foto y correo, y sus [condiciones](https://www.linkedin.com/legal/user-agreement) prohíben el scraping.

---

## 📁 Estructura del proyecto

```
cv-transformer/
├── backend/
│   ├── main.py                  # FastAPI — endpoints REST, SSE streaming
│   ├── extractor.py             # PDF (PyMuPDF) + Markdown
│   ├── parser.py                # Prompt engineering + post-procesador
│   ├── linkedin_import.py       # Importador de LinkedIn (ZIP y PDF)
│   ├── sample_data.py           # CV de ejemplo (Elena García)
│   ├── requirements.txt         # Dependencias Python
│   ├── providers/
│   │   ├── ollama.py            # Ollama local — smart model selector
│   │   ├── openrouter.py        # OpenRouter — +200 modelos cloud
│   │   ├── deepseek.py          # DeepSeek API
│   │   └── nvidia.py            # NVIDIA NIM
│   └── generators/
│       ├── harvard_pdf.py       # WeasyPrint + CSS Harvard
│       ├── harvard_docx.py      # python-docx con estilos
│       └── harvard_md.py        # Markdown estructurado ATS-friendly
├── frontend/
│   ├── index.html               # SPA — 4 modos, drag & drop
│   ├── style.css                # Tema oscuro profesional
│   └── script.js                # Lógica de wizard, preview, diff
├── tests/
│   ├── test_api.py              # Tests de endpoints
│   ├── test_e2e.py              # End-to-end con CVs reales
│   ├── test_extractor.py        # Extracción PDF/MD
│   ├── test_parser.py           # Parser IA + normalización
│   ├── test_generators.py       # PDF/DOCX/MD/JSON
│   ├── test_providers.py        # Conexiones a providers
│   ├── test_linkedin_import.py  # Importador de LinkedIn
│   └── fixtures/                # CVs de prueba y CSV de LinkedIn (inventados)
├── start.sh                     # Script de arranque
├── pytest.ini                   # Configuración de tests
└── README.md                    # Este documento
```

---

## 🧪 Tests

```bash
# Todos los tests
pytest

# Sin tests lentos (que llaman a la IA)
pytest -m "not slow"

# Solo integración (requiere API keys)
pytest -m integration

# Con cobertura
pytest --cov=backend --cov-report=term-missing
```

```
✅ 153 tests pasando (y 20 omitidos si faltan Playwright o Tesseract)
```

---

## 🎯 Características técnicas

### 🧠 Prompt Engineering por provider
Cada provider recibe prompts optimizados para sus fortalezas. Ollama recibe reglas extra para 
evitar alucinaciones y duplicados. Los modelos cloud reciben instrucciones precisas para 
extracción estructurada.

### 🔍 Post-procesador inteligente
El parser incluye un normalizador que corrige salidas inconsistentes de los LLM:
- Convierte objetos `{idioma, nivel}` → strings `"Español (nativo)"`
- Deduplica campos de educación (`"Máster en DS en DS"` → `"Máster en DS"`)
- Normaliza habilidades compuestas (`"AWS (EKS, Lambda)"` → `["AWS", "EKS", "Lambda"]`)

### 🧠 Smart Model Selector (Ollama)
`get_best_ollama_model()` detecta automáticamente el mejor modelo disponible:
`gemma4 > qwen > llama > mistral`

### 📡 SSE Streaming
El endpoint `/api/transform/stream` emite eventos `progress` en tiempo real:
`extracting → analyzing → generating → complete`

### 📊 Diff Comparison
El frontend integra **diff2html** para comparar visualmente el CV original vs. el transformado 
en vista side-by-side.

### 📦 Batch Processing
Procesa múltiples CVs en una sola llamada con `/api/transform/batch`. Ideal para agencias de 
reclutamiento o migraciones masivas.

### 🎨 Interfaz profesional
- **Tema oscuro** con diseño premium (#0a0a0a, #1a1a1a, acento carmesí Harvard)
- **Drag & drop** de archivos PDF y Markdown
- **Wizard guiado** de 3 pasos para crear CV desde cero
- **Preview en vivo** del CV generado como PDF embebido
- **Accesibilidad** con ARIA labels y navegación por teclado
- **Totalmente responsive** — funciona en móvil, tablet y desktop

---

## 🐳 Docker (one-click)

```bash
docker compose up
# → http://localhost:8009
```

La imagen incluye las librerías Pango que WeasyPrint necesita. Para usar
Ollama del host, el compose ya apunta a `host.docker.internal`.

## 🗺️ Roadmap

- [x] Transformación PDF → Harvard (PDF, DOCX, MD, JSON)
- [x] Soporte Markdown input/output
- [x] Multi-provider IA (Ollama, OpenRouter, DeepSeek, NVIDIA)
- [x] SSE streaming en tiempo real
- [x] Batch processing (múltiples CVs)
- [x] Diff comparison (diff2html)
- [x] Wizard "Crear CV desde cero"
- [x] Modo "Mejorar CV existente"
- [x] Preview de ejemplo en la web
- [x] Post-procesador de normalización
- [x] Smart model selector
- [x] OCR para PDFs escaneados (Tesseract — fallback automático)
- [x] Más plantillas (Modern, Creative, Academic — `template=` en /api/build, lista en /api/templates)
- [x] Exportar a LaTeX (`format=tex` en /api/build)
- [x] Compartición con link temporal (`POST /api/share` → TTL 1min-24h, token opaco)
- [x] Docker deploy one-click (`docker compose up`)
- [x] Integración con LinkedIn (importar el ZIP de datos o el PDF del perfil)

---

## 🤝 Contribuir

¿Ideas, bugs, mejoras? ¡Bienvenidas!

```bash
# Fork → clonar → rama
git checkout -b feature/mi-mejora

# Tests
pytest

# Commit convencional
git commit -m "feat: añadida plantilla Moderna"

# PR a master
```

---

## 📄 Licencia

MIT © 2025 — Libre para uso personal y comercial.

---

<p align="center">
  <b>🧠 Potenciado por IA · Diseñado para humanos</b><br>
  <sub>Hecho con ❤️ y mucho ☕ desde Málaga para el mundo</sub>
</p>
