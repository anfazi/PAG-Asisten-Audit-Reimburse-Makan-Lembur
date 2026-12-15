"""UI Streamlit (Anggota 4). Jalankan: py -m streamlit run app.py"""
import dataclasses
import io
from datetime import date, time

import pandas as pd
import streamlit as st
from PIL import Image

import os

if os.getenv("MODE_DEMO") == "1":  # hasil tetap tiga skenario, lihat demo/skenario_stub.py
    from demo.skenario_stub import answer, baca_struk, periksa_klaim, pilih_skenario
else:
    from features.genai_explain import answer
    from pipeline import baca_struk, periksa_klaim
from schemas import FormKlaim, Item, Struk

st.set_page_config(page_title="Asisten audit reimburse makan lembur", layout="centered")
if os.getenv("MODE_DEMO") == "1":
    pilih_skenario()
st.markdown("<style>.block-container{padding-top:2rem;max-width:880px}</style>", unsafe_allow_html=True)

rupiah = lambda n: f"Rp{int(n):,}".replace(",", ".")
STATUS = {"disetujui": ("green", "Disetujui"), "perlu_review": ("orange", "Perlu review"), "ditolak": ("red", "Ditolak")}
WARNA = {"lolos": "green", "melebihi": "orange", "janggal": "orange", "gagal": "red"}
NAMA = {
    "total_cocok": "Total struk cocok",
    "ada_lembur": "Ada catatan lembur pada tanggal ini",
    "batas_per_orang": "Dalam batas per orang",
    "item_terlarang": "Tidak ada item terlarang",
    "pola_janggal": "Pola klaim wajar",
    "klaim_ganda": "Bukan klaim ganda",
}
# kalimat bila pemeriksaan tidak lolos (label NAMA dipakai bila lolos)
NAMA_TIDAK_LOLOS = {
    ("total_cocok", "gagal"): "Total struk tidak cocok dengan rinciannya",
    ("ada_lembur", "gagal"): "Tidak ada catatan lembur pada tanggal ini",
    ("batas_per_orang", "melebihi"): "Melebihi batas per orang",
    ("item_terlarang", "gagal"): "Ada item terlarang (misalnya alkohol)",
    ("pola_janggal", "janggal"): "Pola klaim janggal",
    ("klaim_ganda", "gagal"): "Sudah ada klaim lain pada hari yang sama",
}
teks_periksa = lambda p: NAMA_TIDAK_LOLOS.get((p.nama, p.hasil)) or NAMA.get(p.nama, p.nama)
UANG = {"batas", "diajukan"}
MAKS_MB = 10
CONTOH_TANYA = [
    "Kenapa nominal yang disetujui lebih kecil?",
    "Apa itu pola janggal?",
    "Minuman apa yang boleh diklaim?",
    "Berapa batas klaim per orang?",
    "Berapa jam lembur minimal agar boleh klaim?",
    "Sampai kapan klaim bisa diajukan?",
]
# (nomor, judul, teknologi). Langkah 2 sampai 4 terbuka setelah klaim diperiksa.
LANGKAH = [(1, "Baca struk", "Deep learning"), (2, "Periksa klaim", "ML + aturan"), (3, "Jelaskan", "GenAI + RAG"), (4, "Ringkasan", "Hasil akhir")]
KUNCI_FORM = ["f_nama", "f_tgl", "f_mulai", "f_selesai", "f_orang"]


def cek_foto(data: bytes) -> str | None:
    """Pesan masalah bila file bukan gambar yang layak dibaca, selain itu None."""
    if len(data) > MAKS_MB * 1024 * 1024:
        return f"Foto terlalu besar (maksimal {MAKS_MB} MB)."
    try:
        Image.open(io.BytesIO(data)).verify()
        lebar, tinggi = Image.open(io.BytesIO(data)).size
    except Exception:
        return "File ini tidak bisa dibuka sebagai gambar. Pakai JPG atau PNG."
    if min(lebar, tinggi) < 300:
        return "Foto terlalu kecil untuk dibaca. Ambil ulang dari jarak lebih dekat."
    return None


def cek_isian(df: pd.DataFrame, total: int, mulai: time, selesai: time) -> str | None:
    """Pesan masalah pada isian yang sudah dikoreksi, selain itu None."""
    if df.empty:
        return "Tabel item masih kosong. Tambah minimal satu item."
    if (df["qty"] <= 0).any() or (df["harga_baris"] < 0).any():
        return "Jumlah item harus lebih dari 0 dan harga tidak boleh negatif."
    if total <= 0:
        return "Total struk harus lebih dari 0."
    if selesai == mulai:
        return "Jam lembur selesai tidak boleh sama dengan jam mulai."  # beda hari (lewat tengah malam) tetap boleh
    return None


S = st.session_state
S.setdefault("langkah", 1)
for k in KUNCI_FORM:  # Streamlit membuang nilai widget yang tidak tampil; ini menahannya saat pindah langkah
    if k in S:
        S[k] = S[k]


