# CV Transformer — one-click deploy
# Build:  docker build -t cv-transformer .
# Run:    docker run -p 8009:8009 cv-transformer
#         (o simplemente: docker compose up)
FROM python:3.12-slim

# WeasyPrint necesita las librerías Pango del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 libpangoft2-1.0-0 \
    tesseract-ocr tesseract-ocr-eng tesseract-ocr-spa \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/ backend/
COPY frontend/ frontend/

# Ollama del host (opcional): usa host.docker.internal
ENV OLLAMA_BASE_URL=http://host.docker.internal:11434

EXPOSE 8009

# Los módulos del backend se importan sin prefijo: se arranca desde su directorio, como start.sh
WORKDIR /app/backend
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8009"]
