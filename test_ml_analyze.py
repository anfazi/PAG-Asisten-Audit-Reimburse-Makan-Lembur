"""Tes Fitur 2 (ML + aturan): `python test_ml_analyze.py` (atau pytest)."""
import math

import pandas as pd

from features.ml_analyze import (BATAS_PER_ORANG, DATA, MIN_JAM_LEMBUR, analyze, baca_csv, bersihkan,
                                 cek_ada_lembur, cek_batas_per_orang, cek_item_terlarang, cek_klaim_ganda,
                                 cek_pola_janggal, cek_total_cocok, fitur_klaim, hitung_nominal, kata_kunci,
                                 kategorikan, muat_model_kategori, muat_model_pola, tentukan_status)
from schemas import FormKlaim, Item, Struk

# Struk contoh CORD dari rancangan: 261.000 + 15.660 + 27.666 = 304.326
CONTOH = Struk(
    items=[
        Item("BLACK PEPPER MEATBALL", 1, 76500),
        Item("QUARTO FORMANGGI PASTA", 1, 82500),
        Item("GREEN TEA WITH CRUMBLE", 1, 56000),
        Item("ORIGINAL BREWED TEA", 2, 46000),
    ],
    subtotal=261000,
    service=15660,
    pajak=27666,
    total=304326,
)


def form(jumlah_orang: int = 1) -> FormKlaim:
    # 18 Des: tanggal demo, pasti ada lembur 3 jam di data sintetis dan belum ada klaim
    return FormKlaim("Karyawan 1", "2026-12-18", "17:00", "20:00", jumlah_orang)


def struk_dengan_total(total: int) -> Struk:
    return Struk(CONTOH.items, CONTOH.subtotal, CONTOH.service, CONTOH.pajak, total)


# ---- total_cocok ----
def test_total_cocok_struk_contoh():
    p = cek_total_cocok(CONTOH)
    assert (p.nama, p.hasil) == ("total_cocok", "lolos")


def test_total_cocok_selisih_pembulatan_lolos():
    assert cek_total_cocok(struk_dengan_total(304326 + 74)).hasil == "lolos"


def test_total_tidak_cocok_gagal():
    p = cek_total_cocok(struk_dengan_total(309326))
    assert p.hasil == "gagal"
    assert p.detail["selisih"] == 5000


# ---- batas_per_orang ----
def test_batas_struk_contoh_melebihi():
    p = cek_batas_per_orang(CONTOH, form(1))
    assert (p.nama, p.hasil) == ("batas_per_orang", "melebihi")
    assert p.detail == {"batas": BATAS_PER_ORANG, "diajukan": 304326}


def test_batas_dikali_jumlah_orang():
    p = cek_batas_per_orang(CONTOH, form(5))  # batas 375.000 > 304.326
    assert p.hasil == "lolos"
    assert p.detail["batas"] == 5 * BATAS_PER_ORANG


def test_batas_tepat_sama_lolos():
    assert cek_batas_per_orang(struk_dengan_total(BATAS_PER_ORANG), form(1)).hasil == "lolos"


# ---- analyze() memakai kedua aturan ----
def test_analyze_struk_contoh():
    hasil = analyze(CONTOH, form(1))
    cek = {p.nama: p for p in hasil.pemeriksaan}
    assert cek["total_cocok"].hasil == "lolos"
    assert cek["batas_per_orang"].hasil == "melebihi"
    assert hasil.nominal_disetujui == BATAS_PER_ORANG  # disetujui sebagian sampai batas


def test_analyze_memakai_aturan_bukan_stub():
    hasil = analyze(struk_dengan_total(309326), form(5))
    cek = {p.nama: p for p in hasil.pemeriksaan}
    assert cek["total_cocok"].hasil == "gagal"
    assert cek["batas_per_orang"].hasil == "lolos"
    assert hasil.nominal_disetujui == 309326  # di bawah batas: disetujui penuh


