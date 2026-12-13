"""Fitur 2 (ML + aturan), milik Anggota 2: Struk + FormKlaim -> HasilAnalisis."""
from schemas import FormKlaim, HasilAnalisis, Pemeriksaan, Struk

BATAS_PER_ORANG = 75000  # sementara; sesuaikan dengan sebaran total di CORD


def analyze(struk: Struk, form: FormKlaim) -> HasilAnalisis:
    # TODO Anggota 2: kategori item (model), total_cocok, ada_lembur, klaim_ganda (aturan),
    # pola_janggal (Isolation Forest). Stub: hasil tetap untuk struk contoh.
    batas = BATAS_PER_ORANG * form.jumlah_orang
    return HasilAnalisis(
        kategori={i.nama: "makanan" for i in struk.items},
        pemeriksaan=[
            Pemeriksaan("total_cocok", "lolos"),
            Pemeriksaan("ada_lembur", "lolos"),
            Pemeriksaan("batas_per_orang", "melebihi", {"batas": batas, "diajukan": struk.total}),
            Pemeriksaan("item_terlarang", "lolos"),
            Pemeriksaan("pola_janggal", "janggal", {"skor": 0.81}),
        ],
        status="perlu_review",
        nominal_disetujui=min(struk.total, batas),
    )
