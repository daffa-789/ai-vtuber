"""Spike: konversi WAV yang sama memakai ultimate-rvc (transformers, tanpa fairseq).

Pembanding untuk hasil RVC lama (rvc_python + fairseq, Python 3.10).
Semua parameter disamakan dengan .env proyek:
    transpose -2 | indeks 0.6 | proteksi 0.6 | campur RMS 0.8 | f0 rmvpe

Status 2 Des 2026: spike dihentikan saat mengunduh ContentVec dari HuggingFace.
Belum ada hasil A/B. Jalankan lagi di mesin dengan RAM lebih besar:

    uv venv .spike-urvc --python 3.12
    uv pip install --python .spike-urvc/Scripts/python.exe ultimate-rvc torch torchaudio
    mkdir -p tmp-ukur/urvc-models/rvc/predictors
    cp rvc-env/Lib/site-packages/rvc_python/base_model/rmvpe.pt tmp-ukur/urvc-models/rvc/predictors/
    .spike-urvc/Scripts/python.exe scripts/spike_urvc/uji_urvc.py

Model HuoHuo (.pth/.index) dibaca langsung dari assets/rvc/HuoHuo/.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

AKAR = Path(__file__).resolve().parents[2]
os.environ.setdefault("URVC_MODELS_DIR", str(AKAR / "tmp-ukur" / "urvc-models"))
os.environ.setdefault("URVC_NO_LOGGING", "0")

from ultimate_rvc.rvc.infer.infer import VoiceConverter  # noqa: E402

MASUKAN = AKAR / "outputs/audio/raw/20261201_204755_829798_netral_bf7cf399.wav"
KELUARAN = AKAR / "tmp-ukur/uji-urvc-1des.wav"
MODEL = AKAR / "assets/rvc/HuoHuo/HuoHuo.pth"
INDEKS = AKAR / "assets/rvc/HuoHuo/added_IVF273_Flat_nprobe_1_HuoHuo_v2.index"


def main() -> None:
    if not MASUKAN.is_file():
        raise SystemExit(f"masukan tidak ada: {MASUKAN}")

    vc = VoiceConverter()
    mulai = time.time()
    vc.convert_audio(
        audio_input_path=str(MASUKAN),
        audio_output_path=str(KELUARAN),
        model_path=str(MODEL),
        index_path=str(INDEKS),
        pitch=-2,
        f0_method="rmvpe",
        index_rate=0.6,
        volume_envelope=0.8,
        protect=0.6,
        embedder_model="contentvec",
    )
    lama = time.time() - mulai
    if not KELUARAN.is_file():
        raise SystemExit("konversi selesai tetapi berkas keluaran tidak ada")
    print(f"OK  {KELUARAN.name}  {KELUARAN.stat().st_size} bita  dalam {lama:.1f} dtk")


if __name__ == "__main__":
    sys.exit(main())
