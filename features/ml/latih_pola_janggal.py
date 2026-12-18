"""Latih Isolation Forest untuk pola_janggal (milik Anggota 2) dan evaluasi pada data sintetis.

Latih: struk ASLI CORD split train (dianggap wajar). Anomali sintetis berlabel HANYA untuk evaluasi.
CORD tidak punya jumlah orang, jadi saat latih dianggap 1 porsi = 1 orang (sama dengan analisis batas).
Ambang: persentil ke-95 skor struk latih (5% struk asli ditandai), tidak disetel pada label uji.

Jalankan dari root repo:  python features/ml/latih_pola_janggal.py
Butuh data/cord_struk.csv dan data/riwayat_klaim.csv; hasil: models/pola_janggal.joblib
"""
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from features.ml_analyze import MODEL_POLA, fitur_klaim  # noqa: E402  (fitur sama dengan saat dipakai)

SEED = 42
PERSENTIL_AMBANG = 0.95
FITUR = ["log_total", "log_porsi", "jumlah_item", "log_per_orang"]
JENIS_POLA = ["porsi_berlebih", "total_tinggi"]  # anomali yang memang urusan pola_janggal


def tabel_fitur(df: pd.DataFrame, kolom_orang: str) -> pd.DataFrame:
    return pd.DataFrame([fitur_klaim(r.total, r.porsi, r.jumlah_item, getattr(r, kolom_orang))
                         for r in df.itertuples()])[FITUR]


def main():
    cord = pd.read_csv(ROOT / "data" / "cord_struk.csv")
    latih = cord[cord["split"] == "train"].dropna(subset=["total"])
    # buang sisa salah parsing (sama dengan buat_data_sintetis.py)
    latih = latih[latih["total"].between(5000, 2_000_000) & (latih["qty_total"] <= 20)]
    latih = latih.rename(columns={"qty_total": "porsi"})
    X = tabel_fitur(latih, "porsi")  # anggapan 1 porsi = 1 orang

    model = IsolationForest(n_estimators=300, random_state=SEED).fit(X)
    skor_latih = -model.score_samples(X)
    ambang = float(np.quantile(skor_latih, PERSENTIL_AMBANG))

    # ---- evaluasi pada riwayat klaim sintetis ----
    r = pd.read_csv(ROOT / "data" / "riwayat_klaim.csv").fillna({"jenis_anomali": ""})
    uji = r[(r["anomali"] == 0) | r["jenis_anomali"].isin(JENIS_POLA)]
    skor = -model.score_samples(tabel_fitur(uji, "jumlah_orang"))
    pred = (skor > ambang).astype(int)
    y = uji["anomali"].to_numpy()

    print(f"Latih: {len(X)} struk CORD train | ambang skor {ambang:.3f} (persentil {PERSENTIL_AMBANG:.0%})")
    print(f"Uji: {(y == 0).sum()} klaim wajar + {y.sum()} anomali pola ({', '.join(JENIS_POLA)})")
    print(f"Precision {precision_score(y, pred):.2f} | Recall {recall_score(y, pred):.2f} | "
          f"klaim wajar ikut ditandai {pred[y == 0].mean():.1%}")
    for jenis in JENIS_POLA:
        m = (uji["jenis_anomali"] == jenis).to_numpy()
        print(f"  recall {jenis}: {pred[m].mean():.2f} ({pred[m].sum()}/{m.sum()})")
    cm = pd.DataFrame(confusion_matrix(y, pred), index=["asli: wajar", "asli: anomali"],
                      columns=["pred: lolos", "pred: janggal"])
    print(cm.to_string())

    MODEL_POLA.parent.mkdir(exist_ok=True)
    joblib.dump({"model": model, "fitur": FITUR, "ambang": ambang, "sklearn": sklearn.__version__}, MODEL_POLA)
    print(f"Tersimpan: {MODEL_POLA}")


if __name__ == "__main__":
    main()
