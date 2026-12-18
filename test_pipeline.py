"""Tes ujung ke ujung dengan Donut, ML, dan GenAI asli: `python test_pipeline.py` (atau pytest).
Lambat di CPU (memuat Donut). Tanpa GEMINI_API_KEY, penjelasan memakai teks cadangan GenAI."""
import io

from PIL import Image, ImageDraw

from features.genai_explain import answer
from pipeline import baca_struk, periksa_klaim
from schemas import FormKlaim

FORM = FormKlaim("Karyawan 1", "2026-10-07", "18:00", "21:30", 1)


def foto_struk() -> bytes:
    img = Image.new("RGB", (640, 960), "white")
    d = ImageDraw.Draw(img)
    for i, baris in enumerate(["WARUNG CONTOH", "NASI GORENG 2   50.000", "ES TEH 2   20.000",
                               "SUBTOTAL 70.000", "PAJAK 7.000", "TOTAL 77.000"]):
        d.text((40, 60 + i * 50), baris, fill="black")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def test_alur_lengkap():
    struk = baca_struk(foto_struk())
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
