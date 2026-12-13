"""Fitur 3 (GenAI + RAG), milik Anggota 3: HasilAnalisis -> Penjelasan."""
from schemas import FormKlaim, HasilAnalisis, Penjelasan, Struk


def explain(hasil: HasilAnalisis, struk: Struk, form: FormKlaim) -> Penjelasan:
    # TODO Anggota 3: RAG atas dokumen kebijakan + LLM lewat API (kunci dari .env).
    # Stub: teks tetap. Keputusan dan nominal berasal dari `hasil`, jangan diubah di sini.
    return Penjelasan(
        ringkasan=(
            f"[STUB] Status klaim: {hasil.status}. "
            f"Nominal disetujui Rp{hasil.nominal_disetujui:,}".replace(",", ".") + "."
        ),
        draf_pesan=f"[STUB] Halo {form.nama}, klaim Anda perlu ditinjau. Mohon tunggu konfirmasi.",
    )


def answer(pertanyaan: str, hasil: HasilAnalisis) -> str:
    # TODO Anggota 3: jawab dari kebijakan (RAG) dan hasil analisis lewat LLM.
    # Stub: jawaban contoh per kata kunci, hanya untuk memperlihatkan bentuk hasil akhir.
    q = pertanyaan.lower()
    if "janggal" in q:
        return "[CONTOH] Pola janggal berarti klaim berbeda jauh dari pola yang lazim, misalnya jumlah porsi tidak wajar untuk jumlah orang yang diisi, sehingga ditandai untuk ditinjau."
    if "minuman" in q or "alkohol" in q:
        return "[CONTOH] Minuman non-alkohol boleh diklaim. Alkohol tidak boleh (Pasal 3)."
    if "batas" in q:
        return "[CONTOH] Batasnya Rp75.000 per orang per makan (Pasal 2). Untuk 2 orang, batasnya Rp150.000."
    if "kenapa" in q or "disetujui" in q:
        return f"[CONTOH] Nominal disetujui Rp{hasil.nominal_disetujui:,}".replace(",", ".") + " karena total klaim melebihi batas per orang (Pasal 2), jadi hanya disetujui sampai batas."
    return "[CONTOH] Pertanyaan ini belum punya jawaban contoh. Nanti dijawab dari kebijakan dan hasil analisis."
