"""Fitur 1 (DL), milik Anggota 1: preprocessing dan loop fine-tune Donut pada CORD.

Dipakai notebook `notebooks/03_finetune_donut.ipynb` (Colab, GPU T4). Dipisah ke modul supaya
`json2token` bisa dites di laptop tanpa GPU. torch hanya diimpor di dalam fungsi yang membutuhkannya.

Format target sama dengan Donut pretrained CORD: dekoder dimulai token `<s_cord-v2>`, lalu
`<s_menu><s_nm>...</s_nm>...</s_menu>...`, diakhiri `</s>`. Jadi `dl_extract.baca_json` bisa
memakai checkpoint hasil fine-tune tanpa perubahan.
"""
import json

TASK_TOKEN = "<s_cord-v2>"
IGNORE_ID = -100


def json2token(obj, kunci_baru: set | None = None, urut_kunci: bool = True) -> str:
    """Ubah gt_parse CORD menjadi urutan token Donut. Kunci baru dikumpulkan di `kunci_baru`."""
    if isinstance(obj, dict):
        if len(obj) == 1 and "text_sequence" in obj:
            return str(obj["text_sequence"])
        keluaran = ""
        kunci = sorted(obj.keys(), reverse=True) if urut_kunci else obj.keys()
        for k in kunci:
            if kunci_baru is not None:
                kunci_baru.update({f"<s_{k}>", f"</s_{k}>"})
            keluaran += f"<s_{k}>" + json2token(obj[k], kunci_baru, urut_kunci) + f"</s_{k}>"
        return keluaran
    if isinstance(obj, list):
        return "<sep/>".join(json2token(v, kunci_baru, urut_kunci) for v in obj)
    return str(obj)


def siapkan_model(nama_awal: str = "naver-clova-ix/donut-base", ukuran=(960, 720), max_length: int = 768,
                  contoh_gt: list[dict] | None = None):
    """Muat donut-base, atur ukuran gambar dan panjang maksimum, tambahkan token kunci CORD.

    `ukuran` = (tinggi, lebar). Donut pretrained CORD memakai 1280x960; 960x720 lebih hemat memori T4.
    """
    from transformers import DonutProcessor, VisionEncoderDecoderConfig, VisionEncoderDecoderModel

    config = VisionEncoderDecoderConfig.from_pretrained(nama_awal)
    config.encoder.image_size = list(ukuran)
    config.decoder.max_length = max_length
    processor = DonutProcessor.from_pretrained(nama_awal)
    model = VisionEncoderDecoderModel.from_pretrained(nama_awal, config=config)
    processor.image_processor.size = {"height": ukuran[0], "width": ukuran[1]}
    processor.image_processor.do_align_long_axis = False

    kunci: set = set()
    for gt in contoh_gt or []:
        json2token(gt, kunci)
    baru = sorted(kunci | {TASK_TOKEN, "<sep/>"})
    tambah = processor.tokenizer.add_tokens(baru, special_tokens=False)
    if tambah:
        model.decoder.resize_token_embeddings(len(processor.tokenizer))
    model.config.pad_token_id = processor.tokenizer.pad_token_id
    model.config.decoder_start_token_id = processor.tokenizer.convert_tokens_to_ids(TASK_TOKEN)
    return processor, model


class DatasetCord:
    """Dataset PyTorch: (pixel_values, labels) dari satu split CORD Hugging Face."""

    def __init__(self, data, processor, max_length: int = 768, urut_kunci: bool = True):
        self.data, self.processor, self.max_length = data, processor, max_length
        self.target = [
            json2token(json.loads(b)["gt_parse"], urut_kunci=urut_kunci) + processor.tokenizer.eos_token
            for b in data["ground_truth"]
        ]

    def __len__(self):
        return len(self.data)

    def __getitem__(self, i):
        tok = self.processor.tokenizer
        pixel_values = self.processor(self.data[i]["image"].convert("RGB"), return_tensors="pt").pixel_values[0]
        labels = tok(self.target[i], add_special_tokens=False, max_length=self.max_length,
                     padding="max_length", truncation=True, return_tensors="pt").input_ids[0]
        labels[labels == tok.pad_token_id] = IGNORE_ID
        return pixel_values, labels


def loss_token(logits, labels):
    """Cross-entropy per token tanpa geser ulang: logits posisi t dibandingkan dengan labels posisi t.

    Jangan pakai `model(...).loss` bawaan: di transformers 4.5x VisionEncoderDecoderModel tidak punya
    `loss_type`, jadi jatuh ke `ForCausalLMLoss` yang menggeser labels sekali lagi. Dekoder sudah menerima
    labels yang digeser (`shift_tokens_right`), sehingga model belajar menebak token dua langkah ke depan
    dan hasil generate tidak terbaca (fine-tune 18 Des: loss turun, skor validasi tetap 0).
    """
    import torch.nn.functional as F

    return F.cross_entropy(logits.float().reshape(-1, logits.size(-1)), labels.reshape(-1), ignore_index=IGNORE_ID)


def latih_satu_epoch(model, loader, optimizer, scaler=None, akumulasi: int = 1, log_tiap: int = 50) -> float:
    """Satu epoch dengan fp16 (bila ada `scaler`). Mengembalikan rata-rata loss."""
    import torch

    perangkat = next(model.parameters()).device
    model.train()
    total, n = 0.0, 0
    optimizer.zero_grad()
    for langkah, (pixel_values, labels) in enumerate(loader, start=1):
        labels = labels.to(perangkat)
        with torch.autocast(device_type=perangkat.type, dtype=torch.float16, enabled=scaler is not None):
            logits = model(pixel_values=pixel_values.to(perangkat), labels=labels).logits
        loss = loss_token(logits, labels) / akumulasi
        (scaler.scale(loss) if scaler else loss).backward()
        if langkah % akumulasi == 0:
            if scaler:
                scaler.step(optimizer)
                scaler.update()
            else:
                optimizer.step()
            optimizer.zero_grad()
        total += loss.item() * akumulasi
        n += 1
        if log_tiap and langkah % log_tiap == 0:
            print(f"  langkah {langkah}/{len(loader)} loss {total / n:.4f}")
    return total / max(n, 1)
