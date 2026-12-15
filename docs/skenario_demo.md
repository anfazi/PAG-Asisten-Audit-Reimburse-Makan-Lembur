# Skenario demo

Tiga skenario untuk demo dan video: **disetujui**, **perlu review**, dan **ditolak**. Dokumen ini acuan sampai model asli jadi.
Semua angka di sini usulan. Batas Rp75.000 per orang masih sementara (ditetapkan Anggota 2 dari sebaran total CORD).

Status keputusan memakai aturan usulan yang sama dengan rencana:

- **ditolak** bila tidak ada catatan lembur atau ada item terlarang,
- **perlu_review** bila melebihi batas per orang atau pola janggal,
- **disetujui** bila semua pemeriksaan lolos.

Keputusan dan nominal ditentukan aturan dan model ML. GenAI hanya menjelaskan.

## Ringkasan

| | 1. Disetujui | 2. Perlu review | 3. Ditolak |
|---|---|---|---|
| Cerita | Dua orang makan lembur, total wajar | Satu orang, makan mahal | Klaim tanpa catatan lembur |
| Jumlah orang | 2 | 1 | 1 |
| Lembur | 17.00 sampai 20.00 | 17.00 sampai 20.00 | 17.00 sampai 20.00 |
| Catatan lembur (data sintetis) | ada | ada | **tidak ada** pada tanggal itu |
| Struk | total sekitar Rp110.000 | Rp304.326 (struk contoh kita) | total apa saja yang wajar |
| Batas | Rp150.000 | Rp75.000 | Rp75.000 |
| Keputusan | disetujui | perlu_review | ditolak |
| Nominal disetujui | sama dengan total | Rp75.000 | Rp0 (usulan) |

## Skenario 1: Disetujui

**Cerita.** Dua karyawan lembur sampai malam, makan bersama, struk wajar.

**Isian form**

| Kolom | Isi |
|---|---|
| Nama karyawan | Karyawan 1 |
| Tanggal makan | tanggal yang punya catatan lembur di data sintetis |
| Lembur mulai, selesai | 17.00, 20.00 (3 jam) |
| Jumlah orang | 2 |

**Struk yang dibutuhkan** (pilih dari CORD, atau foto asli)
- Total di bawah Rp150.000 (2 orang × Rp75.000), contoh subtotal Rp100.000 + pajak Rp10.000 = Rp110.000.
- Hanya makanan dan minuman non-alkohol.
- Subtotal + service + pajak sama dengan total.
- Foto jelas: lurus, terang, seluruh struk terlihat.

**Hasil yang diharapkan**

| Pemeriksaan | Hasil |
|---|---|
| total_cocok | lolos |
| ada_lembur | lolos |
| batas_per_orang | lolos |
| item_terlarang | lolos |
| pola_janggal | lolos |
| klaim_ganda | lolos |

Keputusan **disetujui**, nominal disetujui sama dengan total struk.

**Pertanyaan GenAI untuk didemokan:** "Minuman apa yang boleh diklaim?"

## Skenario 2: Perlu review

**Cerita.** Satu karyawan lembur, struknya jauh di atas batas, sehingga dipotong dan ditandai untuk ditinjau.

**Isian form**

| Kolom | Isi |
|---|---|
| Nama karyawan | Karyawan 1 |
| Tanggal makan | tanggal yang punya catatan lembur |
| Lembur mulai, selesai | 17.00, 20.00 (3 jam) |
| Jumlah orang | 1 |

**Struk yang dibutuhkan.** Struk contoh yang sudah dipakai di cangkang: empat item, subtotal Rp261.000, service 6% Rp15.660, pajak 10% Rp27.666, total **Rp304.326** (angkanya cocok, jadi total_cocok lolos).

**Hasil yang diharapkan**

| Pemeriksaan | Hasil |
|---|---|
| total_cocok | lolos |
| ada_lembur | lolos |
| batas_per_orang | **melebihi** (diajukan Rp304.326, batas Rp75.000) |
| item_terlarang | lolos |
| pola_janggal | kemungkinan janggal (skor tinggi untuk struk sebesar ini) |
| klaim_ganda | lolos |

Keputusan **perlu_review**, nominal disetujui **Rp75.000** (dipotong ke batas).

**Pertanyaan GenAI untuk didemokan:** "Kenapa nominal yang disetujui lebih kecil?" dan "Apa itu pola janggal?"

Ini satu-satunya skenario yang sudah bisa ditampilkan sekarang, karena stub memang menghasilkan ini.

## Skenario 3: Ditolak

**Cerita.** Karyawan mengajukan klaim makan pada hari yang tidak ada catatan lemburnya.

**Isian form**

| Kolom | Isi |
|---|---|
| Nama karyawan | Karyawan 1 |
| Tanggal makan | tanggal yang **tidak ada** di tabel lembur sintetis untuk karyawan ini |
| Lembur mulai, selesai | 17.00, 20.00 |
| Jumlah orang | 1 |

**Struk yang dibutuhkan.** Struk wajar apa saja (total di bawah Rp75.000 supaya jelas penyebab penolakan hanya satu).

**Hasil yang diharapkan**

| Pemeriksaan | Hasil |
|---|---|
| total_cocok | lolos |
| ada_lembur | **gagal** (tidak ada catatan lembur pada tanggal itu) |
| batas_per_orang | lolos |
| item_terlarang | lolos |
| pola_janggal | lolos |
| klaim_ganda | lolos |

Keputusan **ditolak**, nominal disetujui **Rp0** (usulan, Anggota 2 yang menetapkan).

**Pertanyaan GenAI untuk didemokan:** "Berapa jam lembur minimal agar boleh klaim?"

**Varian cadangan: item alkohol.** Struk CORD yang memuat bir atau anggur, sehingga item_terlarang gagal dan keputusan ditolak. Dipakai hanya bila CORD punya contoh yang cukup (Anggota 2 menghitung jumlah alkohol saat melabel item).

## Siapa menyiapkan apa

| Bahan | Pemilik | Kapan |
|---|---|---|
| Tabel lembur sintetis (ada catatan untuk skenario 1 dan 2, tidak ada untuk skenario 3) | Anggota 2 | Selasa 15 |
| Aturan status dan nominal di `analyze()` | Anggota 2 | Rabu 16 |
| Batas per orang final (selaras dengan kebijakan) | Anggota 2 dan 3 | Minggu 13 sampai Senin 14 |
| Struk CORD yang cocok dengan skenario 1 dan 3, plus 3 sampai 5 foto contoh | Anggota 1 | Rabu 16 |
| Kebijakan yang menjadi sumber jawaban GenAI | Anggota 3 | Senin 14 sampai Selasa 15 |
| Menjalankan ketiga skenario di UI dan merekam | Anggota 4 | Rabu 16 sampai Kamis 17 |

## Selesai bila

- Ketiga skenario dijalankan di UI dan keputusannya sesuai tabel ringkasan (disetujui, perlu review, ditolak).
- Isian form dan struk tiap skenario tercatat, supaya bisa diulang saat video dan presentasi.
- Bila hasil model asli berbeda dari yang diharapkan, ubah salah satu: struk, isian form, atau aturan. Jangan mengubah hasil secara manual.

## Catatan

- Data lembur dan riwayat klaim bersifat **sintetis**. Sebutkan itu di deck.
- Nama karyawan memakai label umum, tanpa data pribadi asli.
- Foto asli yang dipakai demo jangan memuat data pribadi (nama atau nomor kartu).
