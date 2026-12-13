"""Tes ujung ke ujung untuk cangkang: `python test_pipeline.py` (atau pytest)."""
from features.genai_explain import answer
from pipeline import baca_struk, periksa_klaim
from schemas import FormKlaim

FORM = FormKlaim("Karyawan 1", "2026-12-10", "17:00", "20:00", 1)


def test_alur_lengkap():
    struk = baca_struk(b"")
    assert struk.items and struk.total > 0
    hasil, penjelasan = periksa_klaim(struk, FORM)
    assert hasil.status in {"disetujui", "perlu_review", "ditolak"}
    assert 0 <= hasil.nominal_disetujui <= struk.total
    assert set(hasil.kategori) == {i.nama for i in struk.items}
    assert penjelasan.ringkasan and penjelasan.draf_pesan
    assert answer("Kenapa klaim ini hanya disetujui sebagian?", hasil)


if __name__ == "__main__":
    test_alur_lengkap()
    print("OK")
