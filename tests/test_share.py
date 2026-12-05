"""Tests de los enlaces temporales de compartir."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from share import ShareStore


class TestShareStore:
    def test_create_and_resolve(self, tmp_path):
        s = ShareStore()
        f = tmp_path / "cv.pdf"
        f.write_bytes(b"%PDF-fake")
        token, expires = s.create(str(f), "cv.pdf", ttl_minutes=60)
        assert token and expires > time.time()
        share = s.resolve(token)
        assert share is not None
        assert share.path == str(f)
        assert share.filename == "cv.pdf"

    def test_expiration(self, tmp_path):
        s = ShareStore()
        f = tmp_path / "cv.pdf"
        f.write_bytes(b"x")
        token, _ = s.create(str(f), "cv.pdf", ttl_minutes=1)
        # forzar expiración
        s._shares[token].expires_at = time.time() - 1
        assert s.resolve(token) is None

    def test_ttl_clamped(self, tmp_path):
        """TTL fuera de rango se recorta: 1 min mínimo, 24h máximo."""
        s = ShareStore()
        f = tmp_path / "x"
        f.write_bytes(b"x")
        token, _ = s.create(str(f), "x", ttl_minutes=0)
        assert s._shares[token].expires_at - time.time() <= 60 + 2
        token2, _ = s.create(str(f), "x", ttl_minutes=10**9)
        assert s._shares[token2].expires_at - time.time() <= 24 * 3600 + 2

    def test_unknown_token(self):
        assert ShareStore().resolve("no-existe") is None

    def test_purge_removes_expired(self, tmp_path):
        s = ShareStore()
        f = tmp_path / "x"
        f.write_bytes(b"x")
        t1, _ = s.create(str(f), "x", ttl_minutes=60)
        t2, _ = s.create(str(f), "x", ttl_minutes=60)
        s._shares[t1].expires_at = time.time() - 10
        s.resolve(t2)  # dispara el purge
        assert t1 not in s._shares and t2 in s._shares

    def test_tokens_are_opaque_and_unique(self, tmp_path):
        s = ShareStore()
        f = tmp_path / "x"
        f.write_bytes(b"x")
        toks = {s.create(str(f), "x")[0] for _ in range(50)}
        assert len(toks) == 50
        assert all(len(t) >= 24 for t in toks)
