"""Fitur 1 (DL), milik Anggota 1: alat bantu tanpa torch.

- Mengubah anotasi CORD (`gt_parse`) atau keluaran Donut (formatnya sama) menjadi `Struk`.
- Merapikan harga ("76,500" menjadi 76500) dan qty ("2x" menjadi 2).
- Metrik evaluasi: kecocokan persis per field dan F1 tingkat item.

Dipakai oleh `dl_extract.py`, `eval_dl.py`, dan notebook Colab, jadi tidak boleh mengimpor torch.
"""
import re
from collections import Counter

from schemas import Item, Struk

FIELD_ANGKA = ("subtotal", "service", "pajak", "total")


# ---------- perapian teks ----------

def parse_harga(teks) -> int | None:
    """'76,500' -> 76500, '52.000,00' -> 52000, 'Rp 15.660' -> 15660, '-5,000' -> -5000.

    Satu atau dua digit setelah pemisah terakhir dianggap desimal dan dibuang (struk rupiah
    tidak memakai sen). Mengembalikan None bila tidak ada angka sama sekali.
    """
    if teks is None:
        return None
    if isinstance(teks, (int, float)):
        return int(teks)
    s = str(teks).strip()
    negatif = s.startswith("-") or s.startswith("(")
    s = re.sub(r"[^0-9.,]", "", s)
    if not re.search(r"\d", s):
        return None
    s = re.sub(r"[.,]\d{1,2}$", "", s)  # buang desimal, misalnya ".00" atau ",5"
    angka = int(re.sub(r"[.,]", "", s) or 0)
    return -angka if negatif else angka


def parse_qty(teks) -> int:
    """'2' -> 2, '2x' -> 2, 'x2' -> 2, '1.00' -> 1. Default 1 bila kosong atau tidak terbaca."""
    if teks is None:
        return 1
    if isinstance(teks, (int, float)):
        return max(int(teks), 1)
    s = re.sub(r"[.,]0+\b", "", str(teks))
    m = re.search(r"\d+", s)
    return max(int(m.group()), 1) if m else 1


def _teks(nilai) -> str:
    """Donut kadang mengembalikan list bila satu kunci muncul berulang. Ambil sebagai satu teks."""
    if nilai is None:
        return ""
    if isinstance(nilai, list):
        return " ".join(_teks(v) for v in nilai if v is not None).strip()
    if isinstance(nilai, dict):
        return _teks(nilai.get("text_sequence"))
    return str(nilai).strip()


def _harga(nilai) -> int | None:
    """Ambil angka dari nilai yang bisa berupa teks, list, atau None."""
    if isinstance(nilai, list):
        angka = [parse_harga(_teks(v)) for v in nilai]
        angka = [a for a in angka if a is not None]
        return angka[-1] if angka else None
    return parse_harga(_teks(nilai)) if nilai is not None else None


def _sebagai_list(nilai) -> list[dict]:
    if nilai is None:
        return []
    if isinstance(nilai, dict):
        return [nilai]
    return [v for v in nilai if isinstance(v, dict)]


def _gabung(parse) -> dict:
    """Keluaran Donut bisa berupa list dict (ada `<sep/>` di level atas) atau bukan dict sama sekali.

    List digabung: menu disambung, kunci lain diambil dari kemunculan pertama. Selain dict/list -> {}.
    """
    if isinstance(parse, dict):
        return parse
    if not isinstance(parse, list):
        return {}
    hasil: dict = {}
    for bagian in parse:
        if not isinstance(bagian, dict):
            continue
        for k, v in bagian.items():
            if k == "menu" and k in hasil:
                hasil[k] = _sebagai_list(hasil[k]) + _sebagai_list(v)
            else:
                hasil.setdefault(k, v)
    return hasil


def _blok(nilai) -> dict:
    """sub_total / total: dict, atau dict pertama bila Donut menulis lebih dari satu."""
    daftar = _sebagai_list(nilai)
    return daftar[0] if daftar else {}


# ---------- CORD / Donut -> Struk ----------

def _item(baris: dict) -> Item | None:
    nama = _teks(baris.get("nm"))
    qty = parse_qty(_teks(baris.get("cnt")) or None)
    harga = _harga(baris.get("price"))
    if harga is None:
        satuan = _harga(baris.get("unitprice"))
        harga = satuan * qty if satuan is not None else None
    if not nama and harga is None:
        return None
    return Item(nama or "(tanpa nama)", qty, harga or 0)


