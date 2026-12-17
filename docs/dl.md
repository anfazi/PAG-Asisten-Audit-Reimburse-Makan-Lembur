# Fitur 1 · DL · baca struk (Anggota 1)

Foto struk masuk, `Struk` keluar (item, qty, harga baris, subtotal, service, pajak, total).

## Isi branch ini

| File | Isi |
|---|---|
| `features/dl_extract.py` | `extract()`: Donut membaca foto menjadi JSON format CORD, lalu disusun menjadi `Struk` |
| `features/dl_cord.py` | Tanpa torch: CORD/Donut JSON → `Struk`, perapian harga (`"76,500"` → 76500) dan qty, metrik evaluasi, jenis kesalahan |
| `features/dl_finetune.py` | Preprocessing (gt_parse → token Donut) dan loop fine-tune, dipakai notebook 03 |
| `eval_dl.py` | `eval` (metrik di CORD uji), `eda` (kelengkapan label, sebaran total), `ekspor` (tabel item untuk Anggota 2) |
| `notebooks/01_eda_cord.ipynb` | EDA CORD di Colab |
| `notebooks/02_baseline_donut.ipynb` | Donut pretrained CORD pada 100 struk uji |
| `notebooks/03_finetune_donut.ipynb` | Uji kelayakan 1 epoch, fine-tune donut-base, evaluasi, perbandingan, analisis kesalahan |
| `test_dl.py` | Tes tanpa torch (`py -m pytest test_dl.py` atau `py test_dl.py`) |

## Model yang dipakai aplikasi

`extract()` memilih otomatis:

1. `models/donut-cord/` bila ada (hasil fine-tune tim, unduh dari Drive `pag-dl/donut-cord-terbaik`).
2. Bila tidak ada: `naver-clova-ix/donut-base-finetuned-cord-v2` (Donut pretrained CORD, pembanding dan cadangan).
3. Bila torch belum terpasang: contoh struk (stub), supaya anggota lain tetap bisa menjalankan aplikasi.

Variabel lingkungan: `DL_BACKEND=auto|donut|stub`, `DL_MODEL=<folder atau nama model>`.
Unduhan pertama model sekitar 0,8 GB.

## Menjalankan

```powershell
py -m pip install -r requirements.txt
py test_dl.py
py eval_dl.py eda --split test                       # sekitar 234 MB unduhan CORD uji
py eval_dl.py eval --label donut_pretrained --n 100  # di CPU lambat, lebih baik di Colab (notebook 02)
py eval_dl.py ekspor --split test validation         # data/cord_items.csv dan data/cord_totals.csv
```

## Bahan deck DL

### Data (tahap 1)

- CORD v2 (`naver-clova-ix/cord-v2`), 1.000 struk Indonesia, split resmi 800/100/100, lisensi CC-BY-4.0.
- Hasil EDA: lihat `docs/eda_cord_*.json` (diisi oleh `eval_dl.py eda` atau notebook 01).
- Temuan dari notebook 01 di Colab (18 Des 2026; angka split latih 800 struk, split uji mirip):
  1. Rata-rata 2,7 item per struk (uji 2,5). Nama dan harga baris hampir selalu ada (99,6% dan 99,4%),
     qty 90%, harga satuan hanya 30%. Karena itu `Struk` memakai harga baris, bukan harga satuan.
  2. Subtotal hanya ada di 66% struk, pajak 44%, service 12%, total 97%. Yang kosong diisi aturan
     (subtotal = jumlah item, service/pajak = 0).
  3. subtotal + service + pajak = total pada 89% struk; jumlah harga item = subtotal pada 95%.
     Sisanya kebanyakan karena diskon (7,6% struk), yang tidak ada di kontrak `Struk`.
  4. Total, semua 1.000 struk: median Rp45.700, p10 Rp17.000, p25 Rp24.375, p75 Rp100.000,
     p90 Rp278.344, min Rp3.100, maks Rp3,9 juta. Di split latih 68% struk ≤ Rp75.000 dan 75% ≤ Rp100.000.
     Sebarannya miring ke kanan (rata-rata Rp130.814 jauh di atas median), jadi batas klaim per orang
     lebih aman dibandingkan dengan median, bukan rata-rata. Data untuk Anggota 2: `cord_totals.csv`
     di Drive `pag-dl/`.

