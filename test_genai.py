"""Tes Fitur 3 tanpa API dan tanpa model embedding: `python test_genai.py` (atau pytest)."""
import json
from unittest.mock import patch

from features import genai_explain as g
from features.ml_analyze import BATAS_PER_ORANG, analyze
from schemas import FormKlaim, Item, Struk

FORM = FormKlaim("Karyawan 1", "2026-10-07", "18:00", "21:30", 1)  # punya catatan lembur di data/lembur_sintetis.csv
STRUK = Struk(  # struk CORD; total jauh di atas batas, jadi hasil ML: perlu review, nominal dipotong ke batas
    items=[Item("BLACK PEPPER MEATBALL", 1, 76500), Item("QUARTO FORMANGGI PASTA", 1, 82500),
           Item("GREEN TEA WITH CRUMBLE", 1, 56000), Item("ORIGINAL BREWED TEA", 2, 46000)],
    subtotal=261000, service=15660, pajak=27666, total=304326,
)
HASIL = analyze(STRUK, FORM)
BAIK = "Klaim perlu review. Disetujui Rp75.000 dari Rp304.326 karena melebihi batas (Pasal 2)."


def _explain(ringkasan, draf="Halo Rekan, " + BAIK):
    jawaban = json.dumps({"ringkasan": ringkasan, "draf_pesan": draf})
    with patch.object(g, "_ada_kunci", lambda: True), patch.object(g, "cari_pasal", lambda q, k=3: [2, 7]), \
         patch.object(g, "_llm", lambda *a: jawaban):
        return g.explain(HASIL, STRUK, FORM)


def _answer(pertanyaan, llm):
    with patch.object(g, "_ada_kunci", lambda: True), patch.object(g, "cari_pasal", lambda q, k=3: [2, 7, 1]), \
         patch.object(g, "_llm", llm):
        return g.answer(pertanyaan, HASIL)


def test_kebijakan():
    assert list(g.muat_pasal()) == list(range(1, 9))
    assert g.rupiah(BATAS_PER_ORANG) in g.muat_pasal()[2], "batas di kebijakan beda dengan ml_analyze.py"


def test_explain():
    cadangan = g._penjelasan_cadangan(HASIL, STRUK, FORM)
    bagus = _explain(BAIK)
    assert bagus.ringkasan == BAIK and bagus.draf_pesan == f"Halo Karyawan 1,\n\n{BAIK}"
    assert _explain(BAIK.replace("75.000", "80.000")) == cadangan  # nominal karangan
    assert _explain(BAIK.replace("Pasal 2", "Pasal 9")) == cadangan  # pasal karangan
    assert _explain(BAIK.replace("perlu review", "disetujui")) == cadangan  # status berubah
    assert "Rp75.000" in cadangan.ringkasan and "Pasal 2" in cadangan.ringkasan


def test_answer():
    def gagal(*a):
        raise RuntimeError("429 kuota habis")

    assert _answer("Untuk 3 orang berapa?", lambda *a: "Rp225.000 (Pasal 2).") == "Rp225.000 (Pasal 2)."
    assert "tidak tersedia" in _answer("Berapa batasnya?", lambda *a: "Rp90.000 (Pasal 2).")
    pesan = _answer("Berapa batasnya?", gagal)
    assert "tidak tersedia" in pesan and "Rp75.000" in pesan and "429" not in pesan


if __name__ == "__main__":
    test_kebijakan()
    test_explain()
    test_answer()
    print("OK")