def test_analyze_berisi_ada_lembur_dan_klaim_ganda():
    nama = {p.nama for p in analyze(CONTOH, form(1)).pemeriksaan}
    assert {"ada_lembur", "klaim_ganda"} <= nama


# ---- ada_lembur (tabel kecil, tidak butuh berkas data) ----
LEMBUR = pd.DataFrame({
    "karyawan": ["Karyawan 1", "Karyawan 1", "Karyawan 2"],
    "tanggal": ["2026-12-10", "2026-12-11", "2026-12-12"],
    "jam_mulai": ["17:00", "17:00", "17:00"],
    "jam_selesai": ["20:00", "18:30", "20:00"],
    "durasi_jam": [3.0, 1.5, 3.0],
})


def form_tgl(tanggal: str, nama: str = "Karyawan 1") -> FormKlaim:
    return FormKlaim(nama, tanggal, "17:00", "20:00", 1)


def test_lembur_ada_dan_cukup_lolos():
    p = cek_ada_lembur(form_tgl("2026-12-10"), LEMBUR)
    assert (p.nama, p.hasil) == ("ada_lembur", "lolos")
    assert p.detail["durasi_jam"] == 3.0


def test_lembur_tidak_ada_gagal():
    p = cek_ada_lembur(form_tgl("2026-12-09"), LEMBUR)
    assert p.hasil == "gagal"
    assert p.detail["durasi_jam"] == 0


def test_lembur_kurang_dari_minimal_gagal():
    p = cek_ada_lembur(form_tgl("2026-12-11"), LEMBUR)
    assert p.hasil == "gagal"
    assert p.detail == {"durasi_jam": 1.5, "minimal_jam": MIN_JAM_LEMBUR}


def test_lembur_karyawan_lain_tidak_dihitung():
    assert cek_ada_lembur(form_tgl("2026-12-12"), LEMBUR).hasil == "gagal"


def test_lembur_tanpa_data_tetap_jalan():
    p = cek_ada_lembur(form_tgl("2026-12-10"), None)
    assert p.hasil == "lolos" and "catatan" in p.detail


# ---- klaim_ganda (tabel kecil) ----
RIWAYAT = pd.DataFrame({
    "id_klaim": ["K0001", "K0002"],
    "karyawan": ["Karyawan 1", "Karyawan 2"],
    "tanggal": ["2026-12-01", "2026-12-02"],
    "total": [120000, 304326],
})


def test_klaim_tanggal_sama_gagal():
    p = cek_klaim_ganda(struk_dengan_total(50000), form_tgl("2026-12-01"), RIWAYAT)
    assert (p.nama, p.hasil) == ("klaim_ganda", "gagal")
    assert p.detail == {"id_klaim": "K0001", "alasan": "tanggal_sama"}


def test_klaim_total_sama_gagal():
    p = cek_klaim_ganda(struk_dengan_total(120000), form_tgl("2026-12-05"), RIWAYAT)
    assert p.detail == {"id_klaim": "K0001", "alasan": "total_sama"}


def test_klaim_total_sama_karyawan_lain_lolos():
    # total kecil sering sama secara kebetulan, jadi hanya dibandingkan dengan klaim karyawan itu
    assert cek_klaim_ganda(CONTOH, form_tgl("2026-12-05"), RIWAYAT).hasil == "lolos"


def test_klaim_baru_lolos():
    assert cek_klaim_ganda(struk_dengan_total(50000), form_tgl("2026-12-05"), RIWAYAT).hasil == "lolos"


def test_klaim_tanpa_data_tetap_jalan():
    p = cek_klaim_ganda(CONTOH, form_tgl("2026-12-01"), None)
    assert p.hasil == "lolos" and "catatan" in p.detail