def ke(n: int) -> None:
    S.langkah = n


def navigasi(*tombol: tuple[str, int, bool]) -> None:
    """Deretan tombol pindah langkah di dasar kartu: (label, tujuan, utama)."""
    st.write("")
    for kol, (label, tujuan, utama) in zip(st.columns(len(tombol)), tombol):
        kol.button(label, key=f"nav_{S.langkah}_{tujuan}", on_click=ke, args=(tujuan,),
                   type="primary" if utama else "secondary", use_container_width=True)


st.title("Asisten audit reimburse makan lembur")
st.caption("Dari foto struk makan lembur ke keputusan klaim yang bisa dijelaskan.")

ada_struk = S.get("struk") is not None
ada_hasil = S.get("hasil") is not None

# ---- Penunjuk langkah (kiri ke kanan) ----
for kol, (n, judul, teknologi) in zip(st.columns(4), LANGKAH):
    tuntas = ada_struk if n == 1 else (ada_hasil and n in (2, 3))
    kol.button(
        f"{'✓ ' if tuntas else ''}{n} · {judul}", key=f"langkah_{n}", on_click=ke, args=(n,), use_container_width=True,
        type="primary" if S.langkah == n else "secondary", disabled=(n > 1 and not ada_hasil),
    )
    kol.caption(teknologi)

# ---- Langkah 1: DL ----
if S.langkah == 1:
    with st.container(border=True):
        st.markdown("#### 1 · Baca struk :blue-badge[DL]")
        st.caption("Model deep learning membaca foto struk dan mengisi tabel item. Koreksi bila ada yang salah baca.")
        a, b = st.columns(2)
        nama = a.text_input("Nama karyawan", "Karyawan 1", key="f_nama")
        tanggal = b.date_input("Tanggal makan", date.today(), key="f_tgl")
        c, d, e = st.columns(3)
        mulai = c.time_input("Lembur mulai", time(17, 0), key="f_mulai")
        selesai = d.time_input("Lembur selesai", time(20, 0), key="f_selesai")
        orang = e.number_input("Jumlah orang", min_value=1, max_value=50, value=1, key="f_orang")
        foto = st.file_uploader("Foto struk", type=["jpg", "jpeg", "png"])
        baca = st.button("Baca struk", type="primary")

        if baca:
            if foto is None:
                st.error("Pilih foto struk dulu.")
            elif masalah := cek_foto(foto.getvalue()):
                st.error(masalah)
            else:
                try:
                    with st.spinner("Model DL sedang membaca struk..."):
                        baru = baca_struk(foto.getvalue())
                except Exception:
                    # struk lama dibiarkan supaya koreksi yang sudah dikerjakan tidak hilang
                    st.error("Struk gagal dibaca. Coba foto yang lebih jelas: lurus, terang, dan seluruh struk terlihat.")
                else:
                    S.struk, S.foto = baru, foto.getvalue()
                    S.versi = S.get("versi", 0) + 1  # reset tabel dan angka koreksi
                    S.pop("hasil", None)
                    if not baru.items:
                        st.warning("Tidak ada item yang terbaca. Mungkin ini bukan struk makan. Isi tabel item secara manual atau unggah foto lain.")

        struk = S.get("struk")
        if struk:
            v = S.get("versi", 0)
            if S.get("foto"):
                with st.expander("Foto struk yang dibaca"):
                    st.image(S.foto, width=260)
            df = st.data_editor(
                pd.DataFrame([dataclasses.asdict(i) for i in struk.items], columns=["nama", "qty", "harga_baris"]),
                num_rows="dynamic", hide_index=True, key=f"items_{v}",
            ).dropna()
            k = st.columns(4)
            subtotal = k[0].number_input("Subtotal", value=struk.subtotal, step=1, key=f"sub_{v}")
            service = k[1].number_input("Service", value=struk.service, step=1, key=f"svc_{v}")
            pajak = k[2].number_input("Pajak", value=struk.pajak, step=1, key=f"pjk_{v}")
            total = k[3].number_input("Total", value=struk.total, step=1, key=f"tot_{v}")
            if st.button("Periksa klaim  →", type="primary"):
                if masalah := cek_isian(df, total, mulai, selesai):
                    st.error(masalah)
                else:
                    items = [Item(str(r.nama), int(r.qty), int(r.harga_baris)) for r in df.itertuples(index=False)]
                    form = FormKlaim(nama, tanggal.isoformat(), mulai.strftime("%H:%M"), selesai.strftime("%H:%M"), int(orang))
                    koreksi = Struk(items, subtotal, service, pajak, total)
                    try:
                        with st.spinner("Memeriksa klaim dan menyusun penjelasan..."):
                            S.hasil = periksa_klaim(koreksi, form)
                    except Exception:
                        S.pop("hasil", None)
                        st.error("Klaim gagal diperiksa. Coba lagi. Isian Anda masih tersimpan di atas.")
                    else:
                        S.struk, S.versi = koreksi, v + 1  # tabel di langkah 1 menampilkan hasil koreksi
                        S.data_klaim = {"form": form, "diajukan": total}
                        S.langkah = 2
                        st.rerun()
        if S.get("hasil") is not None:
            navigasi(("Lihat hasil pemeriksaan  →", 2, False))

