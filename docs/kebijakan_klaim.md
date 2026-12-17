# Kebijakan Reimburse Makan Lembur

Dokumen ini dibuat tim untuk tugas besar pelatihan AI. Ini bukan kebijakan perusahaan sebenarnya.

**Tujuan.** Mengatur penggantian biaya makan karyawan yang lembur, supaya setiap klaim diperiksa dengan aturan yang sama.

<!-- Nomor pasal dipakai di kode, skenario demo, dan evaluasi. Jangan diubah tanpa memberi tahu tim.
     Batas pada Pasal 2 harus sama dengan BATAS_PER_ORANG di features/ml_analyze.py.
     Tiap judul "## Pasal" menjadi satu potongan RAG. -->

## Pasal 1. Syarat lembur

Klaim makan hanya berlaku bila karyawan punya catatan lembur pada tanggal makan, dengan durasi lembur minimal 2 jam. Klaim tanpa catatan lembur pada tanggal itu, atau dengan durasi kurang dari 2 jam, ditolak.

**Tanya:** Saya lembur 1,5 jam, apakah boleh klaim makan?
**Jawab:** Tidak. Durasi lembur minimal 2 jam.

## Pasal 2. Batas nominal per orang

Batas penggantian adalah Rp75.000 per orang per makan, sudah termasuk service dan pajak. Batas satu klaim dihitung dari Rp75.000 dikali jumlah orang yang makan. Contoh: untuk 2 orang batasnya Rp150.000. Klaim yang melebihi batas berstatus perlu review, dan nominal yang disetujui sementara hanya sampai batas. Selisihnya ditanggung karyawan.

**Tanya:** Kenapa nominal yang disetujui lebih kecil daripada total struk?
**Jawab:** Karena total struk melebihi batas per orang, sehingga yang disetujui hanya sampai batas.

## Pasal 3. Item yang boleh dan tidak boleh diklaim

Yang boleh diklaim adalah makanan siap santap dan minuman non-alkohol, misalnya nasi, lauk, camilan, air mineral, teh, kopi, dan jus. Yang tidak boleh diklaim adalah minuman beralkohol (misalnya bir, anggur, dan koktail), bahan makanan yang belum diolah (misalnya beras, telur mentah, daging mentah, sayur mentah, minyak goreng, dan bumbu dapur), rokok, dan barang yang bukan makanan atau minuman. Klaim yang memuat item terlarang ditolak.

**Tanya:** Apakah kopi boleh diklaim?
**Jawab:** Boleh. Semua minuman non-alkohol boleh diklaim.

**Tanya:** Saya membeli bahan makanan untuk dimasak sendiri, apakah boleh diklaim?
**Jawab:** Tidak. Bahan makanan tidak boleh diklaim, hanya makanan siap santap.

## Pasal 4. Satu klaim per hari lembur

Setiap karyawan hanya boleh mengajukan satu klaim makan untuk satu hari lembur. Struk yang sama tidak boleh diajukan dua kali. Klaim ganda ditolak.

**Tanya:** Saya makan dua kali saat lembur, apakah keduanya bisa diklaim?
**Jawab:** Tidak. Hanya satu klaim untuk satu hari lembur.

## Pasal 5. Batas waktu pengajuan

Klaim diajukan paling lambat 7 hari setelah tanggal makan. Klaim yang diajukan lebih dari 7 hari setelah tanggal makan tidak diterima.

**Tanya:** Sampai kapan klaim bisa diajukan?
**Jawab:** Paling lambat 7 hari setelah tanggal makan.

## Pasal 6. Bukti struk dan kecocokan total

Klaim wajib dilampiri foto struk asli yang jelas dan terlihat utuh. Subtotal ditambah service dan pajak harus sama dengan total struk. Karyawan boleh mengoreksi hasil pembacaan struk sebelum klaim diperiksa, selama sesuai dengan struk aslinya. Klaim yang totalnya tidak cocok dengan rinciannya ditolak.

**Tanya:** Bagaimana kalau foto struk saya buram?
**Jawab:** Ambil ulang foto yang jelas, atau koreksi hasil bacanya sesuai struk asli.

## Pasal 7. Pola janggal dan peninjauan

Klaim yang polanya berbeda jauh dari klaim yang lazim ditandai janggal, misalnya jumlah porsi yang tidak wajar untuk jumlah orang yang diisi. Tanda janggal bukan tuduhan kecurangan. Klaim tersebut berstatus perlu review: tim keuangan memeriksanya secara manual dan dapat meminta konfirmasi kepada karyawan.

**Tanya:** Apa yang harus saya lakukan bila klaim ditandai janggal?
**Jawab:** Pastikan jumlah orang yang makan sudah benar, lalu beri konfirmasi bila diminta tim keuangan.

## Pasal 8. Status keputusan dan pengajuan ulang

Ada tiga status keputusan. Disetujui berarti semua pemeriksaan lolos. Perlu review berarti klaim menunggu pemeriksaan tim keuangan dan nominalnya masih sementara. Ditolak berarti klaim tidak memenuhi syarat dan nominal yang disetujui Rp0. Bila ada isian yang keliru, karyawan boleh memperbaikinya dan mengajukan ulang selama batas waktu pengajuan belum lewat.

**Tanya:** Klaim saya ditolak karena salah mengisi tanggal, apa yang bisa dilakukan?
**Jawab:** Perbaiki tanggalnya lalu ajukan ulang sebelum batas waktu pengajuan lewat.
