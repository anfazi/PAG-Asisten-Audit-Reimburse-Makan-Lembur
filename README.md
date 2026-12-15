# PAG-Asisten Audit Reimburse Makan Lembur

Aplikasi yang membaca foto struk makan lembur, memeriksanya terhadap kebijakan klaim, lalu menjelaskan keputusannya.
Rancangan lengkap ada di halaman artifact tim. Repo ini baru **cangkang**: ketiga fitur masih stub yang mengembalikan data contoh berbentuk benar, jadi aplikasi sudah jalan dari ujung ke ujung.

## Menjalankan

Perlu Python 3.10 atau lebih baru. Di Windows pakai `py -m ...`, bukan `pip` atau `streamlit` langsung,
karena perintah itu sering tidak ada di PATH (muncul error "streamlit is not recognized").

```powershell
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

Tes ujung ke ujung (tanpa UI), jalankan sebelum push:

```powershell
py test_pipeline.py
```

Kalau `py` tidak dikenal, pakai `python -m ...` sebagai gantinya. Di Mac atau Linux: `python3 -m pip ...` dan `python3 -m streamlit ...`.

Jika `py -m streamlit` tetap gagal, pastikan paket sudah terpasang di Python yang sama: `py -m pip show streamlit`.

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
- Jalankan `py test_pipeline.py` sebelum push.
- `data/` dan `models/` tidak masuk git. Simpan model besar di Google Drive.
- Notebook Colab disimpan di `notebooks/`, bahan deck di `docs/`.
