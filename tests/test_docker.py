"""
Comprueba que la app se importa con el directorio y el módulo del Dockerfile
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

RAIZ = Path(__file__).resolve().parent.parent


def _arranque_dockerfile():
    """Devuelve (directorio local equivalente al último WORKDIR, "modulo:app" del CMD)."""
    texto = (RAIZ / "Dockerfile").read_text(encoding="utf-8")
    workdir = re.findall(r"^WORKDIR\s+(\S+)", texto, re.M)[-1]
    cmd = json.loads(re.findall(r"^CMD\s+(\[.*\])", texto, re.M)[-1])
    # La imagen copia backend/ y frontend/ dentro de /app
    directorio = RAIZ / PurePosixPath(workdir).relative_to("/app")
    return directorio, cmd[cmd.index("uvicorn") + 1]


def test_app_se_importa_como_en_el_dockerfile():
    directorio, destino = _arranque_dockerfile()
    # Proceso aparte: conftest ya añade backend/ al path y ocultaría el fallo
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    codigo = (
        "import sys; from uvicorn.importer import import_from_string; "
        "app = import_from_string(sys.argv[1]); "
        "assert any(getattr(r, 'name', None) == 'static' for r in app.routes)"
    )
    res = subprocess.run(
        [sys.executable, "-c", codigo, destino],
        cwd=directorio, env=env, capture_output=True, text=True, timeout=60,
    )
    assert res.returncode == 0, res.stderr
