"""Bandingkan dua WAV hasil konversi suara tanpa dependensi tambahan.

Metrik sengaja sederhana dan deterministik:
  - durasi & RMS rata-rata (apakah levelnya wajar)
  - centroid spektral rata-rata (kecerahan timbre)
  - kemiripan amplop spektral (cosine dari rata-rata log-magnitudo)

Dipakai untuk uji A/B RVC lama (fairseq) vs RVC baru (transformers).

Pemakaian:
    python scripts/spike_urvc/bandingkan_suara.py lama.wav baru.wav
"""

from __future__ import annotations

import sys
import wave

import numpy as np


def baca_wav(jalur: str) -> tuple[np.ndarray, int]:
    with wave.open(jalur, "rb") as f:
        kanal = f.getnchannels()
        lebar = f.getsampwidth()
        laju = f.getframerate()
        mentah = f.readframes(f.getnframes())
    if lebar != 2:
        raise SystemExit(f"{jalur}: hanya mendukung PCM 16-bit (lebar={lebar})")
    data = np.frombuffer(mentah, dtype="<i2").astype(np.float32) / 32768.0
    if kanal > 1:
        data = data.reshape(-1, kanal).mean(axis=1)
    return data, laju


def ke_16k(data: np.ndarray, laju: int) -> np.ndarray:
    if laju == 16000:
        return data
    n = int(round(len(data) * 16000 / laju))
    return np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data)


def spektrogram(data: np.ndarray, ukuran: int = 400, langkah: int = 160) -> np.ndarray:
    if len(data) < ukuran:
        data = np.pad(data, (0, ukuran - len(data)))
    jendela = np.hanning(ukuran).astype(np.float32)
    bingkai = [
        np.abs(np.fft.rfft(data[i : i + ukuran] * jendela))
        for i in range(0, len(data) - ukuran, langkah)
    ]
    return np.array(bingkai, dtype=np.float32)


def ringkas(jalur: str) -> dict:
    data, laju = baca_wav(jalur)
    data = ke_16k(data, laju)
    spec = spektrogram(data)
    logspec = np.log1p(spec)
    amplop = logspec.mean(axis=0)
    frekuensi = np.fft.rfftfreq(400, 1 / 16000)
    centroid = float((spec.mean(axis=0) * frekuensi).sum() / max(spec.mean(axis=0).sum(), 1e-9))
    return {
        "jalur": jalur,
        "durasi": len(data) / 16000,
        "rms": float(np.sqrt(np.mean(data**2))),
        "puncak": float(np.max(np.abs(data))),
        "centroid_hz": centroid,
        "amplop": amplop,
    }


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    n = min(len(a), len(b))
    a, b = a[:n], b[:n]
    return float(a @ b / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-9))


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    a, b = ringkas(sys.argv[1]), ringkas(sys.argv[2])
    for label, r in (("LAMA", a), ("BARU", b)):
        print(
            f"{label:5s} {r['jalur']}\n"
            f"      durasi {r['durasi']:.2f} dtk | RMS {r['rms']:.4f} | "
            f"puncak {r['puncak']:.3f} | centroid {r['centroid_hz']:.0f} Hz"
        )
    print(f"\nkemiripan amplop spektral (cosine): {cosine(a['amplop'], b['amplop']):.4f}")
    print(f"selisih centroid: {abs(a['centroid_hz'] - b['centroid_hz']):.0f} Hz")
    print(f"selisih durasi : {abs(a['durasi'] - b['durasi']):.2f} dtk")


if __name__ == "__main__":
    main()
