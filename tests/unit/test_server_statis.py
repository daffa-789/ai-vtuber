"""Server statis harus menyajikan aset Live2D dengan nama berkas non-ASCII."""

from __future__ import annotations

import socket
import threading
from http.server import ThreadingHTTPServer

import httpx
import pytest

from huohuo.ui.server_statis import StaticAndAssetHandler


@pytest.fixture(scope="module")
def alamat() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = ThreadingHTTPServer(("127.0.0.1", port), StaticAndAssetHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{port}"
    server.shutdown()


def test_model3_jane_doe_tertis(alamat: str) -> None:
    r = httpx.get(f"{alamat}/api/model3.json", timeout=10)
    assert r.status_code == 200
    assert "生气" in r.text
    assert "Scene1" in r.text


def test_berkas_beraksara_mandarin_tidak_404(alamat: str) -> None:
    # Browser mengirim 简.moc3 sebagai %E7%AE%80.moc3; handler wajib unquote.
    r = httpx.get(f"{alamat}/api/%E7%AE%80.moc3", timeout=15)
    assert r.status_code == 200
    assert r.content[:4] == b"MOC3"


def test_tekstur_di_folder_beraksara_mandarin(alamat: str) -> None:
    r = httpx.get(f"{alamat}/api/%E7%AE%80.8192/texture_00.png", timeout=30)
    assert r.status_code == 200
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
