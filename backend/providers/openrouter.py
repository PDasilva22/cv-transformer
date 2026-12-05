"""
Provider: OpenRouter
Acceso a 200+ modelos: GPT-4o, Claude, Gemini, Llama, Mistral...
API Key desde: https://openrouter.ai/keys
"""
import os
import requests

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OPENROUTER_BASE = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "google/gemini-2.5-flash-lite"  # Gratuito, rápido, bueno


def call_openrouter(system_prompt: str, user_prompt: str, model: str | None = None) -> str:
    """Llama a OpenRouter API para analizar el CV"""
    if not OPENROUTER_API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY no configurada. Configúrala con:\n"
            "  export OPENROUTER_API_KEY=sk-or-v1-..."
        )

    url = f"{OPENROUTER_BASE}/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8009",
        "X-Title": "CV Transformer",
    }
    payload = {
        "model": model or DEFAULT_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.1,
        "max_tokens": 4096,
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"Error de OpenRouter ({e.response.status_code}): {e.response.text}")
    except Exception as e:
        raise RuntimeError(f"Error al llamar a OpenRouter: {e}")
