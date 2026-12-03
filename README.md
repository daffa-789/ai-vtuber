# Jane Doe // AI Vtuber Desktop Companion (Pure Python)

Teman desktop berbasis avatar Live2D **Jane Doe (Zenless Zone Zero)** yang bicara
Bahasa Indonesia, mengingat Master, dan bereaksi terhadap sentuhan serta suara.
Nama package/folder `huohuo` dan `HuoHuo` pada berkas RVC sengaja dipertahankan
supaya jalur internal tidak berubah — itu bukan lagi nama karakter.

---

## 🚀 Cara Menjalankan

Aplikasi ini **bukan** program tunggal. Ia klien dari dua proses lain yang harus
hidup lebih dulu, jadi urutannya penting:

| # | Perintah | Menyediakan | Alamat |
|---|---|---|---|
| 1 | `.\start_llm.bat` | otak LLM (`llama-server`) | `127.0.0.1:8080` |
| 2 | *(opsional)* `.\start_rvc.bat` | timbre suara HuoHuo (RVC) | `127.0.0.1:8081` |
| 3 | `python main.py` | jendela avatar | `127.0.0.1:8990` |

Dependensi aplikasi sekarang terpasang di **Python global** (3.12 di PATH), jadi
`python main.py` langsung jalan tanpa mengaktifkan venv. `.venv` masih ada dan tetap
dipakai CI; kalau ingin terisolasi, ganti langkah 3 dengan
`.\.venv\Scripts\python.exe main.py`.

**Penting:** langkah 2 memakai `rvc-env` (Python 3.10 + fairseq), bukan Python global.
Kalau `rvc-env\Scripts\python.exe` error "uv trampoline failed to spawn", artinya
Python 3.10 dasar hilang — pulihkan dengan `uv python install 3.10`, tanpa perlu
memasang ulang torch.

Tanpa langkah 1 balasan jatuh ke mode fallback. Langkah 2 tidak wajib: aplikasi
menyalakan layanan RVC sendiri saat pertama kali butuh (`VTUBER_RVC_AUTO_MULAI`),
dan layanan itu berhenti sendiri saat menganggur supaya RAM lepas. Menjalankan
`start_rvc.bat` tetap berguna kalau ingin suaranya siap seketika.

### Setup TTS offline (sekali saja)

Pasang dependensi proyek lalu unduh model Supertonic 3 sekitar 415 MB. Setelah
unduhan pertama selesai, sintesis berjalan sepenuhnya lokal tanpa Gemini,
kuota TTS, atau koneksi internet.

```powershell
uv pip install --python .\.venv\Scripts\python.exe -e .
.\.venv\Scripts\python.exe scripts\download_supertonic3.py
```

Jika model belum tersedia, aplikasi otomatis mencoba Piper sebagai cadangan.

Mode lain:

```powershell
.\.venv\Scripts\python.exe main.py --cli          # obrolan di terminal, tanpa jendela
.\.venv\Scripts\python.exe main.py --test-voice   # uji TTS -> RVC -> speaker
.\.venv\Scripts\python.exe main.py --voice-in     # jawab satu ujaran dari mikrofon
.\.venv\Scripts\python.exe main.py --voice-loop   # terus mendengarkan mikrofon
```

Konfigurasi: salin `.env.example` menjadi `.env` lalu sesuaikan. Hanya kunci
yang tercantum di `.env.example` yang dibaca kode. **Setelah mengubah `.env`,
restart `start_rvc.bat`** — layanan RVC memuatnya sekali saat start.

## 🧪 Pengujian

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

Catatan historis sebelum penghapusan Gemini TTS: 194 lulus, 1 skip. Angka itu
bukan hasil verifikasi versi saat ini. CI menjalankan unit + e2e di
`windows-latest` memakai Microsoft Edge bawaan runner (`channel="msedge"`).

## ⚙️ Batasan perangkat ini (penting sebelum menyentuh performa)

