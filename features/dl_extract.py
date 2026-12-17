"""Fitur 1 (DL), milik Anggota 1: foto struk -> Struk.

Model: Donut (OCR-free, gambar langsung menjadi JSON berformat label CORD).
- Bila ada hasil fine-tune tim di `models/donut-cord/` (unduh dari Google Drive), itu yang dipakai.
- Bila tidak ada, dipakai Donut yang sudah dilatih pada CORD (`naver-clova-ix/donut-base-finetuned-cord-v2`)
  sebagai pembanding dan cadangan.

Pengaturan lewat variabel lingkungan (opsional):
- `DL_BACKEND`: `auto` (bawaan), `donut`, atau `stub`.
  `auto` memakai Donut bila torch dan transformers terpasang; bila belum, memakai contoh struk
  supaya anggota lain tetap bisa menjalankan aplikasi tanpa memasang torch.
- `DL_MODEL`: folder checkpoint atau nama model Hugging Face, untuk menimpa pilihan otomatis di atas.
- `DL_TASK_PROMPT`: token awal dekoder, bawaan `<s_cord-v2>` (sama untuk pretrained dan fine-tune tim).
"""
import io
import logging
import os
import re
from functools import lru_cache
from pathlib import Path

from features.dl_cord import parse_ke_struk
from schemas import Item, Struk

log = logging.getLogger(__name__)

MODEL_PRETRAINED = "naver-clova-ix/donut-base-finetuned-cord-v2"
FOLDER_FINETUNE = Path(__file__).resolve().parent.parent / "models" / "donut-cord"
TASK_PROMPT = "<s_cord-v2>"


def contoh_struk() -> Struk:
    """Struk contoh dari CORD. Dipakai tes cangkang (gambar kosong) dan mode tanpa torch."""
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


def nama_model() -> str:
    if os.getenv("DL_MODEL"):
        return os.environ["DL_MODEL"]
    if (FOLDER_FINETUNE / "config.json").exists():
        return str(FOLDER_FINETUNE)
    return MODEL_PRETRAINED


def donut_tersedia() -> bool:
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
    except ImportError:
        return False
    return True


@lru_cache(maxsize=2)
def _muat(nama: str):
    """Muat processor dan model sekali saja per proses (Streamlit memanggil extract berulang)."""
    import torch
    from transformers import DonutProcessor, VisionEncoderDecoderModel

    processor = DonutProcessor.from_pretrained(nama)
    model = VisionEncoderDecoderModel.from_pretrained(nama)
    perangkat = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(perangkat).eval()
    return processor, model, perangkat


def baca_json(image, nama: str | None = None) -> dict | list:
    """Jalankan Donut pada satu gambar (PIL.Image atau bytes), kembalikan JSON format CORD."""
    import torch
    from PIL import Image

    if isinstance(image, (bytes, bytearray)):
        image = Image.open(io.BytesIO(image))
    image = image.convert("RGB")
    processor, model, perangkat = _muat(nama or nama_model())
    prompt = os.getenv("DL_TASK_PROMPT", TASK_PROMPT)
    tok = processor.tokenizer
    decoder_input_ids = tok(prompt, add_special_tokens=False, return_tensors="pt").input_ids
    pixel_values = processor(image, return_tensors="pt").pixel_values
    with torch.inference_mode():
        keluaran = model.generate(
            pixel_values.to(perangkat),
            decoder_input_ids=decoder_input_ids.to(perangkat),
            max_length=model.decoder.config.max_position_embeddings,
            pad_token_id=tok.pad_token_id,
            eos_token_id=tok.eos_token_id,
            use_cache=True,
            num_beams=1,
            bad_words_ids=[[tok.unk_token_id]],
        )
    urutan = tok.batch_decode(keluaran)[0]
    urutan = urutan.replace(tok.eos_token, "").replace(tok.pad_token, "")
    urutan = re.sub(r"<.*?>", "", urutan, count=1).strip()  # buang token prompt pertama
    return processor.token2json(urutan)  # dict, atau list dict; parse_ke_struk merapikan keduanya


def extract(image_bytes: bytes) -> Struk:
    backend = os.getenv("DL_BACKEND", "auto").lower()
    if backend == "stub" or not image_bytes:
        return contoh_struk()
    if backend == "auto" and not donut_tersedia():
        log.warning("torch/transformers belum terpasang: Fitur DL memakai contoh struk (stub).")
        return contoh_struk()
    return parse_ke_struk(baca_json(image_bytes))