# ---- uji pada data sintetis (dilewati bila berkas data/ tidak ada) ----
def _sintetis():
    lembur, riwayat = baca_csv("lembur_sintetis.csv"), baca_csv("riwayat_klaim.csv")
    if lembur is None or riwayat is None:
        print(f"  (lewati uji data sintetis: berkas tidak ada di {DATA})")
    return lembur, riwayat


def _form_dari(r) -> FormKlaim:
    return FormKlaim(r.karyawan, r.tanggal, "17:00", "20:00", int(r.jumlah_orang))


def test_sintetis_ada_lembur():
    lembur, riwayat = _sintetis()
    if lembur is None:
        return
    for r in riwayat.itertuples():
        hasil = cek_ada_lembur(_form_dari(r), lembur).hasil
        harapan = "gagal" if r.jenis_anomali == "tanpa_lembur" else "lolos"
        assert hasil == harapan, (r.id_klaim, r.jenis_anomali, hasil)


def test_sintetis_klaim_ganda():
    lembur, riwayat = _sintetis()
    if riwayat is None:
        return
    normal = riwayat[riwayat["anomali"] == 0]
    for r in riwayat.itertuples():
        ganda = str(r.jenis_anomali).startswith("klaim_ganda")
        if not ganda and r.anomali:
            continue  # anomali lain bukan urusan aturan ini
        # klaim ganda dicek terhadap seluruh riwayat lain; klaim normal terhadap klaim normal lain
        lain = (riwayat if ganda else normal).query("id_klaim != @r.id_klaim")
        struk = Struk([], r.total, 0, 0, r.total)
        hasil = cek_klaim_ganda(struk, _form_dari(r), lain).hasil
        assert hasil == ("gagal" if ganda else "lolos"), (r.id_klaim, r.jenis_anomali, hasil)


# ---- pola_janggal (Isolation Forest) ----
def test_fitur_klaim():
    f = fitur_klaim(total=100000, porsi=4, jumlah_item=2, jumlah_orang=2)
    assert list(f) == ["log_total", "log_porsi", "jumlah_item", "log_per_orang"]
    assert abs(f["log_per_orang"] - math.log(50000)) < 1e-9


def test_fitur_klaim_nilai_nol_aman():
    f = fitur_klaim(total=0, porsi=0, jumlah_item=0, jumlah_orang=0)  # struk kosong tidak boleh error
    assert all(v == v for v in f.values())  # bukan NaN


def test_pola_tanpa_model_tetap_jalan():
    p = cek_pola_janggal(CONTOH, form(1), None)
    assert p.nama == "pola_janggal" and p.hasil == "lolos" and "catatan" in p.detail


def _model():
    m = muat_model_pola()
    if m is None:
        print("  (lewati uji Isolation Forest: models/pola_janggal.joblib belum ada)")
    return m


def test_pola_klaim_wajar_lolos():
    m = _model()
    if m is None:
        return
    struk = Struk([Item("NASI GORENG", 1, 40000), Item("ES TEH", 1, 5000)], 45000, 0, 0, 45000)
    p = cek_pola_janggal(struk, form(1), m)
    assert p.hasil == "lolos" and 0 < p.detail["skor"] < p.detail["ambang"]


def test_pola_total_ekstrem_janggal():
    m = _model()
    if m is None:
        return
    struk = Struk([Item("PAKET", 1, 5_000_000)], 5_000_000, 0, 0, 5_000_000)
    p = cek_pola_janggal(struk, form(1), m)
    assert p.hasil == "janggal" and p.detail["skor"] > p.detail["ambang"]


def _struk_klaim(b) -> Struk:
    """Struk dengan total, porsi, dan jumlah item yang sama dengan satu baris riwayat."""
    n = int(b.jumlah_item)
    items = [Item(f"ITEM {i}", 1, 0) for i in range(n - 1)] + [Item("ITEM", max(int(b.porsi) - n + 1, 1), 0)]
    return Struk(items, int(b.total), 0, 0, int(b.total))


