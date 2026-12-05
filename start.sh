#!/bin/bash
# CV Transformer — Start Script
cd "$(dirname "$0")/backend"
source ../venv/bin/activate 2>/dev/null || true
echo "🚀 Iniciando CV Transformer en puerto 8009..."
python3 -m uvicorn main:app --host 127.0.0.1 --port 8009 --reload
