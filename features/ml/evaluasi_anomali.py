"""Ukur precision dan recall deteksi anomali pada riwayat klaim sintetis (milik Anggota 2).

Memakai fungsi pemeriksaan yang SAMA dengan aplikasi (features/ml_analyze.py), bukan salinan.
Tiap pemeriksaan diuji pada klaim wajar + jenis anomali yang memang urusannya; lalu gabungan:
klaim dianggap ditandai bila salah satu pemeriksaan tidak lolos.
klaim_ganda: tiap klaim dibandingkan dengan riwayat klaim WAJAR tanpa dirinya sendiri
(riwayat dianggap klaim lama yang bersih).

Jalankan dari root repo:  python features/ml/evaluasi_anomali.py
Hasil juga disimpan ke data/evaluasi_anomali.csv untuk deck.
"""
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import confusion_matrix, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from features.ml_analyze import (baca_csv, cek_ada_lembur, cek_klaim_ganda,  # noqa: E402
                                 cek_pola_janggal, muat_model_pola)
from schemas import FormKlaim, Item, Struk  # noqa: E402

# pemeriksaan -> jenis anomali yang menjadi urusannya
TARGET = {
    "ada_lembur": ["tanpa_lembur"],
    "klaim_ganda": ["klaim_ganda_tanggal", "klaim_ganda_total"],
    "pola_janggal": ["porsi_berlebih", "total_tinggi"],
}


def struk_klaim(b) -> Struk:
    """Struk dengan total, porsi, dan jumlah item sama dengan satu baris riwayat."""
    n = int(b.jumlah_item)
    items = [Item(f"ITEM {i}", 1, 0) for i in range(n - 1)] + [Item("ITEM", max(int(b.porsi) - n + 1, 1), 0)]
    return Struk(items, int(b.total), 0, 0, int(b.total))


def jalankan_pemeriksaan(riwayat: pd.DataFrame, lembur: pd.DataFrame, model: dict) -> pd.DataFrame:
    normal = riwayat[riwayat["anomali"] == 0]
    baris = []
    for b in riwayat.itertuples():
        form = FormKlaim(b.karyawan, b.tanggal, "17:00", "20:00", int(b.jumlah_orang))
        struk = struk_klaim(b)
        hasil = {
            "ada_lembur": cek_ada_lembur(form, lembur).hasil,
            "klaim_ganda": cek_klaim_ganda(struk, form, normal[normal["id_klaim"] != b.id_klaim]).hasil,
            "pola_janggal": cek_pola_janggal(struk, form, model).hasil,
        }
        baris.append({"id_klaim": b.id_klaim, **{k: int(v != "lolos") for k, v in hasil.items()}})
    return riwayat.merge(pd.DataFrame(baris), on="id_klaim")


def ukur(y, pred) -> dict:
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"precision": round(precision_score(y, pred, zero_division=0), 2),
            "recall": round(recall_score(y, pred, zero_division=0), 2),
            "TP": tp, "FP": fp, "FN": fn, "TN": tn}


def main():
    riwayat, lembur, model = baca_csv("riwayat_klaim.csv"), baca_csv("lembur_sintetis.csv"), muat_model_pola()
    if riwayat is None or lembur is None or model is None:
        sys.exit("Butuh data/riwayat_klaim.csv, data/lembur_sintetis.csv, dan models/pola_janggal.joblib.")
    r = jalankan_pemeriksaan(riwayat.fillna({"jenis_anomali": ""}), lembur, model)

    ringkas = []
    for cek, jenis in TARGET.items():
        uji = r[(r["anomali"] == 0) | r["jenis_anomali"].isin(jenis)]
        ringkas.append({"pemeriksaan": cek, "anomali": ", ".join(jenis), **ukur(uji["anomali"], uji[cek])})
    r["ditandai"] = r[list(TARGET)].max(axis=1)
    ringkas.append({"pemeriksaan": "gabungan", "anomali": "semua", **ukur(r["anomali"], r["ditandai"])})
    tabel = pd.DataFrame(ringkas)

    per_jenis = (r[r["anomali"] == 1].groupby("jenis_anomali")["ditandai"]
                 .agg(tertangkap="sum", jumlah="count").assign(recall=lambda d: (d.tertangkap / d.jumlah).round(2)))

    print(f"Riwayat sintetis: {len(r)} klaim ({(r['anomali'] == 0).sum()} wajar, {r['anomali'].sum()} anomali)\n")
    print(tabel.to_string(index=False))
    print("\nRecall gabungan per jenis anomali:")
    print(per_jenis.to_string())
    lolos_salah = r[(r["anomali"] == 0) & (r["ditandai"] == 1)]
    print(f"\nKlaim wajar yang ikut ditandai: {len(lolos_salah)} ({len(lolos_salah) / (r['anomali'] == 0).sum():.1%})")

    tabel.to_csv(ROOT / "data" / "evaluasi_anomali.csv", index=False)


if __name__ == "__main__":
    main()
