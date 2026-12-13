# PAG-Asisten Audit Reimburse Uang Makan Lembur

Aplikasi yang membaca foto struk makan lembur, memeriksanya terhadap kebijakan klaim, lalu menjelaskan keputusannya.
Rancangan lengkap ada di halaman artifact tim. Repo ini baru **cangkang**: ketiga fitur masih stub yang mengembalikan data contoh berbentuk benar, jadi aplikasi sudah jalan dari ujung ke ujung.

## Menjalankan

```powershell
pip install -r requirements.txt
python test_pipeline.py
streamlit run app.py
```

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
- Jalankan `python test_pipeline.py` sebelum push.
- `data/` dan `models/` tidak masuk git. Simpan model besar di Google Drive.
- Notebook Colab disimpan di `notebooks/`, bahan deck di `docs/`.
