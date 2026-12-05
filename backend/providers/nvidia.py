"""
Provider: NVIDIA NIM API
Modelos gratuitos: nvidia/llama-3.1-nemotron-70b-instruct, mistralai/mistral-large
API Key desde: https://build.nvidia.com/explore/discover
"""
import os
import requests

NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY", "")
NVIDIA_BASE = "https://integrate.api.nvidia.com/v1"
DEFAULT_MODEL = "nvidia/llama-3.1-nemotron-70b-instruct"


def call_nvidia(system_prompt: str, user_prompt: str, model: str | None = None) -> str:
    """Llama a NVIDIA NIM API para analizar el CV"""
    if not NVIDIA_API_KEY:
        raise RuntimeError(
            "NVIDIA_API_KEY no configurada. Consíguela gratis en:\n"
            "  https://build.nvidia.com/explore/discover\n"
            "  export NVIDIA_API_KEY=nvapi-..."
        )

    url = f"{NVIDIA_BASE}/chat/completions"
    headers = {
        "Authorization": f"Bearer {NVIDIA_API_KEY}",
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
        raise RuntimeError(f"Error de NVIDIA API ({e.response.status_code}): {e.response.text}")
    except Exception as e:
        raise RuntimeError(f"Error al llamar a NVIDIA: {e}")
