"""UI Streamlit (Anggota 4). Jalankan: streamlit run app.py"""
import dataclasses
from datetime import date, time

import pandas as pd
import streamlit as st

from features.genai_explain import answer
from pipeline import baca_struk, periksa_klaim
from schemas import FormKlaim, Item, Struk

st.set_page_config(page_title="Asisten audit reimburse uang makan lembur", layout="centered")
st.markdown("<style>.block-container{padding-top:2rem;max-width:880px}</style>", unsafe_allow_html=True)

rupiah = lambda n: f"Rp{int(n):,}".replace(",", ".")
STATUS = {"disetujui": ("green", "Disetujui"), "perlu_review": ("orange", "Perlu review"), "ditolak": ("red", "Ditolak")}
WARNA = {"lolos": "green", "melebihi": "orange", "janggal": "orange", "gagal": "red"}
NAMA = {
    "total_cocok": "Total struk cocok",
    "ada_lembur": "Ada catatan lembur",
    "batas_per_orang": "Dalam batas per orang",
    "item_terlarang": "Tidak ada item terlarang",
    "pola_janggal": "Pola klaim wajar",
    "klaim_ganda": "Bukan klaim ganda",
}
UANG = {"batas", "diajukan"}

st.title("Asisten audit reimburse uang makan lembur")
st.caption("Dari foto struk makan lembur ke keputusan klaim yang bisa dijelaskan.")
st.markdown(":blue-badge[1 · DL] baca struk   →   :violet-badge[2 · ML] periksa klaim   →   :orange-badge[3 · GenAI] jelaskan")

# ---- 1. DL ----
with st.container(border=True):
    st.markdown("#### 1 · Baca struk :blue-badge[DL]")
    st.caption("Model deep learning membaca foto struk dan mengisi tabel item. Koreksi bila ada yang salah baca.")
    with st.form("klaim", border=False):
        a, b = st.columns(2)
        nama = a.text_input("Nama karyawan", "Karyawan 1")
        tanggal = b.date_input("Tanggal makan", date.today())
        c, d, e = st.columns(3)
        mulai = c.time_input("Lembur mulai", time(17, 0))
        selesai = d.time_input("Lembur selesai", time(20, 0))
        orang = e.number_input("Jumlah orang", min_value=1, max_value=50, value=1)
        foto = st.file_uploader("Foto struk", type=["jpg", "jpeg", "png"])
        baca = st.form_submit_button("Baca struk", type="primary")

    if baca:
        if foto is None:
            st.error("Pilih foto struk dulu.")
        else:
            st.session_state.struk = baca_struk(foto.getvalue())
            st.session_state.pop("hasil", None)

    struk = st.session_state.get("struk")
    if struk:
        df = st.data_editor(
            pd.DataFrame([dataclasses.asdict(i) for i in struk.items]), num_rows="dynamic", hide_index=True, key="items"
        ).dropna()
        k = st.columns(4)
        subtotal = k[0].number_input("Subtotal", value=struk.subtotal, step=1)
        service = k[1].number_input("Service", value=struk.service, step=1)
        pajak = k[2].number_input("Pajak", value=struk.pajak, step=1)
        total = k[3].number_input("Total", value=struk.total, step=1)
        if st.button("Periksa klaim", type="primary"):
            items = [Item(str(r.nama), int(r.qty), int(r.harga_baris)) for r in df.itertuples(index=False)]
            form = FormKlaim(nama, tanggal.isoformat(), mulai.strftime("%H:%M"), selesai.strftime("%H:%M"), int(orang))
            st.session_state.hasil = periksa_klaim(Struk(items, subtotal, service, pajak, total), form)
            st.session_state.diajukan = total

pasangan = st.session_state.get("hasil")
if pasangan:
    hasil, penjelasan = pasangan
    warna, label = STATUS[hasil.status]

    # ---- 2. ML + aturan ----
    with st.container(border=True):
        st.markdown("#### 2 · Periksa klaim :violet-badge[ML + aturan]")
        st.caption("Model ML mengelompokkan item dan menandai pola janggal. Aturan memeriksa total, batas, dan lembur.")
        m = st.columns(3)
        m[0].caption("Keputusan")
        m[0].markdown(f"#### :{warna}[{label}]")
        m[1].metric("Disetujui", rupiah(hasil.nominal_disetujui))
        m[2].metric("Diajukan", rupiah(st.session_state.diajukan))
        st.markdown("\n".join(
            f"- :{WARNA.get(p.hasil, 'gray')}-badge[{p.hasil}] {NAMA.get(p.nama, p.nama)}"
            + (" · " + ", ".join(f"{k} {rupiah(v) if k in UANG else v}" for k, v in p.detail.items()) if p.detail else "")
            for p in hasil.pemeriksaan
        ))
        with st.expander("Kategori item (ML)"):
            st.dataframe(pd.DataFrame(list(hasil.kategori.items()), columns=["Item", "Kategori"]), hide_index=True)

    # ---- 3. GenAI ----
    with st.container(border=True):
        st.markdown("#### 3 · Jelaskan :orange-badge[GenAI]")
        st.caption("LLM + RAG kebijakan menjelaskan keputusan di atas. GenAI tidak mengubah keputusan atau nominal.")
        st.write(penjelasan.ringkasan)
        st.caption("Draf pesan ke karyawan")
        st.info(penjelasan.draf_pesan)
        if pertanyaan := st.text_input("Tanya soal klaim ini", placeholder="Contoh: Kenapa disetujui sebagian?"):
            st.write(answer(pertanyaan, hasil))
