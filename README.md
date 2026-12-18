# PAG-Asisten Audit Reimburse Makan Lembur

Aplikasi yang membaca foto struk makan lembur, memeriksanya terhadap kebijakan klaim, lalu menjelaskan keputusannya.
Rancangan lengkap ada di halaman artifact tim. Ketiga fitur memakai model dan skrip asli: DL (Donut), ML (aturan, Isolation Forest, klasifikasi item), GenAI (RAG dan Gemini). Satu-satunya data tetap adalah mode demo (`MODE_DEMO=1`, tiga skenario) untuk video dan tidak dipakai di mode biasa.

## Menjalankan

**Pakai Python 3.12.** Versi ini yang diuji. Python 3.14 tidak bisa: `scikit-learn==1.6.1` (versi yang dipakai model ML) belum
punya paket jadi untuk 3.14, dan model `.joblib` gagal dimuat bila versi scikit-learn-nya beda. Python 3.13 belum diuji.
Pasang 3.12 berdampingan dengan versi lain (Windows: `winget install --id Python.Python.3.12 -e --scope user`).

Buat virtual environment di folder proyek (`.venv/` sudah di `.gitignore`), lalu pasang paket:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

Mac atau Linux: `python3.12 -m venv .venv`, lalu `.venv/bin/python -m pip ...` dan `.venv/bin/python -m streamlit ...`.
Selalu panggil lewat `python -m` dari venv, bukan `pip` atau `streamlit` langsung (sering tidak ada di PATH).

Ukuran yang perlu disiapkan: paket sekitar 2,5 GB (torch CPU), ditambah model yang diunduh otomatis saat pertama dipakai ke cache
Hugging Face: Donut `naver-clova-ix/donut-base-finetuned-cord-v2` sekitar 1,5 GB dan embedding `intfloat/multilingual-e5-small`
sekitar 0,5 GB. Pembacaan struk di CPU lambat (puluhan detik sampai beberapa menit untuk pembacaan pertama).

### Pengaturan (`.env`)

Salin `.env.example` menjadi `.env`, lalu isi `GEMINI_API_KEY` (Google AI Studio). `GROQ_API_KEY` tidak dipakai kode saat ini.
Tanpa kunci Gemini, GenAI memakai teks cadangan tanpa LLM. Variabel opsional:

| Variabel | Fungsi |
|---|---|
| `GEMINI_MODEL` | menimpa model Gemini bawaan |
| `DL_MODEL` | folder checkpoint atau nama model Hugging Face untuk Donut |
| `DL_TASK_PROMPT` | token awal dekoder Donut (bawaan `<s_cord-v2>`) |
| `MODE_DEMO=1` | mode demo: tiga skenario tetap, tanpa model, untuk video |

### Tes

Jalankan sebelum push, dengan Python dari `.venv`:

```powershell
.venv\Scripts\python.exe test_ml_analyze.py
.venv\Scripts\python.exe test_dl.py
.venv\Scripts\python.exe test_genai.py
.venv\Scripts\python.exe test_pipeline.py
```

`test_pipeline.py` memuat Donut asli, jadi lambat di CPU. Tiga tes lainnya cepat.

## Alur

`app.py` memanggil `pipeline.py`, yang menyambung tiga fitur lewat kontrak data di `schemas.py`:

| Fitur | File | Pemilik | Fungsi yang diisi | Masuk → keluar |
|---|---|---|---|---|
| 1. DL | `features/dl_extract.py` | Anggota 1 | `extract` | gambar → `Struk` |
| 2. ML + aturan | `features/ml_analyze.py` | Anggota 2 | `analyze` | `Struk` + `FormKlaim` → `HasilAnalisis` |
| 3. GenAI + RAG | `features/genai_explain.py` | Anggota 3 | `explain`, `answer` | `HasilAnalisis` → `Penjelasan` |

UI, `pipeline.py`, dan integrasi dipegang Anggota 4.

## Aturan kerja

- Kerja di branch sendiri (`dl`, `ml`, `genai`) dan edit hanya file milik sendiri.
- Jaga tanda tangan fungsi dan bentuk data. Mengubah `schemas.py` harus disepakati bersama.
- Keputusan dan nominal ditentukan di `ml_analyze.py`. GenAI hanya menjelaskan.
- Kunci API di `.env` (lihat `.env.example`), jangan di-commit.
- Jalankan tes di atas sebelum push.
- `data/` dan `models/` berisi data dan model ML kecil yang ikut git. Model besar (Donut) tidak: diunduh dari Hugging Face atau Google Drive.
- Mengubah versi scikit-learn berarti melatih ulang `models/*.joblib` dan memperbarui `requirements.txt` bersamaan.
- Notebook Colab disimpan di `notebooks/`, bahan deck di `docs/`.
