"""Kontrak data antar-fitur. Ubah file ini hanya setelah disepakati seluruh anggota."""
from dataclasses import dataclass, field


@dataclass
class Item:
    nama: str
    qty: int
    harga_baris: int  # harga total baris (qty x harga satuan), sama seperti label CORD


@dataclass
class Struk:  # output Fitur 1 (DL)
    items: list[Item]
    subtotal: int
    service: int
    pajak: int
    total: int


@dataclass
class FormKlaim:  # isian karyawan; toko dan tanggal tidak ada di label CORD
    nama: str
    tanggal: str  # "YYYY-MM-DD"
    jam_mulai: str  # "HH:MM"
    jam_selesai: str  # "HH:MM"
    jumlah_orang: int = 1


@dataclass
class Pemeriksaan:
    nama: str  # total_cocok, ada_lembur, batas_per_orang, item_terlarang, pola_janggal, klaim_ganda
    hasil: str  # lolos | melebihi | janggal | gagal
    detail: dict = field(default_factory=dict)


@dataclass
class HasilAnalisis:  # output Fitur 2 (ML + aturan)
    kategori: dict[str, str]  # nama item -> makanan | minuman | terlarang | lainnya
    pemeriksaan: list[Pemeriksaan]
    status: str  # disetujui | perlu_review | ditolak
    nominal_disetujui: int


@dataclass
class Penjelasan:  # output Fitur 3 (GenAI)
    ringkasan: str
    draf_pesan: str
