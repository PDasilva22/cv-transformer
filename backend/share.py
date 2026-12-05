"""Enlaces temporales para compartir CVs generados.

Un enlace = token opaco + TTL. El archivo se sirve mientras no
expire; después, 404. Sin persistencia: reiniciar el servidor
invalida todos los enlaces (conservador por diseño).
"""
from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, field


@dataclass
class _Share:
    path: str
    expires_at: float
    filename: str


class ShareStore:
    """Registro en memoria de enlaces temporales."""

    def __init__(self):
        self._shares: dict[str, _Share] = {}

    def _purge(self) -> None:
        now = time.time()
        expired = [t for t, s in self._shares.items() if s.expires_at <= now]
        for t in expired:
            del self._shares[t]

    def create(self, path: str, filename: str,
               ttl_minutes: int = 60) -> tuple[str, float]:
        """Crea un enlace. Retorna (token, expires_at_epoch)."""
        self._purge()
        ttl = max(1, min(int(ttl_minutes), 24 * 60))  # 1 min .. 24 h
        token = secrets.token_urlsafe(24)
        expires = time.time() + ttl * 60
        self._shares[token] = _Share(path=str(path), expires_at=expires,
                                     filename=filename)
        return token, expires

    def resolve(self, token: str) -> _Share | None:
        """Token válido y no expirado -> info del archivo; si no, None."""
        self._purge()
        share = self._shares.get(token)
        if share is None or share.expires_at <= time.time():
            return None
        return share


SHARES = ShareStore()
