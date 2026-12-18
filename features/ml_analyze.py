"""Fitur 2 (ML + aturan), milik Anggota 2: Struk + FormKlaim -> HasilAnalisis."""
import math
import re
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from schemas import FormKlaim, HasilAnalisis, Item, Pemeriksaan, Struk

# Data sintetis dari features/ml/buat_data_sintetis.py, model pola dari features/ml/latih_pola_janggal.py,
# model kategori dari notebook Colab. Model dan kedua CSV sintetis ikut di-commit: server hanya memuat, tidak melatih.
DATA = Path(__file__).resolve().parent.parent / "data"
MODEL_POLA = Path(__file__).resolve().parent.parent / "models" / "pola_janggal.joblib"
MODEL_KATEGORI = Path(__file__).resolve().parent.parent / "models" / "kategori_item.joblib"
MIN_JAM_LEMBUR = 2
MAKS_QTY_PORSI = 20  # qty di atas ini biasanya berat/volume (mis. 48.540 gram), dihitung 1 porsi

# Dipilih dari sebaran total CORD v2 (1.000 struk): 32% struk melebihi bila 1 struk = 1 orang,
# 8% bila 1 porsi = 1 orang. Memberi campuran lolos dan melebihi. Samakan dengan Pasal 2 kebijakan.
BATAS_PER_ORANG = 75000
TOLERANSI_TOTAL = 100  # selisih pembulatan yang masih dianggap cocok (Rp)


def cek_total_cocok(struk: Struk) -> Pemeriksaan:
    """subtotal + service + pajak harus sama dengan total (boleh selisih pembulatan)."""
    hitung = struk.subtotal + struk.service + struk.pajak
    selisih = struk.total - hitung
    if abs(selisih) <= TOLERANSI_TOTAL:
        return Pemeriksaan("total_cocok", "lolos")
    return Pemeriksaan("total_cocok", "gagal", {"hitung": hitung, "selisih": selisih})


def cek_batas_per_orang(struk: Struk, form: FormKlaim) -> Pemeriksaan:
    """Total tidak boleh melebihi batas per orang dikali jumlah orang."""
    batas = BATAS_PER_ORANG * max(form.jumlah_orang, 1)
    hasil = "lolos" if struk.total <= batas else "melebihi"
    return Pemeriksaan("batas_per_orang", hasil, {"batas": batas, "diajukan": struk.total})


@lru_cache
def baca_csv(nama: str) -> pd.DataFrame | None:
    """Baca berkas di data/; None bila belum ada, supaya aplikasi tetap jalan tanpa data."""
    path = DATA / nama
    return pd.read_csv(path, dtype={"karyawan": str, "tanggal": str}) if path.exists() else None


def cek_ada_lembur(form: FormKlaim, lembur: pd.DataFrame | None) -> Pemeriksaan:
    """Harus ada catatan lembur karyawan itu pada tanggal itu, minimal MIN_JAM_LEMBUR jam."""
    if lembur is None:
        return Pemeriksaan("ada_lembur", "lolos", {"catatan": "data lembur tidak tersedia"})
    cocok = lembur[(lembur["karyawan"] == form.nama) & (lembur["tanggal"] == form.tanggal)]
    durasi = float(cocok["durasi_jam"].sum())
    if cocok.empty:
        return Pemeriksaan("ada_lembur", "gagal", {"durasi_jam": 0})
    if durasi < MIN_JAM_LEMBUR:
        return Pemeriksaan("ada_lembur", "gagal", {"durasi_jam": durasi, "minimal_jam": MIN_JAM_LEMBUR})
    return Pemeriksaan("ada_lembur", "lolos", {"durasi_jam": durasi})


def cek_klaim_ganda(struk: Struk, form: FormKlaim, riwayat: pd.DataFrame | None) -> Pemeriksaan:
    """Ganda bila karyawan sama sudah klaim pada tanggal itu, atau pernah klaim dengan total persis sama.
    Total hanya dibandingkan dengan klaim karyawan itu: total kecil sering sama secara kebetulan."""
    if riwayat is None:
        return Pemeriksaan("klaim_ganda", "lolos", {"catatan": "riwayat klaim tidak tersedia"})
    milik = riwayat[riwayat["karyawan"] == form.nama]
    for alasan, sama in (("tanggal_sama", milik["tanggal"] == form.tanggal),
                         ("total_sama", milik["total"] == struk.total)):
        if sama.any():
            return Pemeriksaan("klaim_ganda", "gagal", {"id_klaim": milik.loc[sama, "id_klaim"].iat[0], "alasan": alasan})
    return Pemeriksaan("klaim_ganda", "lolos")


def fitur_klaim(total: float, porsi: float, jumlah_item: float, jumlah_orang: float) -> dict:
    """Fitur Isolation Forest, sama persis saat latih dan saat dipakai. Log meredam total yang sangat lebar."""
    total, porsi, orang = max(total, 1), max(porsi, 1), max(jumlah_orang, 1)
    return {"log_total": math.log(total), "log_porsi": math.log(porsi),
            "jumlah_item": max(jumlah_item, 0), "log_per_orang": math.log(total / orang)}


def porsi_struk(struk: Struk) -> int:
    return sum(i.qty if 0 < i.qty <= MAKS_QTY_PORSI else 1 for i in struk.items)


@lru_cache
def muat_model_pola() -> dict | None:
    """{"model", "fitur", "ambang", ...}; None bila model belum diunduh."""
    return joblib.load(MODEL_POLA) if MODEL_POLA.exists() else None