def test_sintetis_pola_janggal():
    m, (_, riwayat) = _model(), _sintetis()
    if m is None or riwayat is None:
        return
    r = riwayat.fillna({"jenis_anomali": ""})
    def hasil(baris):
        return cek_pola_janggal(_struk_klaim(baris), _form_dari(baris), m).hasil
    normal = [hasil(b) for b in r[r["anomali"] == 0].itertuples()]
    tinggi = [hasil(b) for b in r[r["jenis_anomali"] == "total_tinggi"].itertuples()]
    assert all(h == "janggal" for h in tinggi)
    assert normal.count("janggal") / len(normal) <= 0.05  # paling banyak 5% klaim wajar ditandai


# ---- kategori item + item_terlarang ----
def test_bersihkan_sama_dengan_notebook():
    assert bersihkan("1244-Plastik Tentengan Sedang") == "plastik tentengan sedang"
    assert bersihkan("DarkBeer0.5L") == "darkbeer l"
    assert bersihkan("  ES TEH   MANIS ") == "es teh manis"


def test_kata_kunci():
    assert kata_kunci("BIR BINTANG BOTOL ( )") == "terlarang"
    assert kata_kunci("DarkBeer0.3L") == "terlarang"
    assert kata_kunci("Chum Churum") == "terlarang"
    assert kata_kunci("A&W ROOT BEER") is None  # bukan alkohol, diserahkan ke model
    assert kata_kunci("PLASTIK TENTENG") == "lainnya"
    assert kata_kunci("TAKE AWAY CHARGE") == "lainnya"
    assert kata_kunci("NASI GORENG") is None


def test_kategorikan_tanpa_model_pakai_kata_kunci():
    kat = kategorikan([Item("BIR BINTANG", 1, 50000), Item("MIKA KECIL", 1, 1000), Item("NASI GORENG", 1, 25000)], None)
    assert kat == {"BIR BINTANG": ("terlarang", "kata kunci"), "MIKA KECIL": ("lainnya", "kata kunci"),
                   "NASI GORENG": ("makanan", "bawaan")}


def test_item_terlarang_kata_kunci_gagal():
    p = cek_item_terlarang({"BIR BINTANG": ("terlarang", "kata kunci"), "SABUN": ("terlarang", "model"),
                            "NASI GORENG": ("makanan", "model")})
    assert (p.nama, p.hasil) == ("item_terlarang", "gagal")
    assert p.detail == {"item": "BIR BINTANG, SABUN", "sumber": "kata kunci"}


def test_item_terlarang_hanya_model_perlu_ditinjau():
    p = cek_item_terlarang({"SABUN MANDI": ("terlarang", "model"), "NASI GORENG": ("makanan", "model")})
    assert p.hasil == "janggal"  # recall/precision model terlarang rendah, jadi ditinjau, bukan ditolak
    assert p.detail == {"item": "SABUN MANDI", "sumber": "model"}


def test_item_terlarang_tidak_ada_lolos():
    assert cek_item_terlarang({"NASI GORENG": ("makanan", "model")}).hasil == "lolos"


def test_kategorikan_dengan_model():
    m = muat_model_kategori()
    if m is None:
        print("  (lewati uji model kategori: models/kategori_item.joblib belum ada)")
        return
    items = [Item(n, 1, 10000) for n in ["NASI GORENG", "ES TEH MANIS", "BIR BINTANG", "PLASTIK KECIL", "SABUN MANDI"]]
    kat = {n: k for n, (k, _) in kategorikan(items, m).items()}
    assert kat == {"NASI GORENG": "makanan", "ES TEH MANIS": "minuman", "BIR BINTANG": "terlarang",
                   "PLASTIK KECIL": "lainnya", "SABUN MANDI": "terlarang"}