Mesin pengembangan adalah laptop **16 GB RAM dengan Intel Iris Xe — tidak ada
VRAM diskrit**. Konsekuensinya, dan ini sering salah dipahami:

- Build llama.cpp yang terpasang (`tools/llama.cpp`, dari
  `llama-b11822-bin-win-cpu-x64.zip`) adalah **build CPU**: tidak ada
  `ggml-vulkan.dll`, jadi `-ngl 0` pada `start_llm.bat` bukan kelalaian.
- "Memaksimalkan VRAM" tidak tersedia sebagai tuas. Memori GPU di sini adalah
  RAM bersama yang sama; menaruh bobot model di iGPU tidak menambah memori,
  hanya memindahkan komputasi.
- Anggaran nyata: `llama-server` ~4,5 GB + model RVC ~2,4 GB + jendela
  WebView2. Itu sudah melewati sisa RAM kalau browser tetap terbuka, dan
  gejalanya bukan crash, melainkan **paging** — token/detik turun ke ~2,5 dan
  proses bisa kena OOM tanpa pesan.
- Karena itu layanan RVC **mengundurkan diri** setelah menganggur
  (`VTUBER_RVC_IDLE_HAPUS`, bawaan 180 dtk) dan dihidupkan lagi oleh adapter saat
  dibutuhkan. Melepas model dari dalam proses bukan solusinya — itu sudah dicoba
  dan terbukti hanya mengembalikan 0,06 GB; hanya proses yang mati mengembalikan
  seluruh ~2,5 GB.

### Offload GPU (Vulkan) sudah diuji dan KALAH — jangan diulang

Diukur 26 Okt memakai build resmi versi SAMA (`llama-b11822-bin-win-vulkan-x64`)
dengan `-ngl 99`, dibandingkan build CPU pada model, prompt persona asli
(814 token), dan kondisi mesin yang sama:

| metrik | CPU `-ngl 0` | Vulkan `-ngl 99` |
|---|---|---|
| gen tok/s | **5,2 / 4,5 / 5,6** | 4,4 / 3,7 / 4,3 |
| balasan utuh | **31,6 / 17,1 / 12,6 dtk** | 36,2 / 23,7 / 19,6 dtk |
| prompt eval dingin | 35,0 tok/s | **45,1 tok/s** |
| RAM private terkomit | **2.622 MB** | 4.262 MB (+1,6 GB) |

Decode — bagian yang menentukan rasa cepat saat mengobrol — justru melambat
sekitar 20 %, dan bobot di iGPU menambah **1,6 GB memori terkomit** karena
memori Vulkan dipinjam dari 16 GB yang sama. Prefill memang 29 % lebih cepat,
tapi itu hampir tidak pernah terbayar: dengan `keep_alive=-1` sistem prompt
sudah ter-cache (796 dari 814 token), jadi prompt eval berikutnya nyaris gratis.