def cek_pola_janggal(struk: Struk, form: FormKlaim, model: dict | None) -> Pemeriksaan:
    """Skor anomali Isolation Forest 0..1 (makin tinggi makin janggal); janggal bila di atas ambang."""
    if model is None:
        return Pemeriksaan("pola_janggal", "lolos", {"catatan": "model pola janggal tidak tersedia"})
    f = fitur_klaim(struk.total, porsi_struk(struk), len(struk.items), form.jumlah_orang)
    skor = float(-model["model"].score_samples(pd.DataFrame([f])[model["fitur"]])[0])
    hasil = "janggal" if skor > model["ambang"] else "lolos"
    return Pemeriksaan("pola_janggal", hasil, {"skor": round(skor, 3), "ambang": round(model["ambang"], 3)})


# Kata kunci mendahului model: alkohol pasti terlarang (recall model untuk terlarang hanya 0,36),
# kemasan/biaya pasti lainnya. Sengaja sempit; yang lain (wine sauce, salmon sake) diserahkan ke model.
ALKOHOL = re.compile(r"\b(bir|lager|lgr|stout|soju|vodka|whisky|whiskey|tequila|brandy|cognac|champagne|"
                     r"makgeolli|anker|heineken|guinness|carlsberg|bintang|san miguel|hite|chum churum|"
                     r"alkohol|arak|tuak)\b|beer")
BUKAN_ALKOHOL = re.compile(r"root ?beer|ginger ?beer")
LAINNYA = re.compile(r"\b(plastik|plastic|kantong|kresek|tas|bag|take ?away|mika|packaging|"
                     r"charge|ongkir|parkir)\b")


def bersihkan(nama: str) -> str:
    """Normalisasi nama item, SAMA dengan notebook latih model kategori."""
    s = str(nama).lower()
    s = re.sub(r"^\d+\s*-\s*", " ", s)  # kode di depan: '1004-roti' -> 'roti'
    s = re.sub(r"[^a-z\s]", " ", s)  # buang angka dan simbol
    return re.sub(r"\s+", " ", s).strip()


def kata_kunci(nama: str) -> str | None:
    teks = bersihkan(nama)
    if ALKOHOL.search(teks) and not BUKAN_ALKOHOL.search(teks):
        return "terlarang"
    if LAINNYA.search(teks):
        return "lainnya"
    return None


@lru_cache
def muat_model_kategori() -> dict | None:
    """{"model": Pipeline TF-IDF + LogReg, "kelas": [...]}; None bila model belum diunduh."""
    return joblib.load(MODEL_KATEGORI) if MODEL_KATEGORI.exists() else None


def kategorikan(items: list[Item], model: dict | None) -> dict[str, tuple[str, str]]:
    """nama item -> (kategori, sumber). Sumber: kata kunci, model, atau bawaan (tanpa model)."""
    hasil = {}
    for item in items:
        k = kata_kunci(item.nama)
        if k:
            hasil[item.nama] = (k, "kata kunci")
        elif model is not None:
            idx = model["model"].predict([bersihkan(item.nama)])[0]
            hasil[item.nama] = (model["kelas"][idx], "model")
        else:
            hasil[item.nama] = ("makanan", "bawaan")
    return hasil


def cek_item_terlarang(kategori: dict[str, tuple[str, str]]) -> Pemeriksaan:
    """Kata kunci (alkohol) -> gagal. Hanya dugaan model -> janggal (ditinjau, bukan ditolak)."""
    terlarang = {n: s for n, (k, s) in kategori.items() if k == "terlarang"}
    if not terlarang:
        return Pemeriksaan("item_terlarang", "lolos")
    pasti = "kata kunci" in terlarang.values()
    return Pemeriksaan("item_terlarang", "gagal" if pasti else "janggal",
                       {"item": ", ".join(terlarang), "sumber": "kata kunci" if pasti else "model"})


# Pemeriksaan yang gagal berarti klaim ditolak; hasil tidak lolos lainnya berarti perlu ditinjau.
ALASAN_DITOLAK = {("ada_lembur", "gagal"), ("item_terlarang", "gagal")}


def tentukan_status(pemeriksaan: list[Pemeriksaan]) -> str:
    """ditolak: tanpa lembur atau item terlarang pasti. perlu_review: melebihi batas, pola janggal,
    klaim ganda, dugaan item terlarang, atau total tidak cocok. disetujui: semua lolos."""
    if any((p.nama, p.hasil) in ALASAN_DITOLAK for p in pemeriksaan):
        return "ditolak"
    if any(p.hasil != "lolos" for p in pemeriksaan):
        return "perlu_review"
    return "disetujui"


def hitung_nominal(status: str, total: int, batas: int) -> int:
    """Ditolak 0; selain itu total, dipotong ke batas (untuk perlu_review: usulan bila disetujui peninjau)."""
    return 0 if status == "ditolak" else min(total, batas)


def analyze(struk: Struk, form: FormKlaim) -> HasilAnalisis:
    batas = cek_batas_per_orang(struk, form)
    kategori = kategorikan(struk.items, muat_model_kategori())
    pemeriksaan = [
        cek_total_cocok(struk),
        cek_ada_lembur(form, baca_csv("lembur_sintetis.csv")),
        batas,
        cek_item_terlarang(kategori),
        cek_pola_janggal(struk, form, muat_model_pola()),
        cek_klaim_ganda(struk, form, baca_csv("riwayat_klaim.csv")),
    ]
    status = tentukan_status(pemeriksaan)
    return HasilAnalisis(
        kategori={nama: k for nama, (k, _) in kategori.items()},
        pemeriksaan=pemeriksaan,
        status=status,
        nominal_disetujui=hitung_nominal(status, struk.total, batas.detail["batas"]),
    )