def test_analyze_struk_contoh_tanpa_item_terlarang():
    hasil = analyze(CONTOH, form(1))
    assert set(hasil.kategori) == {i.nama for i in CONTOH.items}
    assert set(hasil.kategori.values()) <= {"makanan", "minuman", "terlarang", "lainnya"}
    assert {p.nama: p for p in hasil.pemeriksaan}["item_terlarang"].hasil == "lolos"


def test_analyze_bir_ditandai():
    struk = Struk([Item("NASI GORENG", 1, 25000), Item("BIR BINTANG", 1, 45000)], 70000, 0, 0, 70000)
    hasil = analyze(struk, form(1))
    assert hasil.kategori["BIR BINTANG"] == "terlarang"
    assert {p.nama: p for p in hasil.pemeriksaan}["item_terlarang"].hasil == "gagal"


# ---- status dan nominal ----
from schemas import Pemeriksaan  # noqa: E402

SEMUA = ["total_cocok", "ada_lembur", "batas_per_orang", "item_terlarang", "pola_janggal", "klaim_ganda"]


def periksa(**tidak_lolos) -> list[Pemeriksaan]:
    return [Pemeriksaan(n, tidak_lolos.get(n, "lolos")) for n in SEMUA]


def test_status_semua_lolos_disetujui():
    assert tentukan_status(periksa()) == "disetujui"


def test_status_tanpa_lembur_ditolak():
    assert tentukan_status(periksa(ada_lembur="gagal")) == "ditolak"


def test_status_item_terlarang_pasti_ditolak():
    # ditolak menang atas perlu_review
    assert tentukan_status(periksa(item_terlarang="gagal", batas_per_orang="melebihi")) == "ditolak"


def test_status_perlu_review():
    for kasus in [{"batas_per_orang": "melebihi"}, {"pola_janggal": "janggal"}, {"klaim_ganda": "gagal"},
                  {"item_terlarang": "janggal"}, {"total_cocok": "gagal"}]:
        assert tentukan_status(periksa(**kasus)) == "perlu_review", kasus


def test_nominal():
    assert hitung_nominal("ditolak", 50000, 75000) == 0
    assert hitung_nominal("disetujui", 50000, 75000) == 50000
    assert hitung_nominal("perlu_review", 304326, 75000) == 75000  # usulan bila peninjau menyetujui
    assert hitung_nominal("perlu_review", 50000, 75000) == 50000


def test_analyze_status_struk_contoh():
    hasil = analyze(CONTOH, form(1))  # melebihi batas
    assert hasil.status == "perlu_review" and hasil.nominal_disetujui == BATAS_PER_ORANG


def test_analyze_status_disetujui():
    struk = Struk([Item("NASI GORENG SPESIAL", 2, 50000), Item("AYAM BAKAR", 1, 30000),
                   Item("ES TEH MANIS", 2, 20000)], 100000, 0, 10000, 110000)
    hasil = analyze(struk, form(2))
    assert hasil.status == "disetujui" and hasil.nominal_disetujui == 110000


def test_analyze_status_ditolak_tanpa_lembur():
    if baca_csv("lembur_sintetis.csv") is None:
        return
    struk = Struk([Item("NASI GORENG", 1, 25000), Item("ES TEH MANIS", 1, 10000)], 35000, 0, 3500, 38500)
    hasil = analyze(struk, FormKlaim("Karyawan 1", "2026-12-17", "17:00", "20:00", 1))
    assert hasil.status == "ditolak" and hasil.nominal_disetujui == 0


def test_analyze_status_bir_ditolak():
    struk = Struk([Item("NASI GORENG", 1, 25000), Item("BIR BINTANG", 1, 45000)], 70000, 0, 0, 70000)
    hasil = analyze(struk, form(1))
    assert hasil.status == "ditolak" and hasil.nominal_disetujui == 0


if __name__ == "__main__":
    tes = [f for n, f in sorted(globals().items()) if n.startswith("test_")]
    for f in tes:
        f()
    print(f"OK ({len(tes)} tes)")