Kesimpulan: `-ngl 0` pada build CPU adalah konfigurasi terbaik untuk perangkat
ini, dan itu sudah jadi bawaan `start_llm.bat`. Kalau nanti ada versi llama.cpp
yang mau dicoba ulang, tinggal unduh
`llama-b<versi>-bin-win-vulkan-x64.zip` ke `tools\`, lalu
`set VTUBER_LLAMA_DIR=...\tools\llama.cpp-vulkan` — launcher sudah mendukungnya.

## 📂 Struktur

```text
E:\AI Vtuber Project\
  ├── assets/                # Live2D, model TTS, checkpoint RVC (sebagian gitignored)
  ├── model/                 # GGUF untuk llama-server (Qwen3.5-4B, gitignored)
  ├── tools/                 # Skrip diagnostik (gitignored, kecuali yang dilacak)
  ├── rvc/                   # Layanan konversi suara (jalan di rvc-env, BUKAN .venv)
  │     ├── rvc_service.py   # HTTP :8081, muat/bongkar model, koreksi nada
  │     └── indeks_brute.py  # pencarian tetangga terdekat pengganti faiss
  ├── scripts/               # Unduh model Supertonic 3
  ├── huohuo/                # Modul Python HuoHuo
  │     ├── core/            # Parser emosi, normalisasi teks, persona, kizuna
  │     ├── profil_suara.py  # SATU sumber kebenaran default parameter suara
  │     ├── adapters/        # Implementasi port: llama, Supertonic, Piper, RVC, STT, UI
  │     ├── application/     # Use cases (process_interaction, synthesize_voice, ...)
  │     ├── domain/          # Entitas, port, dan service murni
  │     ├── infrastructure/  # Container dependency injection
  │     └── ui/              # Jendela pywebview + server statis + posisi jendela
  ├── silver_wolf_memory/    # Memori karakter (nama folder warisan, isinya HuoHuo)
  ├── tests/                 # unit/ dan e2e/ (Playwright)
  ├── .env.example           # Daftar kunci yang benar-benar dibaca kode
  ├── main.py                # Titik masuk
  └── pyproject.toml         # Konfigurasi paket Python
