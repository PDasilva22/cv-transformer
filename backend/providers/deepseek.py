"""
Provider: DeepSeek API
Modelo recomendado: deepseek-chat (V3)
API Key desde: https://platform.deepseek.com/api_keys
"""
import os
import requests

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-chat"


def call_deepseek(system_prompt: str, user_prompt: str, model: str | None = None) -> str:
    """Llama a DeepSeek API para analizar el CV"""
    if not DEEPSEEK_API_KEY:
        raise RuntimeError(
            "DEEPSEEK_API_KEY no configurada. Configúrala con:\n"
            "  export DEEPSEEK_API_KEY=sk-..."
        )

    url = f"{DEEPSEEK_BASE}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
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
        raise RuntimeError(f"Error de DeepSeek API ({e.response.status_code}): {e.response.text}")
    except Exception as e:
        raise RuntimeError(f"Error al llamar a DeepSeek: {e}")
