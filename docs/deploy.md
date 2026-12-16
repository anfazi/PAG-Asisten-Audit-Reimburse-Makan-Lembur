# Referensi deploy

## Keputusan tim

Aplikasi **didemokan lewat video dan dijalankan secara lokal** (`py -m streamlit run app.py`). Kami tidak menyajikan deployment online. Kalimat ini yang dipakai di deck. Dokumen ini hanya referensi bila ada pertanyaan saat tanya jawab.

## Referensi batas hosting gratis

| | Streamlit Community Cloud | Hugging Face Spaces (akun gratis) |
|---|---|---|
| Menjalankan app Streamlit | Ya | **Tidak**. Pilihan SDK hanya Static (HTML/JS). Gradio dan Docker berbayar (PRO), dan SDK Streamlit tidak ditawarkan di akun yang kami coba |
| Memori | 690 MB minimum, **2,7 GB maksimum** | tidak berlaku untuk Static |
| CPU, disk | 2 core, disk 50 GB | tidak berlaku untuk Static |
| Tidur | tanpa lalu lintas 12 jam | - |
| Repo privat | belum terverifikasi | Space bisa privat |

Sumber (angka Streamlit bertanggal Februari 2024 dan dapat berubah tanpa pemberitahuan):
- [Streamlit: Manage your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)
- [Hugging Face: Spaces overview](https://huggingface.co/docs/hub/en/spaces-overview)

## Bahan jawaban bila ditanya "kenapa tidak di-deploy"

- Model DL (Donut) berat. Bobotnya sekitar 0,8 GB (perkiraan) dan memori saat berjalan lebih besar, sehingga kemungkinan tidak muat di batas 2,7 GB Streamlit Cloud. Belum diuji.
- Hugging Face gratis hanya menyediakan Space Static, yang tidak bisa menjalankan Python. Menjalankan app di sana butuh paket berbayar.
- Mode demo (`MODE_DEMO=1`) ringan dan secara teori muat di Streamlit Cloud, tetapi belum dicoba, dan tidak perlu untuk tugas ini.

## Bila nanti tetap ingin deploy ke Streamlit Community Cloud

1. Pastikan `requirements.txt` lengkap dan `app.py` di akar repo.
2. Masuk dengan akun GitHub, **Create app**, pilih repo, branch, dan `app.py`, lalu **Deploy**.
3. Kunci API masuk ke **Settings, Secrets**, bukan ke repo.
4. Repo privat butuh izin GitHub untuk Streamlit. Aturan akun gratis belum terverifikasi.
