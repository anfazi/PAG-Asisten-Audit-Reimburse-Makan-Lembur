"""Tes Fitur 1 (DL) tanpa torch: `py -m pytest test_dl.py` atau `py test_dl.py`."""
from features.dl_cord import evaluasi, jenis_kesalahan, parse_harga, parse_ke_struk, parse_qty
from features.dl_extract import extract
from schemas import Item, Struk

def contoh_struk() -> Struk:
    """Struk CORD sebagai data uji (bukan pengganti DL)."""
    return Struk(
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


# gt_parse struk contoh CORD di dokumen rancangan (formatnya sama dengan keluaran Donut)
GT_CONTOH = {
    "menu": [
        {"nm": "BLACK PEPPER MEATBALL", "cnt": "1", "price": "76,500"},
        {"nm": "QUARTO FORMANGGI PASTA", "cnt": "1", "price": "82,500"},
        {"nm": "GREEN TEA WITH CRUMBLE", "cnt": "1", "price": "56,000"},
        {"nm": "ORIGINAL BREWED TEA", "cnt": "2", "unitprice": "23,000", "price": "46,000"},
    ],
    "sub_total": {"subtotal_price": "261,000", "service_price": "15,660", "tax_price": "27,666"},
    "total": {"total_price": "304,326", "cashprice": "310,000", "changeprice": "5,674"},
}


def test_parse_harga():
    assert parse_harga("76,500") == 76500
    assert parse_harga("76.500") == 76500
    assert parse_harga("Rp 15.660") == 15660
    assert parse_harga("52,000.00") == 52000
    assert parse_harga("52.000,00") == 52000
    assert parse_harga("1,250,000") == 1250000
    assert parse_harga("-5,000") == -5000
    assert parse_harga("@23,000") == 23000
    assert parse_harga("500") == 500
    assert parse_harga("") is None
    assert parse_harga(None) is None
    assert parse_harga("abc") is None


def test_parse_qty():
    assert parse_qty("2") == 2
    assert parse_qty("2x") == 2
    assert parse_qty("x3") == 3
    assert parse_qty("1.00") == 1
    assert parse_qty(None) == 1
    assert parse_qty("") == 1


def test_parse_ke_struk_contoh_sama_dengan_stub():
    assert parse_ke_struk(GT_CONTOH) == contoh_struk()


def test_parse_ke_struk_bentuk_donut_yang_tidak_rapi():
    # satu item (dict, bukan list), nama berupa list, harga hanya harga satuan, subtotal dan total kosong
    keluaran = {
        "menu": {"nm": ["NASI", "GORENG"], "cnt": "2x", "unitprice": "25.000",
                 "sub": {"nm": "TELUR", "price": "5.000"}},
        "sub_total": {"tax_price": "5,500"},
    }
    s = parse_ke_struk(keluaran)
    assert s.items == [Item("NASI GORENG", 2, 50000), Item("TELUR", 1, 5000)]
    assert (s.subtotal, s.service, s.pajak, s.total) == (55000, 0, 5500, 60500)


def test_parse_ke_struk_kosong():
    s = parse_ke_struk({})
    assert s.items == [] and s.total == 0
    assert parse_ke_struk(None).items == []


def test_evaluasi_sempurna_dan_sebagian():
    acuan = [contoh_struk(), contoh_struk()]
    m = evaluasi(acuan, acuan)
    assert m["semua_field_cocok"] == 1.0 and m["item"]["f1"] == 1.0

    salah = contoh_struk()
    salah.total = 304000  # angka salah baca
    salah.items = salah.items[:3]  # item terlewat
    m = evaluasi([contoh_struk(), salah], acuan)
    assert m["total_cocok"] == 0.5 and m["subtotal_cocok"] == 1.0
    assert m["item"]["precision"] == 1.0
    assert m["item"]["recall"] == 7 / 8
    assert set(jenis_kesalahan(salah, contoh_struk())) >= {"item terlewat", "angka salah baca"}


def test_json2token_format_donut():
    from features.dl_finetune import json2token

    kunci = set()
    teks = json2token({"menu": [{"nm": "A", "price": "1,000"}, {"nm": "B"}], "total": {"total_price": "1,000"}}, kunci)
    assert teks == ("<s_total><s_total_price>1,000</s_total_price></s_total>"
                    "<s_menu><s_price>1,000</s_price><s_nm>A</s_nm><sep/><s_nm>B</s_nm></s_menu>")
    assert {"<s_menu>", "</s_menu>", "<s_nm>", "<s_total_price>"} <= kunci


def test_parse_ke_struk_keluaran_list():
    # Donut kadang menulis <sep/> di level atas sehingga token2json mengembalikan list dict
    parse = [{"menu": {"nm": "A", "price": "10,000"}, "total": {"total_price": "15,000"}},
             {"menu": [{"nm": "B", "price": "5,000"}]}, "sampah"]
    s = parse_ke_struk(parse)
    assert [i.nama for i in s.items] == ["A", "B"]
    assert (s.subtotal, s.total) == (15000, 15000)
    assert parse_ke_struk("teks") == parse_ke_struk({})
    assert parse_ke_struk({"total": [{"total_price": "7,000"}, {"total_price": "1"}]}).total == 7000


def test_loss_token_tidak_menggeser_labels():
    try:
        import torch
    except ImportError:
        return  # laptop tanpa torch: dites di .venv / Colab
    from features.dl_finetune import IGNORE_ID, loss_token

    labels = torch.tensor([[5, 7, 2, IGNORE_ID]])
    logits = torch.full((1, 4, 10), -20.0)
    for t, tok in enumerate([5, 7, 2, 0]):
        logits[0, t, tok] = 20.0  # logits posisi t tepat menebak labels posisi t
    assert loss_token(logits, labels).item() < 1e-3
    # model yang menebak satu langkah ke depan (gejala geser ganda) harus dihukum
    assert loss_token(logits.roll(-1, dims=1), labels).item() > 10


def test_extract_gambar_kosong_ditolak():
    try:
        extract(b"")
    except ValueError:
        return
    raise AssertionError("gambar kosong harus ditolak, bukan diganti data contoh")


if __name__ == "__main__":
    for nama, fungsi in list(globals().items()):
        if nama.startswith("test_"):
            fungsi()
    print("OK")