# ---- Langkah 2 sampai 4 butuh hasil ----
if S.langkah > 1 and not ada_hasil:
    S.langkah = 1
    st.rerun()

if S.langkah > 1:
    hasil, penjelasan = S.hasil
    form, diajukan = S.data_klaim["form"], S.data_klaim["diajukan"]
    warna, label = STATUS[hasil.status]
    lolos = sum(p.hasil == "lolos" for p in hasil.pemeriksaan)

# ---- Langkah 2: ML + aturan ----
if S.langkah == 2:
    with st.container(border=True):
        st.markdown("#### 2 · Periksa klaim :violet-badge[ML + aturan]")
        st.caption("Model ML mengelompokkan item dan menandai pola janggal. Aturan memeriksa total, batas, dan lembur.")
        m = st.columns(3)
        m[0].caption("Keputusan")
        m[0].markdown(f"#### :{warna}[{label}]")
        m[1].metric("Disetujui", rupiah(hasil.nominal_disetujui))
        m[2].metric("Diajukan", rupiah(diajukan))
        st.markdown("\n".join(
            f"- :{WARNA.get(p.hasil, 'gray')}-badge[{p.hasil}] {teks_periksa(p)}"
            + (" · " + ", ".join(f"{k} {rupiah(v) if k in UANG else v}" for k, v in p.detail.items()) if p.detail else "")
            for p in hasil.pemeriksaan
        ))
        with st.expander("Kategori item (ML)"):
            st.dataframe(pd.DataFrame(list(hasil.kategori.items()), columns=["Item", "Kategori"]), hide_index=True)
        navigasi(("←  Koreksi struk", 1, False), ("Lanjut: jelaskan  →", 3, True))

# ---- Langkah 3: GenAI ----
if S.langkah == 3:
    with st.container(border=True):
        st.markdown("#### 3 · Jelaskan :orange-badge[GenAI]")
        st.caption("LLM + RAG kebijakan menjelaskan keputusan di atas. GenAI tidak mengubah keputusan atau nominal.")
        st.write(penjelasan.ringkasan)
        st.caption("Draf pesan ke karyawan")
        st.info(penjelasan.draf_pesan)
        st.caption("Tanya soal klaim ini. Klik salah satu contoh, atau ketik sendiri.")
        kolom = st.columns(2)
        for i, contoh in enumerate(CONTOH_TANYA):
            kolom[i % 2].button(contoh, key=f"contoh_{i}", on_click=S.__setitem__, args=("tanya", contoh), use_container_width=True)
        if pertanyaan := st.text_input("Pertanyaan", key="tanya", placeholder="Contoh: Kenapa nominal yang disetujui lebih kecil?"):
            st.write(answer(pertanyaan, hasil))
        navigasi(("←  Hasil pemeriksaan", 2, False), ("Lihat ringkasan  →", 4, True))

# ---- Langkah 4: Ringkasan ----
if S.langkah == 4:
    with st.container(border=True):
        st.markdown("#### 4 · Ringkasan klaim")
        st.caption(f"{form.nama} · makan {form.tanggal} · lembur {form.jam_mulai} sampai {form.jam_selesai} · {form.jumlah_orang} orang")
        m = st.columns(3)
        m[0].caption("Keputusan")
        m[0].markdown(f"#### :{warna}[{label}]")
        m[1].metric("Disetujui", rupiah(hasil.nominal_disetujui))
        m[2].metric("Diajukan", rupiah(diajukan))
        st.divider()
        a, b, c = st.columns(3)
        with a:
            st.markdown(":blue-badge[1 · DL]")
            st.caption("Struk dibaca")
            st.write(f"{len(S.struk.items)} item terbaca, total {rupiah(S.struk.total)}.")
        with b:
            st.markdown(":violet-badge[2 · ML + aturan]")
            st.caption("Klaim diperiksa")
            st.write(f"{lolos} dari {len(hasil.pemeriksaan)} pemeriksaan lolos.")
            for p in hasil.pemeriksaan:
                if p.hasil != "lolos":
                    st.markdown(f"- :{WARNA.get(p.hasil, 'gray')}-badge[{p.hasil}] {teks_periksa(p)}")
        with c:
            st.markdown(":orange-badge[3 · GenAI]")
            st.caption("Keputusan dijelaskan")
            st.write(penjelasan.ringkasan)
        st.caption("Draf pesan ke karyawan")
        st.code(penjelasan.draf_pesan, language=None, wrap_lines=True)
        navigasi(("←  Penjelasan", 3, False), ("Klaim baru", 0, False))

if S.langkah == 0:  # tombol "Klaim baru": bersihkan semua isian dan mulai dari awal
    S.clear()
    st.rerun()
