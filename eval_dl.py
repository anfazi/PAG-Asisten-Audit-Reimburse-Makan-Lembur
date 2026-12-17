"""Evaluasi Fitur 1 (DL) pada CORD v2 dan ekspor tabel item untuk tim. Milik Anggota 1.

Contoh (dari akar repo):
    py eval_dl.py eval --label donut_pretrained              # 100 struk uji, model otomatis
    py eval_dl.py eval --label donut_finetune --model models/donut-cord
    py eval_dl.py eval --label coba --n 5                     # coba cepat
    py eval_dl.py ekspor --split test validation              # tabel item + total untuk Anggota 2
    py eval_dl.py eda --split test validation                 # kelengkapan label dan sebaran total

Hanya split yang diminta yang diunduh (uji sekitar 234 MB, validasi 242 MB, latih sekitar 1,8 GB).
Prediksi per struk disimpan di data/ (bisa dilanjutkan bila terputus), ringkasan metrik di docs/.
"""
import argparse
import csv
import json
import time
from pathlib import Path

from features.dl_cord import evaluasi, jenis_kesalahan, parse_ke_struk
from schemas import Struk

AKAR = Path(__file__).resolve().parent
DATASET = "hf://datasets/naver-clova-ix/cord-v2/data/{split}-*.parquet"


def muat_cord(split: str):
    from datasets import Image, load_dataset

    data = load_dataset("parquet", data_files={split: DATASET.format(split=split)}, split=split)
    return data.cast_column("image", Image())  # builder parquet tidak otomatis men-decode gambar


def gt_parse(baris) -> dict:
    return json.loads(baris["ground_truth"])["gt_parse"]


def struk_dari_dict(d: dict) -> Struk:
    from schemas import Item

    return Struk([Item(**i) for i in d["items"]], d["subtotal"], d["service"], d["pajak"], d["total"])


def jalankan_eval(args):
    from dataclasses import asdict

    from features.dl_extract import baca_json, nama_model

    model = args.model or nama_model()
    data = muat_cord(args.split)
    n = min(args.n, len(data))
    berkas = AKAR / "data" / f"prediksi_dl_{args.label}.jsonl"
    berkas.parent.mkdir(exist_ok=True)
    sudah = {}
    if berkas.exists():
        for baris in berkas.read_text(encoding="utf-8").splitlines():
            r = json.loads(baris)
            sudah[r["idx"]] = r
    print(f"Model {model}, {n} struk {args.split}, {len(sudah)} sudah ada di {berkas.name}")
    with berkas.open("a", encoding="utf-8") as f:
        for i in range(n):
            if i in sudah:
                continue
            mulai = time.perf_counter()
            pred_json = baca_json(data[i]["image"], model)
            r = {"idx": i, "detik": round(time.perf_counter() - mulai, 2), "prediksi_json": pred_json,
                 "prediksi": asdict(parse_ke_struk(pred_json)), "acuan": asdict(parse_ke_struk(gt_parse(data[i])))}
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            sudah[i] = r
            print(f"  {i + 1}/{n} {r['detik']} dtk total pred {r['prediksi']['total']} acuan {r['acuan']['total']}")

    rows = [sudah[i] for i in range(n)]
    pred = [struk_dari_dict(r["prediksi"]) for r in rows]
    acuan = [struk_dari_dict(r["acuan"]) for r in rows]
    metrik = evaluasi(pred, acuan)
    metrik.update({"model": model, "split": args.split, "label": args.label,
                   "rata_detik_per_struk": round(sum(r["detik"] for r in rows) / n, 2) if n else 0})
    docs = AKAR / "docs"
    (docs / f"evaluasi_dl_{args.label}.json").write_text(json.dumps(metrik, indent=2, ensure_ascii=False), encoding="utf-8")
    with (docs / f"evaluasi_dl_{args.label}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["idx", "detik", "jumlah_item_pred", "jumlah_item_acuan", "subtotal_pred", "subtotal_acuan",
                    "total_pred", "total_acuan", "semua_field_cocok", "jenis_kesalahan"])
        for r, p, a in zip(rows, pred, acuan):
            cocok = all(getattr(p, k) == getattr(a, k) for k in ("subtotal", "service", "pajak", "total"))
            w.writerow([r["idx"], r["detik"], len(p.items), len(a.items), p.subtotal, a.subtotal, p.total, a.total,
                        cocok, "; ".join(jenis_kesalahan(p, a))])
    print(json.dumps(metrik, indent=2, ensure_ascii=False))