```

Konversi RVC berjalan sebagai layanan HTTP terpisah di `rvc/`, karena
`rvc-python` membutuhkan Python 3.10 + fairseq yang tidak bisa berdampingan
dengan dependensi aplikasi utama. Sintesis TTS tetap lokal di adapter aplikasi.

## 🔊 Rantai suara

```
teks balasan -> Supertonic 3 offline -> outputs/audio/raw/*.wav -> RVC HuoHuo
             -> outputs/audio/rvc/*.wav -> tampilkan balon + putar suara
```

- Supertonic 3 mendukung Bahasa Indonesia dan berjalan lokal melalui ONNX. Model
  preset F2 dipakai sebagai sumber sebelum RVC membentuk timbre HuoHuo. Emosi
  malu/gugup/takut memakai napas dan tempo lebih lambat; sedih/lelah memakai
  sigh dan tempo lambat; emosi lain mengatur tempo secara terpisah.
- Piper `id_ID-news_tts-medium` tetap tersedia sebagai fallback offline jika
  model Supertonic atau dependensinya tidak ada.
- WAV sumber dan hasil RVC disimpan terpisah di `outputs/audio/raw/` dan
  `outputs/audio/rvc/`. Jika RVC aktif tetapi gagal, balasan ditahan; UI baru
  menampilkan teks setelah WAV hasil konversi siap.
- Supertonic mendukung tag ekspresi sederhana, tetapi belum memberi kontrol
  akting bebas untuk Bahasa Indonesia. Gagap, elipsis, persona HuoHuo, dan tag
  emosi dari LLM ikut membentuk cara bicara; RVC mengubah timbre dan pitch.
- Proyek resmi Supertonic diarsipkan; versi SDK dan snapshot model dipin supaya
  instalasi konsisten. Berkas model tidak masuk GitHub.
- Layanan RVC memakai empat thread CPU secara bawaan agar laptop Iris Xe tetap
  responsif; atur `VTUBER_RVC_CPU_THREADS` bila perangkat berbeda. Pengukuran
  proyek menunjukkan offload ke GPU terintegrasi lebih lambat, jadi jalur CPU
  tetap dipakai.

### Catatan migrasi RVC tanpa fairseq (untuk mesin berikutnya)

`HuoHuo.pth` (checkpoint RVC v2) dan `*.index` (FAISS IVF-Flat) adalah format
publik dan bisa dibaca library modern. Satu-satunya fosil adalah `hubert_base.pt`
yang butuh fairseq, sehingga `rvc-env` Python 3.10 tetap dipertahankan sekarang.
Jalur pengganti yang sudah diteliti: `ultimate-rvc` 0.6 (Python 3.12–3.13,
`transformers` + `faiss-cpu`, tanpa fairseq). Spike A/B dihentikan karena mesin
saat ini kehabisan RAM saat mengunduh ContentVec; belum ada kesimpulan soal
kesamaan timbre. Skripnya disimpan di `scripts/spike_urvc/` — jalankan di mesin
yang lebih besar sebelum memutuskan pindah. Jangan hapus `rvc-env` sebelum uji
A/B selesai.

### Arahan Master (3 Des 2026): migrasi ke `ultimate-rvc`

Master memutuskan target jangka panjangnya **migrasi ke `ultimate-rvc`**, bukan
mempertahankan fairseq, karena fairseq sudah tidak aktif dan mesin berikutnya
diperkirakan baru dibeli beberapa tahun lagi. Fakta yang sudah diverifikasi:

- Repo `https://github.com/JackismyShephard/ultimate-rvc` — MIT, tidak
  diarsipkan, ~350 star, commit terakhir Okt 2026; paket PyPI `ultimate-rvc`
  versi 0.6.0 mensyaratkan Python `>=3.12,<3.14`.
- Dependensinya `transformers==4.57.3` + `faiss-cpu==1.13.1`, **tanpa fairseq**.
  Dokumentasinya menyebut model RVC `.pth` dengan `.index` opsional bisa
  dimuat/dupload, jadi berkas Jane Doe yang ada seharusnya bisa dipakai ulang.
- Parameter proyek sudah disamakan di `scripts/spike_urvc/uji_urvc.py`
  (pitch `-2`, `f0_method=rmvpe`, `index_rate=0.6`, `protect=0.6`,
  `volume_envelope=0.8`, embedder `contentvec`).

**Risiko yang belum tertutup:** kompatibilitas checkpoint v2 dan kesamaan
timbre terhadap jalur lama **belum teruji** — spike berhenti saat mengunduh
ContentVec karena RAM habis. Jadi ini tidak menghapus jalur lama dari kode
sebelum A/B selesai; setup lama tetap bisa dibangun ulang dari bagian
"Setup dari nol di laptop baru" di bawah.

**Rencana di laptop baru:** siapkan venv Python 3.12, pasang torch CPU lalu
`ultimate-rvc==0.6.0`, unduh ContentVec lebih dulu ke `tmp-ukur/urvc-models/`
dengan sengaja (supaya progres terlihat), jalankan `uji_urvc.py`, lalu
bandingkan dengan WAV hasil jalur lama memakai `bandingkan_suara.py` **dan**
dengarkan langsung. Kalau timbre diterima Master, baru `rvc/rvc_service.py`
ditulis ulang ke `VoiceConverter`, `rvc-env` + Python 3.10 + fairseq dicabut
dari README/`rvc-requirements.txt`, dan `VTUBER_RVC_*` dipetakan ke argumen
`convert_audio`.

## Model yang terpasang: Jane Doe (Zenless Zone Zero)

Sejak 2 Des 2026 **suara dan avatar sudah benar-benar memakai Jane Doe**, bukan
lagi aset HuoHuo lama. Nama folder masih `HuoHuo`/`huohuo` supaya tidak perlu
mengubah banyak jalur, tetapi isinya berasal dari sumber di bawah.

| Aset | Sumber | Berkas lokal sekarang | Catatan |
|---|---|---|---|
| Suara RVC v2 · RMVPE | `https://voice-models.com/model/8Nh1` · unduhan: `https://huggingface.co/Bandi00/Weights-Archive/resolve/main/Jane%20Doe%20(ZZZ)%20-%20Weights%20Model.zip?download=true` · mirror asal: `https://models.weights.gg/cm2w0etog07qo6yf6469fwfdb.zip` | `assets/rvc/HuoHuo/HuoHuo.pth` (dari `model.pth`, sr 48000, epoch 13/23) + `added_IVF273_Flat_nprobe_1_HuoHuo_v2.index` (dari `model.index`, 37.947 vektor) | Halaman voice-models kini "Model not found" dan tautan HF butuh login. Situs menyarankan pitch +8; `.env` sekarang `VTUBER_RVC_TRANSPOSE=-2`. |
| Avatar Live2D | `https://booth.pm/en/items/6235947` | `assets/live2d/huohuo/简.model3.json` + `简.moc3`, `简.8192/texture_00.png`, 10 ekspresi, `Scene1.motion3.json` | Gratis, kreator `bailyovo`, rilis 2024-10-29. Berkas unduhan `简__1_.rar` (~272,8 MB). |

Aset lama (HuoHuo 40k/250 epochs + Live2D lama) dibackup di
`tmp-ukur/backup-model-20261202/` — folder ini **di-ignore git**, jadi tidak ikut
terunggah. Jangan dihapus sampai A/B suara selesai.

### Cara ganti nanti

1. **Suara** — ekstrak zip, letakkan `.pth` dan `.index` di satu folder. Nama
   yang dibaca layanan: `HuoHuo.pth` dan `added_IVF273_Flat_nprobe_1_HuoHuo_v2.index`.
   Boleh ganti asal `.env` disesuaikan: `VTUBER_RVC_DIR`, `VTUBER_RVC_MODEL`
   (tanpa `.pth`), dan `VTUBER_RVC_VERSI` (pola `*{MODEL}_{VERSI}.index`).
   Setelah ubah `.env`, **restart `start_rvc.bat`**.
2. **Avatar** — ekstrak RAR BOOTH ke `assets/live2d/huohuo/`. `huohuo/config.py`
   sekarang menunjuk ke `简.model3.json`; server statis menyajikan berkas dari
   folder yang sama. `server_statis.py` sudah melakukan `unquote()` pada URL,
   karena browser mengirim `简.moc3` sebagai `%E7%AE%80.moc3` — tanpa itu semua
   aset beraksara Mandarin 404. Kalau folder diganti nama, ubah
   `live2d_model_path` di `config.py`.
3. **Wajib: sesuaikan Live2D setelah ganti suara/karakter.** Berkas `*.model3.json`
   harus mendaftarkan `FileReferences.Expressions` dan `Motions`; berkas `.exp3.json`
   yang hanya ada di folder tanpa didaftarkan tidak akan tampil. Di `app.js`,
   `HUOHUO_EXPR` sekarang memetakan emosi Indonesia ke nama ekspresi Jane Doe
   (`生气`, `泪`, `星星眼`, `白眼`, `脸红`, `爱心眼`) dan `HUOHUO_MOTION` ke `Scene1`.
   Baca `*.model3.json` model baru dan samakan sebelum memakainya.
   Perbarui juga persona/nama di prompt dan UI jika karakternya berganti.
4. **Uji** — jalankan `python main.py`, coba ekspresi dan suara, lalu bandingkan
   A/B sebelum membuang backup.

## 🧹 Checklist sebelum menghapus model (3 Des 2026)

Kode aplikasi sudah ter-push ke GitHub (`origin/daffa-789/ai-vtuber`,
`main` sinkron sebelum checklist ini ditambahkan). Checklist ini sendiri baru
tersimpan lokal — lakukan commit/push dulu kalau kamu berencana menghapus
seluruh folder proyek. **Semua berkas di tabel ini di-ignore Git** — setelah
dihapus tidak bisa dikembalikan dengan `git checkout`, harus diunduh ulang
dari sini.

| Aset lokal | Ukuran | Sumber / cara pulihkan | Dipakai oleh |
|---|---|---|---|
| `model/Qwen3.5-4B-Deckard-HERETIC-UNCENSORED-Thinking.Q4_K_M.gguf` | 2,52 GiB | `https://huggingface.co/mradermacher/Qwen3.5-4B-Deckard-HERETIC-UNCENSORED-Thinking-GGUF/resolve/main/Qwen3.5-4B-Deckard-HERETIC-UNCENSORED-Thinking.Q4_K_M.gguf`. SHA-256 berkas lokal `8e5f23331e3a17d921c7e18b9cd374d1c02d421b63e2527382c8787024efea75` **sama persis** dengan LFS repo — sumber terkonfirmasi. | `start_llm.bat` |
| `tools/llama.cpp/llama-server.exe` | zip 24 MB | `https://github.com/ggml-org/llama.cpp/releases/download/b11822/llama-b11822-bin-win-cpu-x64.zip`, ekstrak ke `tools\llama.cpp`. Jangan ganti ke build Vulkan (sudah diuji lebih lambat). | `start_llm.bat` |
| `assets/rvc/HuoHuo/HuoHuo.pth` + `added_IVF273_Flat_nprobe_1_HuoHuo_v2.index` | 55 + 115 MiB | Tautan HF/mirror di tabel "Model yang terpasang" di atas. | layanan RVC |
| `assets/model-dasar/hubert_base.pt`, `rmvpe.pt`, `rmvpe.onnx` | 181 + 173 + 345 MiB | `https://huggingface.co/lj1995/VoiceConversionWebUI/resolve/main/<nama_berkas>` — ketiganya ada dan ukurannya cocok. | RVC (`VTUBER_RVC_F0=rmvpe`) |
| `assets/supertonic-3/` | ~396 MB | `python scripts/download_supertonic3.py` (repo `supertone-oss-archive/supertonic-3`, revisi pin `aafc6e32416a594460b32413efc49d7fe4ce6d46`). | TTS utama |
| `assets/piper/id_ID-news_tts-medium.onnx` + `.onnx.json` | 60 MiB + 5 KB | `https://huggingface.co/rhasspy/piper-voices/resolve/main/id/id_ID/news_tts/medium/<nama_berkas>` (perhatikan path-nya `id/id_ID/news_tts/medium`). | TTS cadangan |
| `assets/live2d/huohuo/` | ~56 MB | `https://booth.pm/en/items/6235947`, arsip `简__1_.rar` (bailyovo, gratis). Ingat daftarkan `Expressions`/`Motions` di `简.model3.json` jika model diganti. | avatar |
| `rvc-env/` | lokal | `uv venv rvc-env --python 3.10` lalu pasang deps RVC/fairseq. Kalau Python 3.10 dasar hilang: `uv python install 3.10` (torch tidak perlu dipasang ulang). | layanan RVC |

**Setting sudah lengkap tercatat:** `.env` aktif berisi 25 kunci dan **semuanya
masih sama dengan default** di `.env.example`; jadi `.env.example` adalah satu
sumber kebenaran. Yang paling menentukan hasil: `VTUBER_RVC_MODEL=HuoHuo`,
`VTUBER_RVC_VERSI=v2`, `VTUBER_RVC_TRANSPOSE=-2` (bukan +8 seperti saran situs
model), `VTUBER_RVC_F0=rmvpe`, `VTUBER_RVC_INDEKS_LAJU=0.6`, `VTUBER_RVC_EQ*=ya`,
`VTUBER_TTS_RANTAI=supertonic,piper`, `VTUBER_SUPERTONIC_VOICE=F2`,
`VTUBER_SUPERTONIC_STEPS=8`, `VTUBER_SUPERTONIC_SPEED=0.94`,
`VTUBER_RVC_IDLE_HAPUS=180`, `VTUBER_RVC_CPU_THREADS=4`. Kunci
`GOOGLE_API_KEY` yang masih ada di `.env` adalah sisa lama dan **tidak dibaca
kode** — bukan requirement. Setting di luar `.env`: parameter di `start_llm.bat`
(ctx 4096, `-ngl 0`, 4 thread, port 8080, `-ctk/-ctv q8_0`, `--reasoning off`),
`live2d_model_path` di `huohuo/config.py`, pemetaan `HUOHUO_EXPR`/`HUOHUO_MOTION`
di `huohuo/ui/static/app.js`, daftar ekspresi di `简.model3.json`, dan `unquote()`
di `server_statis.py`.

**Sebelum hapus:** `tmp-ukur/backup-model-20261202/` berisi suara + avatar lama
(di-ignore git) dan uji A/B `ultimate-rvc` belum selesai — jangan buang kalau
ingin membandingkan. Sebaliknya `.spike-urvc/` (~2 GB, juga di-ignore) tidak
dipakai aplikasi dan boleh dihapus kapan saja. Kalau mau tetap ringan tanpa RVC,
set `VTUBER_RVC=tidak` di `.env` **sebelum** menghapus model RVC; kalau RVC aktif
tetapi filenya hilang, balasan sengaja ditahan (tidak dibunyikan).

Catatan RAM vs disk: menghapus berkas model membebaskan **disk**, bukan RAM
selama proses masih hidup. Untuk RAM, tutup `llama-server`, proses Python RVC,
dan jendela WebView2; layanan RVC sendiri sudah berhenti setelah 180 dtk idle.

## 🧰 Setup dari nol di laptop baru

Kode, konfigurasi contoh, skrip unduh, dan wheel `fairseq` sudah ada di GitHub.
Berkas model serta `rvc-env` tidak ikut (di-ignore) dan dibangun ulang seperti
ini, berurutan:

```powershell
git clone https://github.com/daffa-789/ai-vtuber.git
cd ai-vtuber

# 1. Python aplikasi (3.12) + dependensi. Commit supertonic sudah pin di pyproject.toml.
uv python install 3.12
uv pip install --python (uv python find 3.12) -e ".[dev]"

# 2. Model TTS Supertonic 3 (~415 MB, sekali saja).
& (uv python find 3.12) scripts\download_supertonic3.py

# 3. Lingkungan RVC terpisah: Python 3.10, torch CPU, lalu wheel + paket RVC.
uv python install 3.10
uv venv rvc-env --python 3.10
uv pip install --python rvc-env\Scripts\python.exe torch==2.4.1+cpu torchaudio==2.4.1+cpu --index-url https://download.pytorch.org/whl/cpu
uv pip install --python rvc-env\Scripts\python.exe -r rvc-requirements.txt

# 4. Salin/unduh berkas model sesuai tabel checklist ke path persisnya, lalu:
Copy-Item .env.example .env
.\start_llm.bat          # tunggu "listening" di :8080
.\start_rvc.bat          # opsional; :8081
python main.py           # jendela avatar :8990
python -m pytest tests/ -q
```

`rvc-requirements.txt` memakai wheel `rvc-wheels/fairseq-0.12.2-cp310-cp310-win_amd64.whl`
yang **ikut ter-commit** (12 MB) supaya tidak perlu build fairseq dari sumber.
Fairseq **masih dipakai jalur produksi**: `rvc/rvc_service.py` memanggil
`rvc_python` + `hubert_base.pt` untuk mengekstrak fitur; `.pth` dan `.index`
hanya bobot + indeks. Jalur `transformers` tanpa fairseq baru ada di spike
`scripts/spike_urvc/` dan uji A/B-nya belum selesai — jangan hapus `rvc-env`
atau menganggap fairseq usang sebelum perbandingan timbre selesai.
Kalau `rvc-env\Scripts\python.exe` error "uv trampoline failed to spawn",
Python 3.10 dasarnya hilang — cukup `uv python install 3.10`.

Yang **sengaja tidak ada di GitHub** dan perlu disalin manual kalau ingin
dipertahankan: `silver_wolf_memory/` (riwayat/memori pribadi, sensitif), `.env`
(salin dari `.env.example`; semua nilainya default), `outputs/`, `data/`, dan
`tmp-ukur/backup-model-20261202/` (backup suara + avatar lama). Piper juga
opsional: kalau tidak memasang executable Piper, Supertonic tetap jadi TTS utama.
