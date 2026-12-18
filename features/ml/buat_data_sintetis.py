"""Data sintetis untuk ada_lembur, klaim_ganda, dan uji pola_janggal (milik Anggota 2).

Hasil (ke data/, ikut di-commit karena dibaca aplikasi saat berjalan):
  lembur_sintetis.csv   karyawan, tanggal, jam_mulai, jam_selesai, durasi_jam
  riwayat_klaim.csv     id_klaim, karyawan, tanggal, total, porsi, jumlah_orang, jumlah_item,
                        anomali, jenis_anomali
Kolom anomali dan jenis_anomali HANYA untuk pengujian (precision/recall), jangan dipakai melatih.
Total dan porsi diambil dari struk CORD split validation+test (Isolation Forest dilatih pada train).

Jalankan dari root repo:  python features/ml/buat_data_sintetis.py [path cord_struk.csv]
"""
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_KARYAWAN = 20
MULAI, AKHIR = date(2026, 10, 1), date(2026, 12, 19)  # periode tabel lembur
AKHIR_RIWAYAT = date(2026, 12, 16)  # riwayat klaim berhenti sebelum hari demo
PELUANG_LEMBUR = 0.3  # peluang seorang karyawan lembur di satu hari kerja
PELUANG_KLAIM = 0.7  # peluang lembur >= 2 jam diikuti klaim makan
PORSI_ANOMALI = 0.06  # bagian anomali per jenis, relatif terhadap jumlah klaim normal
MIN_JAM = 2

# Skenario demo (docs/skenario_demo.md): Karyawan 1 lembur 17.00-20.00 pada hari demo,
# tidak lembur pada TANGGAL_TANPA_LEMBUR (skenario ditolak). Total struk demo tidak boleh
# muncul di riwayat, supaya klaim_ganda lolos saat demo.
LEMBUR_DEMO = [("Karyawan 1", "2026-12-18"), ("Karyawan 1", "2026-12-19")]
TANGGAL_TANPA_LEMBUR = "2026-12-17"
TOTAL_DEMO = {304326, 110000, 38500}

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def muat_cord(path: Path) -> pd.DataFrame:
    """Struk CORD validation+test yang wajar (buang sisa salah parsing)."""
    d = pd.read_csv(path)
    d = d[d["split"].isin(["validation", "test"])].dropna(subset=["total"])
    d = d[(d["total"].between(5000, 2_000_000)) & (d["qty_total"] <= 20)]
    return d[["total", "qty_total", "jumlah_item"]].astype(int).reset_index(drop=True)


def buat_lembur(rng: np.random.Generator) -> pd.DataFrame:
    hari_kerja = [MULAI + timedelta(n) for n in range((AKHIR - MULAI).days + 1)]
    hari_kerja = [h for h in hari_kerja if h.weekday() < 5]
    baris = []
    for k in range(1, N_KARYAWAN + 1):
        for h in hari_kerja:
            if rng.random() < PELUANG_LEMBUR:
                mulai = 17 * 60 + int(rng.choice([0, 30, 60, 90]))
                durasi = int(rng.choice([1, 1.5, 2, 2.5, 3, 3.5, 4, 5], p=[.1, .1, .2, .15, .2, .1, .1, .05]) * 60)
                baris.append((f"Karyawan {k}", h.isoformat(), mulai, mulai + durasi))
    df = pd.DataFrame(baris, columns=["karyawan", "tanggal", "m", "s"])
    # kunci skenario demo
    df = df[~((df["karyawan"] == "Karyawan 1") &
              df["tanggal"].isin([t for _, t in LEMBUR_DEMO] + [TANGGAL_TANPA_LEMBUR]))]
    demo = pd.DataFrame([(k, t, 17 * 60, 20 * 60) for k, t in LEMBUR_DEMO], columns=df.columns)
    df = pd.concat([df, demo]).sort_values(["tanggal", "karyawan"]).reset_index(drop=True)
    jam = lambda m: f"{m // 60:02d}:{m % 60:02d}"
    return pd.DataFrame({
        "karyawan": df["karyawan"], "tanggal": df["tanggal"],
        "jam_mulai": df["m"].map(jam), "jam_selesai": df["s"].map(jam),
        "durasi_jam": (df["s"] - df["m"]) / 60,
    })


def acak_struk(cord: pd.DataFrame, rng: np.random.Generator) -> dict:
    r = cord.iloc[rng.integers(len(cord))]
    porsi = int(r["qty_total"])
    orang = int(np.clip(porsi - rng.integers(0, 2), 1, 6))  # kira-kira 1 porsi = 1 orang
    total = int(round(r["total"] * rng.uniform(0.95, 1.05), -2))  # variasi kecil agar tidak sama persis
    return {"total": total, "porsi": porsi, "jumlah_orang": orang, "jumlah_item": int(r["jumlah_item"])}


