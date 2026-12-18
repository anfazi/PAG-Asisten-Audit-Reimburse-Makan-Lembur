"""Fitur 1 (DL), milik Anggota 1: foto struk -> Struk.

Model: Donut (OCR-free, gambar langsung menjadi JSON berformat label CORD).
- Bila ada hasil fine-tune tim di `models/donut-cord/` (unduh dari Google Drive), itu yang dipakai.
- Bila tidak ada, dipakai Donut yang sudah dilatih pada CORD (`naver-clova-ix/donut-base-finetuned-cord-v2`)
  sebagai pembanding dan cadangan.

Pengaturan lewat variabel lingkungan (opsional):
- `DL_MODEL`: folder checkpoint atau nama model Hugging Face, untuk menimpa pilihan otomatis di atas.
- `DL_TASK_PROMPT`: token awal dekoder, bawaan `<s_cord-v2>` (sama untuk pretrained dan fine-tune tim).
"""
import io
import os
import re
from functools import lru_cache
from pathlib import Path

from features.dl_cord import parse_ke_struk
from schemas import Struk


MODEL_PRETRAINED = "naver-clova-ix/donut-base-finetuned-cord-v2"
FOLDER_FINETUNE = Path(__file__).resolve().parent.parent / "models" / "donut-cord"
TASK_PROMPT = "<s_cord-v2>"


def nama_model() -> str:
    if os.getenv("DL_MODEL"):
        return os.environ["DL_MODEL"]
    if (FOLDER_FINETUNE / "config.json").exists():
        return str(FOLDER_FINETUNE)
    return MODEL_PRETRAINED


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
    if not image_bytes:
        raise ValueError("Gambar struk kosong")
    return parse_ke_struk(baca_json(image_bytes))