def jalankan_ekspor(args):
    keluar = AKAR / "data"
    keluar.mkdir(exist_ok=True)
    with (keluar / "cord_items.csv").open("w", newline="", encoding="utf-8") as fi, \
            (keluar / "cord_totals.csv").open("w", newline="", encoding="utf-8") as ft:
        wi, wt = csv.writer(fi), csv.writer(ft)
        wi.writerow(["split", "idx", "nama", "qty", "harga_baris"])
        wt.writerow(["split", "idx", "jumlah_item", "jumlah_porsi", "subtotal", "service", "pajak", "total"])
        for split in args.split:
            data = muat_cord(split).remove_columns("image")
            for i, baris in enumerate(data):
                s = parse_ke_struk(gt_parse(baris))
                for it in s.items:
                    wi.writerow([split, i, it.nama, it.qty, it.harga_baris])
                wt.writerow([split, i, len(s.items), sum(it.qty for it in s.items), s.subtotal, s.service, s.pajak, s.total])
            print(f"{split}: {len(data)} struk")
    print(f"Tersimpan: {keluar / 'cord_items.csv'} dan {keluar / 'cord_totals.csv'}")
    if args.gambar:
        folder = keluar / "contoh_struk"
        folder.mkdir(exist_ok=True)
        uji = muat_cord("test")
        for i in range(min(args.gambar, len(uji))):
            uji[i]["image"].convert("RGB").save(folder / f"cord_test_{i:03d}.jpg", quality=92)
        print(f"{args.gambar} foto struk uji CORD di {folder}")


FIELD_LABEL = {
    "menu.nm": ("menu", "nm"), "menu.cnt": ("menu", "cnt"), "menu.unitprice": ("menu", "unitprice"),
    "menu.price": ("menu", "price"), "sub_total.subtotal_price": ("sub_total", "subtotal_price"),
    "sub_total.service_price": ("sub_total", "service_price"), "sub_total.tax_price": ("sub_total", "tax_price"),
    "sub_total.discount_price": ("sub_total", "discount_price"), "total.total_price": ("total", "total_price"),
}


def ringkas_eda(gts: list[dict]) -> dict:
    """Kelengkapan label, sebaran total, dan seberapa sering hitungan struk cocok. Tanpa gambar."""
    from statistics import mean, median

    from features.dl_cord import _sebagai_list

    n = len(gts)
    lengkap = {}
    for label, (blok, kunci) in FIELD_LABEL.items():
        if blok == "menu":
            baris = [b for g in gts for b in _sebagai_list(g.get("menu"))]
            lengkap[label] = round(sum(kunci in b for b in baris) / len(baris), 3) if baris else 0
        else:
            lengkap[label] = round(sum(isinstance(g.get(blok), dict) and kunci in g[blok] for g in gts) / n, 3)
    struk = [parse_ke_struk(g) for g in gts]
    total = sorted(s.total for s in struk)
    persentil = {f"p{p}": total[min(int(p / 100 * n), n - 1)] for p in (10, 25, 50, 75, 90)}
    return {
        "jumlah_struk": n,
        "rata_item_per_struk": round(mean(len(s.items) for s in struk), 2),
        "kelengkapan_label": lengkap,
        "total": {"min": total[0], "median": median(total), "rata": round(mean(total)), "maks": total[-1], **persentil},
        "porsi_total_di_bawah": {str(b): round(sum(t <= b for t in total) / n, 3) for b in (50000, 75000, 100000, 150000)},
        "subtotal_service_pajak_sama_total": round(sum(s.subtotal + s.service + s.pajak == s.total for s in struk) / n, 3),
        "jumlah_item_sama_subtotal": round(sum(sum(i.harga_baris for i in s.items) == s.subtotal for s in struk) / n, 3),
        "ada_diskon": lengkap["sub_total.discount_price"],
    }


def jalankan_eda(args):
    hasil = {}
    for split in args.split:
        data = muat_cord(split).remove_columns("image")
        hasil[split] = ringkas_eda([gt_parse(b) for b in data])
    label = "_".join(args.split)
    (AKAR / "docs" / f"eda_cord_{label}.json").write_text(json.dumps(hasil, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(hasil, indent=2, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="perintah", required=True)
    e = sub.add_parser("eval", help="jalankan model pada CORD dan hitung metrik")
    e.add_argument("--label", required=True, help="nama hasil, misalnya donut_pretrained")
    e.add_argument("--model", help="folder checkpoint atau nama model HF (bawaan: pilihan otomatis dl_extract)")
    e.add_argument("--split", default="test", choices=["train", "validation", "test"])
    e.add_argument("--n", type=int, default=100)
    k = sub.add_parser("ekspor", help="ekspor tabel item dan total dari label CORD")
    k.add_argument("--split", nargs="+", default=["test", "validation"], choices=["train", "validation", "test"])
    k.add_argument("--gambar", type=int, default=0, help="simpan N foto struk uji ke data/contoh_struk (untuk demo)")
    d =sub.add_parser("eda", help="kelengkapan label, sebaran total, dan cek hitungan dari label CORD")
    d.add_argument("--split", nargs="+", default=["test", "validation"], choices=["train", "validation", "test"])
    args = ap.parse_args()
    {"eval": jalankan_eval, "ekspor": jalankan_ekspor, "eda": jalankan_eda}[args.perintah](args)


if __name__ == "__main__":
    main()
