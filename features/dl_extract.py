"""Fitur 1 (DL), milik Anggota 1: foto struk -> Struk."""
from schemas import Item, Struk


def extract(image_bytes: bytes) -> Struk:
    # TODO Anggota 1: ganti dengan model LayoutLMv3 hasil fine-tune (cadangan: Donut pretrained).
    # Stub: selalu mengembalikan contoh struk CORD, apa pun gambarnya.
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
