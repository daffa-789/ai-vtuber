"""Test kontrak aman RVCAdapter.

Adapter ini boleh MENYALAKAN proses layanan RVC, jadi risiko terbesarnya adalah
membuat aplikasi menggantung atau crash. Yang diuji di sini adalah kontrak
penahanannya, bukan kualitas suaranya. Tidak ada proses nyata atau jaringan
yang disentuh.

Kontrak sejak commit 530314e ("tunggu RVC HuoHuo sebelum tampilkan chat"):
- RVC sengaja dinonaktifkan -> audio asli dipakai apa adanya.
- RVC aktif tetapi layanan gagal/mati -> ``None``, artinya balasan DITAHAN
  supaya teks tidak tampil lebih dulu daripada suaranya.
"""

from pathlib import Path

import pytest

from huohuo.adapters import rvc_adapter
from huohuo.adapters.rvc_adapter import RVCAdapter


class Cfg:
    """Stub AppConfig; adapter hanya membaca atribut, tidak menulis."""

    def __init__(self, **over):
        self.rvc_aktif = over.get("rvc_aktif", True)
        self.rvc_service_url = "http://127.0.0.1:1/"  # port mustahil -> selalu mati
        self.rvc_timeout_detik = 2
        self.rvc_auto_mulai = over.get("rvc_auto_mulai", True)
        self.rvc_siap_detik = over.get("rvc_siap_detik", 3)
        self.rvc_python = Path(over.get("rvc_python", "tidak-ada/python.exe"))
        self.rvc_skrip = Path("rvc/rvc_service.py")


MASUKAN = b"wav-asli-piper"
WAV_HUOHUO = b"RIFF" + b"\x00" * 8  # cukup untuk lolos pemeriksaan header


def test_rvc_nonaktif_mengembalikan_audio_asli_tanpa_http(monkeypatch):
    def dilarang(*a, **k):
        raise AssertionError("tidak boleh menyentuh HTTP saat RVC nonaktif")

    monkeypatch.setattr(rvc_adapter.httpx, "Client", dilarang)
    assert RVCAdapter(Cfg(rvc_aktif=False)).convert(MASUKAN) == MASUKAN


def test_audio_kosong_tidak_dikonversi():
    """Tidak ada audio masuk -> tidak ada audio keluar (bukan string kosong)."""
    assert RVCAdapter(Cfg()).convert(b"") is None


def test_layanan_mati_dan_auto_mulai_off_tanpa_mencoba_spawn(monkeypatch):
    dipanggil = {"spawn": 0}

    def pseudo_popen(*a, **k):
        dipanggil["spawn"] += 1
        raise AssertionError("tidak boleh menyalakan proses saat AUTO_MULAI=tidak")

    monkeypatch.setattr(rvc_adapter.subprocess, "Popen", pseudo_popen)
    ad = RVCAdapter(Cfg(rvc_auto_mulai=False))
    assert ad.convert(MASUKAN) is None
    assert dipanggil["spawn"] == 0


def test_rvc_env_tidak_ada_menyerah_cepat_tanpa_menggantung(monkeypatch):
    """Python rvc-env tidak ditemukan -> harus langsung menyerah, bukan menunggu."""
    monkeypatch.setattr(
        rvc_adapter.subprocess, "Popen",
        lambda *a, **k: pytest.fail("tidak boleh spawn kalau python tidak ada"),
    )
    ad = RVCAdapter(Cfg(rvc_auto_mulai=True, rvc_python="tidak-ada/python.exe"))
    assert ad.convert(MASUKAN) is None


def test_spawn_gagal_ditangkap_dan_menahan_balasan(monkeypatch, tmp_path):
    """Python & skrip ADA, tapi Popen gagal -> harus None, bukan raise."""
    python_palsu = tmp_path / "python.exe"
    python_palsu.write_bytes(b"")
    skrip = tmp_path / "rvc_service.py"
    skrip.parent.mkdir(parents=True, exist_ok=True)
    skrip.write_text("", encoding="utf-8")

    def gagal(*a, **k):
        raise OSError("akses ditolak")

    monkeypatch.setattr(rvc_adapter.subprocess, "Popen", gagal)
    ad = RVCAdapter(Cfg(rvc_siap_detik=2))
    ad.cfg.rvc_python = python_palsu
    ad.cfg.rvc_skrip = skrip
    assert ad.convert(MASUKAN) is None


def test_konversi_berhasil_memakai_hasil_layanan(monkeypatch):
    """Sukses -> byte dari layanan dipakai, dan diarsipkan ke folder rvc."""
    diarsipkan = {}

    def simpan_palsu(akar, tahap, data, label=None):
        diarsipkan.update(akar=akar, tahap=tahap, data=data, label=label)
        return None

    class Respons:
        status_code = 200
        content = WAV_HUOHUO

    class Klien:
        def __init__(self, *a, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get(self, url):
            return Respons()

        def post(self, url, content=None, headers=None):
            return Respons()

    monkeypatch.setattr(rvc_adapter.httpx, "Client", Klien)
    monkeypatch.setattr(rvc_adapter, "simpan_wav", simpan_palsu)
    hasil = RVCAdapter(Cfg()).convert_with_emotion(MASUKAN, "gugup")
    assert hasil == WAV_HUOHUO
    assert hasil != MASUKAN
    assert diarsipkan["tahap"] == "rvc"
    assert diarsipkan["label"] == "gugup"
    assert diarsipkan["data"] == WAV_HUOHUO


def test_gagal_post_menahan_balasan(monkeypatch):
    """RVC aktif tapi POST gagal -> None (balasan ditahan, bukan audio asli)."""
    class Klien:
        def __init__(self, *a, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get(self, url):
            raise ConnectionError("layanan mati")

        def post(self, url, content=None, headers=None):
            raise ConnectionError("layanan mati di tengah jalan")

    monkeypatch.setattr(rvc_adapter.httpx, "Client", Klien)
    monkeypatch.setattr(rvc_adapter.subprocess, "Popen",
                        lambda *a, **k: pytest.fail("tidak boleh spawn di test ini"))
    ad = RVCAdapter(Cfg(rvc_auto_mulai=False))
    assert ad.convert(MASUKAN) is None
