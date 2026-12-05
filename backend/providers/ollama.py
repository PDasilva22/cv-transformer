"""
Provider: Ollama (local)
Smart model selection: gemma > qwen > llama > mistral > any
Modelos recomendados: gemma4, qwen3.5, llama3.2, mistral
"""
import os
import json
import requests

OLLAMA_BASE = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
DEFAULT_MODEL = "gemma4:e4b"  # Best default

# Ranking de preferencia de modelos (mejor primero)
MODEL_PREFERENCE = [
    "gemma4", "gemma3", "gemma",
    "qwen3", "qwen2.5", "qwen",
    "llama3.3", "llama3.2", "llama3.1", "llama3",
    "mistral", "mixtral",
    "phi4", "phi3",
]


def _smart_select_model() -> str:
    """Detecta el mejor modelo disponible en Ollama"""
    available = list_ollama_models()
    if not available:
        return DEFAULT_MODEL

    # Buscar el modelo con mayor preferencia que esté disponible
    for preferred in MODEL_PREFERENCE:
        for model in available:
            if model.startswith(preferred) or preferred in model:
                return model

    # Fallback: devolver el primero disponible
    return available[0] if available else DEFAULT_MODEL


def call_ollama(system_prompt: str, user_prompt: str, model: str | None = None) -> str:
    """Llama a Ollama local para analizar el CV"""
    if model is None:
        model = _smart_select_model()

    url = f"{OLLAMA_BASE}/api/chat"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "options": {
            "temperature": 0.1,
            "num_predict": 4096,
        },
    }

    try:
        resp = requests.post(url, json=payload, timeout=180)
        resp.raise_for_status()
        data = resp.json()
        return data.get("message", {}).get("content", "")
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "No se pudo conectar a Ollama. Asegúrate de que esté corriendo:\n"
            "  ollama serve\n"
            f"  ollama pull {model}"
        )
    except Exception as e:
        raise RuntimeError(f"Error al llamar a Ollama ({model}): {e}")


def list_ollama_models() -> list[str]:
    """Lista modelos disponibles en Ollama"""
    try:
        resp = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=10)
        models = resp.json().get("models", [])
        return [m["name"] for m in models]
    except Exception:
        return []
