"""Mode demo (MODE_DEMO=1): hasil tetap untuk tiga skenario, bukan keluaran model asli.
Skenario dipilih di sidebar. Isi mengikuti docs/skenario_demo.md. Tidak menyentuh features/."""
import os

import streamlit as st

from features import genai_explain
from schemas import FormKlaim, HasilAnalisis, Item, Pemeriksaan, Penjelasan, Struk

NAMA_SKENARIO = ["Perlu review", "Disetujui", "Ditolak"]

STRUK = {
    "Perlu review": Struk(
        [Item("BLACK PEPPER MEATBALL", 1, 76500), Item("QUARTO FORMANGGI PASTA", 1, 82500),
         Item("GREEN TEA WITH CRUMBLE", 1, 56000), Item("ORIGINAL BREWED TEA", 2, 46000)],
        261000, 15660, 27666, 304326),
    "Disetujui": Struk(
        [Item("NASI GORENG SPESIAL", 2, 50000), Item("AYAM BAKAR", 1, 30000), Item("ES TEH MANIS", 2, 20000)],
        100000, 0, 10000, 110000),
    "Ditolak": Struk([Item("NASI GORENG", 1, 25000), Item("ES TEH MANIS", 1, 10000)], 35000, 0, 3500, 38500),
}
L = "lolos"
PERIKSA = {
    "Perlu review": lambda b, t: ("perlu_review", [("total_cocok", L), ("ada_lembur", L), ("batas_per_orang", "melebihi"),
                                                    ("item_terlarang", L), ("pola_janggal", "janggal")], min(t, b)),
    "Disetujui": lambda b, t: ("disetujui", [(n, L) for n in ("total_cocok", "ada_lembur", "batas_per_orang",
                                                                "item_terlarang", "pola_janggal", "klaim_ganda")], t),
    "Ditolak": lambda b, t: ("ditolak", [("total_cocok", L), ("ada_lembur", "gagal"), ("batas_per_orang", L),
                                          ("item_terlarang", L)], 0),
}
RINGKASAN = {
    "perlu_review": "Total melebihi batas per orang (Pasal 2) dan polanya janggal, jadi dipotong ke batas dan ditinjau.",
    "disetujui": "Semua pemeriksaan lolos, nominal disetujui sama dengan total struk.",
    "ditolak": "Tidak ada catatan lembur pada tanggal itu (Pasal 1), jadi klaim ditolak.",
}


def _skenario() -> str:
    return st.session_state.get("demo_skenario", NAMA_SKENARIO[0])


def pilih_skenario():
    # untuk merekam video tanpa menyentuh sidebar: ?skenario=Ditolak atau variabel DEMO_SKENARIO
    awal = st.query_params.get("skenario", os.getenv("DEMO_SKENARIO", NAMA_SKENARIO[0]))
    if awal not in NAMA_SKENARIO:
        awal = NAMA_SKENARIO[0]
    st.sidebar.selectbox("Skenario demo (MODE_DEMO)", NAMA_SKENARIO, index=NAMA_SKENARIO.index(awal), key="demo_skenario")
    st.sidebar.caption("Hasil tetap, bukan keluaran model asli.")


def baca_struk(image_bytes: bytes) -> Struk:
    return STRUK[_skenario()]


def periksa_klaim(struk: Struk, form: FormKlaim) -> tuple[HasilAnalisis, Penjelasan]:
    batas = 75000 * form.jumlah_orang
    status, rows, nominal = PERIKSA[_skenario()](batas, struk.total)
    detail = {"batas_per_orang": {"batas": batas, "diajukan": struk.total}, "pola_janggal": {"skor": 0.81}}
    hasil = HasilAnalisis(
        {i.nama: "makanan" for i in struk.items},
        [Pemeriksaan(n, h, detail.get(n, {})) for n, h in rows], status, nominal)
    rp = f"Rp{nominal:,}".replace(",", ".")
    return hasil, Penjelasan(
        f"[DEMO] Status: {status}. Nominal disetujui {rp}. {RINGKASAN[status]}",
        f"[DEMO] Halo {form.nama}, {RINGKASAN[status]}")


def answer(pertanyaan: str, hasil: HasilAnalisis) -> str:
    q = pertanyaan.lower()
    if "kenapa" in q or "disetujui" in q:
        return "[DEMO] " + RINGKASAN[hasil.status]
    return genai_explain.answer(pertanyaan, hasil)