### Preprocessing (tahap 2)

- Label `gt_parse` diubah menjadi urutan token Donut: `<s_menu><s_nm>...</s_nm>...</s_menu>`, kunci CORD
  ditambahkan sebagai token baru, diakhiri `</s>`. Dekoder dimulai token `<s_cord-v2>`.
- Gambar diubah ukurannya ke 960 x 720 (pretrained CORD memakai 1280 x 960) supaya muat di T4.
- Harga dirapikan saat menyusun `Struk`: `"76,500"` → 76500, `"52.000,00"` → 52000, `"2x"` → qty 2.
  Sub-item berharga (misalnya topping) menjadi item sendiri. Subtotal kosong dihitung dari item, total kosong
  dari subtotal + service + pajak.

### Model dan alasannya (tahap 3)

- Utama: fine-tune `donut-base` pada 800 struk latih. Donut OCR-free, jadi tidak perlu komponen OCR terpisah di
  aplikasi (LayoutLMv3 butuh OCR dulu, sehingga jalurnya lebih panjang dan kesalahan OCR merambat).
- Pembanding dan cadangan: `donut-base-finetuned-cord-v2` apa adanya. Aplikasi otomatis memakainya bila
  checkpoint tim tidak ada.

### Metrik (tahap 4)

- Kecocokan persis per field: subtotal, service, pajak, total, dan keempatnya sekaligus.
- F1 tingkat item: satu item benar bila nama (huruf kecil, tanpa simbol), qty, dan harga baris sama persis.
  Juga F1 nama item saja.
- Jenis kesalahan per struk: item terlewat, item berlebih atau terpecah, nama item salah baca, kata tergabung,
  angka salah baca, qty salah.

### Hasil

Diisi dari `docs/evaluasi_dl_<label>.json` setelah notebook 02 dan 03 dijalankan.

Hasil awal (laptop CPU, Donut pretrained, **10 struk uji pertama saja**, `docs/evaluasi_dl_donut_pretrained_lokal10.json`):
total cocok 10/10, keempat field cocok 9/10, F1 harga item 1,00, F1 item (nama + qty + harga) 0,67,
sekitar 7 detik per struk. Kesalahan yang terlihat: huruf salah baca pada nama item ("ICE BLAOKCOFFE",
"AVOCAD COFFEE"), kata sampah di depan nama, dan satu nama terpotong. Angka 100 struk menyusul dari Colab.

Hasil Donut pretrained di Colab T4 (notebook 02, 18 Des 2026, `docs/evaluasi_dl_donut_pretrained.json`).
Kolom fine-tune diisi dari notebook 03.

| Metrik (100 struk uji) | Donut pretrained | Donut fine-tune tim |
|---|---|---|
| Total cocok | 0,97 | |
| Subtotal cocok | 0,94 | |
| Service cocok | 0,99 | |
| Pajak cocok | 0,97 | |
| 4 field cocok | 0,89 | |
| F1 item (nama + qty + harga) | 0,780 | |
| F1 nama item | 0,792 | |
| F1 harga item | 0,919 | |
| Detik per struk (T4) | 1,13 | |

Jenis kesalahan Donut pretrained (satu struk bisa lebih dari satu jenis): nama item salah baca 28,
angka salah baca 18, item berlebih atau terpecah 7, item terlewat 4, qty salah 1. Kesalahan terbanyak
ada di nama item, sedangkan angka (yang dipakai aturan klaim) jauh lebih sering benar.

### Keterbatasan

- Diskon tidak ada di kontrak data `Struk`, jadi struk berdiskon bisa tampak "total tidak cocok".
- CORD hanya struk restoran dan kafe yang relatif rapi. Foto karyawan bisa lebih buruk, jadi akurasi pada foto
  sembarang belum tentu sama. Form koreksi di aplikasi menahan kesalahan baca agar tidak merambat.
- Di CPU laptop satu struk butuh beberapa detik; model sekitar 0,8 GB sehingga tidak muat di hosting gratis.