def parse_ke_struk(parse: dict | list | None) -> Struk:
    """Ubah `gt_parse` CORD atau keluaran Donut menjadi `Struk`.

    - menu: setiap baris menjadi Item. Sub-item (menu.sub, misalnya tambahan topping) yang
      punya harga ikut menjadi Item sendiri, supaya jumlah item tetap sama dengan subtotal.
    - subtotal kosong: dihitung dari jumlah harga item.
    - service dan pajak kosong: 0.
    - total kosong: subtotal + service + pajak.
    Diskon tidak punya tempat di `Struk` (kontrak data tim), jadi tidak dipakai.
    """
    parse = _gabung(parse)
    items: list[Item] = []
    for baris in _sebagai_list(parse.get("menu")):
        item = _item(baris)
        if item:
            items.append(item)
        for sub in _sebagai_list(baris.get("sub")):
            sub_item = _item(sub)
            if sub_item and sub_item.harga_baris:
                items.append(sub_item)

    sub_total = _blok(parse.get("sub_total"))
    total_blok = _blok(parse.get("total"))

    subtotal = _harga(sub_total.get("subtotal_price"))
    if subtotal is None:
        subtotal = sum(i.harga_baris for i in items)
    service = _harga(sub_total.get("service_price")) or 0
    pajak = _harga(sub_total.get("tax_price")) or 0
    total = _harga(total_blok.get("total_price"))
    if total is None:
        total = subtotal + service + pajak
    return Struk(items=items, subtotal=subtotal, service=service, pajak=pajak, total=total)


# ---------- metrik ----------

def _norm_nama(nama: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^0-9a-z ]", " ", nama.lower())).strip()


def _f1(tp: int, n_pred: int, n_acuan: int) -> dict:
    p = tp / n_pred if n_pred else (1.0 if not n_acuan else 0.0)
    r = tp / n_acuan if n_acuan else (1.0 if not n_pred else 0.0)
    return {"precision": p, "recall": r, "f1": 2 * p * r / (p + r) if p + r else 0.0}


def _cocok_multiset(pred: list, acuan: list) -> int:
    return sum((Counter(pred) & Counter(acuan)).values())


def evaluasi(prediksi: list[Struk], acuan: list[Struk]) -> dict:
    """Metrik ekstraksi untuk banyak struk.

    - `<field>_cocok`: proporsi struk yang subtotal, service, pajak, atau total-nya persis sama.
    - `semua_field_cocok`: keempat angka itu sama sekaligus.
    - `item`: precision, recall, F1 tingkat item. Satu item benar bila nama (setelah huruf kecil
      dan simbol dibuang), qty, dan harga_baris sama persis. Dihitung mikro di semua struk.
    - `item_nama`: sama, tetapi hanya nama item.
    - `item_harga`: sama, tetapi hanya harga_baris.
    """
    if len(prediksi) != len(acuan):
        raise ValueError("Jumlah prediksi dan acuan harus sama")
    n = len(acuan)
    hasil: dict = {"jumlah_struk": n}
    for f in FIELD_ANGKA:
        hasil[f"{f}_cocok"] = sum(getattr(p, f) == getattr(a, f) for p, a in zip(prediksi, acuan)) / n if n else 0.0
    hasil["semua_field_cocok"] = (
        sum(all(getattr(p, f) == getattr(a, f) for f in FIELD_ANGKA) for p, a in zip(prediksi, acuan)) / n if n else 0.0
    )
    kunci = {
        "item": lambda i: (_norm_nama(i.nama), i.qty, i.harga_baris),
        "item_nama": lambda i: _norm_nama(i.nama),
        "item_harga": lambda i: i.harga_baris,
    }
    for label, k in kunci.items():
        tp = n_pred = n_acuan = 0
        for p, a in zip(prediksi, acuan):
            kp, ka = [k(i) for i in p.items], [k(i) for i in a.items]
            tp += _cocok_multiset(kp, ka)
            n_pred += len(kp)
            n_acuan += len(ka)
        hasil[label] = _f1(tp, n_pred, n_acuan)
    return hasil


def jenis_kesalahan(pred: Struk, acuan: Struk) -> list[str]:
    """Kelompok penyebab salah untuk analisis kesalahan (deck DL)."""
    jenis = []
    nama_p = Counter(_norm_nama(i.nama) for i in pred.items)
    nama_a = Counter(_norm_nama(i.nama) for i in acuan.items)
    if len(pred.items) < len(acuan.items):
        jenis.append("item terlewat")
    elif len(pred.items) > len(acuan.items):
        jenis.append("item berlebih atau terpecah")
    nama_asing = nama_p - nama_a  # nama yang dibaca model tetapi tidak ada di acuan
    if nama_asing:
        gabung_acuan = {n.replace(" ", "") for n in nama_a}
        if any(" " not in n and n in gabung_acuan for n in nama_asing):
            jenis.append("kata tergabung")
        else:
            jenis.append("nama item salah baca")
    harga_p = Counter(i.harga_baris for i in pred.items)
    harga_a = Counter(i.harga_baris for i in acuan.items)
    if harga_p - harga_a or any(getattr(pred, f) != getattr(acuan, f) for f in FIELD_ANGKA):
        jenis.append("angka salah baca")
    if [i.qty for i in pred.items] != [i.qty for i in acuan.items] and len(pred.items) == len(acuan.items):
        jenis.append("qty salah")
    return jenis