def buat_riwayat(lembur: pd.DataFrame, cord: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    calon = lembur[(lembur["durasi_jam"] >= MIN_JAM) & (lembur["tanggal"] <= AKHIR_RIWAYAT.isoformat())]
    normal = [{"karyawan": r.karyawan, "tanggal": r.tanggal, **acak_struk(cord, rng)}
              for r in calon.itertuples() if rng.random() < PELUANG_KLAIM]
    normal = pd.DataFrame(normal).assign(anomali=0, jenis_anomali="")
    n = max(5, int(len(normal) * PORSI_ANOMALI))
    p99 = int(cord["total"].quantile(0.99))
    ada_lembur = set(zip(lembur["karyawan"], lembur["tanggal"]))
    anomali = []

    # 1. klaim ganda: karyawan + tanggal sama dengan klaim lama, total sedikit beda
    for r in normal.sample(n, random_state=SEED).itertuples():
        anomali.append({**r._asdict(), "total": int(round(r.total * rng.uniform(0.9, 1.1), -2)),
                        "jenis_anomali": "klaim_ganda_tanggal"})
    # 2. klaim ganda: total persis sama dengan klaim lama karyawan itu, tanggal lain yang ada lemburnya
    for r in normal.sample(n, random_state=SEED + 1).itertuples():
        lain = calon[(calon["karyawan"] == r.karyawan) & (calon["tanggal"] != r.tanggal)]
        if len(lain):
            anomali.append({**r._asdict(), "tanggal": lain.sample(1, random_state=rng.integers(1e9))["tanggal"].iat[0],
                            "jenis_anomali": "klaim_ganda_total"})
    # 3. porsi berlebih: porsi jauh melebihi jumlah orang
    for _ in range(n):
        s = acak_struk(cord, rng)
        s["jumlah_orang"] = int(rng.integers(1, 3))
        s["porsi"] = s["jumlah_orang"] * int(rng.integers(4, 9))
        s["total"] = int(round(s["porsi"] * rng.uniform(20000, 45000), -2))
        r = calon.sample(1, random_state=rng.integers(1e9)).iloc[0]
        anomali.append({"karyawan": r.karyawan, "tanggal": r.tanggal, **s, "jenis_anomali": "porsi_berlebih"})
    # 4. total sangat tinggi untuk jumlah orang yang sedikit
    for _ in range(n):
        s = acak_struk(cord, rng)
        s["total"] = int(round(p99 * rng.uniform(2, 4), -2))
        s["jumlah_orang"] = int(rng.integers(1, 3))
        r = calon.sample(1, random_state=rng.integers(1e9)).iloc[0]
        anomali.append({"karyawan": r.karyawan, "tanggal": r.tanggal, **s, "jenis_anomali": "total_tinggi"})
    # 5. klaim pada hari tanpa catatan lembur
    hari = pd.date_range(MULAI, AKHIR_RIWAYAT, freq="B").strftime("%Y-%m-%d")
    while sum(a["jenis_anomali"] == "tanpa_lembur" for a in anomali) < n:
        k, t = f"Karyawan {rng.integers(1, N_KARYAWAN + 1)}", str(rng.choice(hari))
        if (k, t) not in ada_lembur:
            anomali.append({"karyawan": k, "tanggal": t, **acak_struk(cord, rng), "jenis_anomali": "tanpa_lembur"})

    df = pd.concat([normal, pd.DataFrame(anomali).assign(anomali=1)], ignore_index=True)
    df = df.drop(columns=["Index"], errors="ignore")
    df = df[~df["total"].isin(TOTAL_DEMO)]
    df = df.sample(frac=1, random_state=SEED).sort_values("tanggal", kind="stable").reset_index(drop=True)
    df.insert(0, "id_klaim", [f"K{i:04d}" for i in range(1, len(df) + 1)])
    kolom = ["id_klaim", "karyawan", "tanggal", "total", "porsi", "jumlah_orang", "jumlah_item",
             "anomali", "jenis_anomali"]
    return df[kolom]


def main():
    path_cord = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA / "cord_struk.csv"
    if not path_cord.exists():
        sys.exit(f"Tidak ada {path_cord}. Salin cord_struk.csv dari Colab ke data/.")
    rng = np.random.default_rng(SEED)
    cord = muat_cord(path_cord)
    lembur = buat_lembur(rng)
    riwayat = buat_riwayat(lembur, cord, rng)
    DATA.mkdir(exist_ok=True)
    lembur.to_csv(DATA / "lembur_sintetis.csv", index=False)
    riwayat.to_csv(DATA / "riwayat_klaim.csv", index=False)

    print(f"Struk CORD dipakai: {len(cord)} (validation+test, setelah dibersihkan)")
    print(f"lembur_sintetis.csv: {len(lembur)} baris, {lembur['karyawan'].nunique()} karyawan, "
          f"{(lembur['durasi_jam'] < MIN_JAM).mean():.0%} di bawah {MIN_JAM} jam")
    print(f"riwayat_klaim.csv: {len(riwayat)} baris, {riwayat['anomali'].mean():.1%} anomali")
    print(riwayat["jenis_anomali"].replace("", "(normal)").value_counts().to_string())
    print("Demo:", lembur[lembur["karyawan"] == "Karyawan 1"].tail(2).to_string(index=False))


if __name__ == "__main__":
    main()
