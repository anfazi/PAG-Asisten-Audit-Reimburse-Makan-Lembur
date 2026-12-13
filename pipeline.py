"""Menyambung DL -> ML -> GenAI. Dipisah dua langkah supaya pengguna bisa mengoreksi hasil baca struk."""
from features.dl_extract import extract
from features.genai_explain import explain
from features.ml_analyze import analyze
from schemas import FormKlaim, HasilAnalisis, Penjelasan, Struk


def baca_struk(image_bytes: bytes) -> Struk:
    return extract(image_bytes)


def periksa_klaim(struk: Struk, form: FormKlaim) -> tuple[HasilAnalisis, Penjelasan]:
    hasil = analyze(struk, form)
    return hasil, explain(hasil, struk, form)
