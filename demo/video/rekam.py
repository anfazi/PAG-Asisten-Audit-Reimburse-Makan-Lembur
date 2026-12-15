"""Merekam video demo tanpa suara: kotak sorot, zoom, dan keterangan. Butuh: py -m pip install playwright; py -m playwright install ffmpeg
Jalankan app dulu: $env:MODE_DEMO="1"; py -m streamlit run app.py --server.port 8602 --server.headless true
Lalu: py demo/video/rekam.py  -> demo/video/hasil/demo_klaim.webm"""
import pathlib
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
OUT = HERE / "hasil"
OUT.mkdir(exist_ok=True)
STRUK = OUT / "struk_contoh.png"
URL = "http://localhost:8602"
W, H = 1100, 820

img = Image.new("RGB", (600, 900), "white")  # foto struk contoh (isinya tidak dibaca di mode demo)
d = ImageDraw.Draw(img)
for i, t in enumerate(["WARUNG CONTOH", "", "NASI GORENG SPESIAL 2   50.000", "AYAM BAKAR 1            30.000",
                       "ES TEH MANIS 2          20.000", "", "SUBTOTAL               100.000", "PAJAK 10%               10.000",
                       "TOTAL                  110.000"]):
    d.text((40, 60 + i * 40), t, fill="black")
img.save(STRUK)

CSS = ("html:not(.siap){background:#fff!important}html:not(.siap) body{opacity:0!important}"
       "html:not(.siap)::before{content:'Demo: Asisten audit reimburse makan lembur';position:fixed;inset:0;z-index:99999;"
       "display:flex;align-items:center;justify-content:center;background:#fff;color:#0b1020;font:700 38px Segoe UI,sans-serif}"
       "[data-testid=stSidebar],[data-testid=stSidebarCollapsedControl],[data-testid=stToolbar],"
       "[data-testid=stHeader]{display:none!important}"
       "[data-testid=stAppViewContainer]{transition:transform .9s ease}")
BANNER = """(t)=>{let b=document.getElementById('kap');if(!b){b=document.createElement('div');b.id='kap';
b.style.cssText='position:fixed;left:0;right:0;bottom:0;z-index:99999;background:#0b1020;color:#fff;font:600 22px Segoe UI,sans-serif;padding:18px 40px;line-height:1.4;text-align:center';
document.body.appendChild(b);document.body.style.paddingBottom='120px'}b.textContent=t}"""
KOTAK = """(r)=>{let k=document.getElementById('kotak');if(!k){k=document.createElement('div');k.id='kotak';
k.style.cssText='position:fixed;z-index:99998;pointer-events:none;border:4px solid #ffb020;border-radius:12px;box-shadow:0 0 0 4000px rgba(11,16,32,.55);transition:all .4s ease';
document.body.appendChild(k)}
if(!r){k.remove();return}
k.style.left=(r.x-10)+'px';k.style.top=(r.y-8)+'px';k.style.width=(r.w+20)+'px';k.style.height=(r.h+16)+'px'}"""
ZOOM = """(a)=>{const c=document.querySelector('[data-testid=stAppViewContainer]');
if(!a){c.style.transform='none';return}
const b=c.getBoundingClientRect();c.style.transformOrigin=(a.cx-b.left)+'px '+(a.cy-b.top)+'px';c.style.transform='scale('+a.s+')'}"""


# gaya dipasang sejak dokumen dibuat (tiap halaman baru), supaya sidebar tidak sempat terlihat
INIT = ("(()=>{const pasang=()=>{if(!document.documentElement){setTimeout(pasang,1);return}"
        "const s=document.createElement('style');s.textContent=%r;document.documentElement.appendChild(s)};pasang()})()" % CSS)


def siap(page):
    page.wait_for_selector("button:has-text('Baca struk')", state="attached", timeout=30000)
    page.wait_for_timeout(1200)  # beri waktu semua widget selesai digambar
    page.evaluate("document.documentElement.classList.add('siap')")


def cap(page, teks, detik):
    page.evaluate(BANNER, teks)
    page.wait_for_timeout(int(detik * 1000))


def gabung(locs):
    bs = [l.bounding_box() for l in locs]
    x0, y0 = min(b["x"] for b in bs), min(b["y"] for b in bs)
    x1, y1 = max(b["x"] + b["width"] for b in bs), max(b["y"] + b["height"] for b in bs)
    return x0, y0, x1, y1


def sorot(page, locs, teks, detik, skala=1.5):
    """Perbesar area, beri kotak sorot, tampilkan keterangan, lalu kembalikan."""
    locs[0].scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    x0, y0, x1, y1 = gabung(locs)
    skala = min(skala, (W - 120) / max(x1 - x0, 1))
    page.evaluate(ZOOM, {"cx": (x0 + x1) / 2, "cy": (y0 + y1) / 2, "s": skala})
    page.wait_for_timeout(1100)
    x0, y0, x1, y1 = gabung(locs)  # posisi setelah diperbesar
    page.evaluate(KOTAK, {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0})
    cap(page, teks, detik)
    page.evaluate(KOTAK, None)
    page.evaluate(ZOOM, None)
    page.wait_for_timeout(1000)


def baca_dan_periksa(page, orang):
    siap(page)
    page.get_by_label("Jumlah orang").fill(str(orang))
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    page.set_input_files("input[type=file]", str(STRUK))
    page.wait_for_timeout(800)
    page.get_by_role("button", name="Baca struk", exact=True).click()
    page.get_by_role("button", name="Periksa klaim →").wait_for(timeout=20000)
    page.wait_for_timeout(800)


def langkah2(page):
    page.get_by_role("button", name="Periksa klaim →").click()
    page.wait_for_selector("text=Total struk cocok", timeout=20000)
    page.wait_for_timeout(600)


def keputusan(page):
    return page.locator("[data-testid=stHorizontalBlock]", has_text="Diajukan").last


with sync_playwright() as p:
    br = p.chromium.launch(channel="msedge")
    ctx = br.new_context(viewport={"width": W, "height": H}, record_video_dir=str(OUT), record_video_size={"width": W, "height": H})
    ctx.add_init_script(INIT)
    page = ctx.new_page()

    # ---- Bagian 1: alur lurus, skenario Disetujui ----
    page.goto(URL + "/?skenario=Disetujui")
    siap(page)
    cap(page, "Asisten audit reimburse makan lembur: dari foto struk ke keputusan klaim dalam 4 langkah.", 4)
    cap(page, "Langkah 1 · Baca struk (DL). Karyawan mengisi data lembur dan mengunggah foto struk.", 3)
    page.get_by_label("Jumlah orang").fill("2")
    page.keyboard.press("Enter")
    page.wait_for_timeout(800)
    page.set_input_files("input[type=file]", str(STRUK))
    cap(page, "Foto struk diunggah, lalu model DL membacanya.", 2)
    page.get_by_role("button", name="Baca struk", exact=True).click()
    page.get_by_role("button", name="Periksa klaim →").wait_for(timeout=20000)
    cap(page, "Hasil baca muncul sebagai tabel item. Karyawan bisa mengoreksi bila ada yang salah baca.", 5)
    langkah2(page)
    cap(page, "Langkah 2 · Periksa klaim (ML + aturan).", 2)
    sorot(page, [keputusan(page)], "Keputusan: DISETUJUI. Nominal disetujui sama dengan nominal yang diajukan.", 5)
    sorot(page, [page.locator("ul", has_text="Total struk cocok").first], "Keenam pemeriksaan LOLOS, jadi klaim disetujui.", 5)
    page.get_by_role("button", name="3 · Jelaskan").click()
    page.wait_for_selector("text=Draf pesan", timeout=15000)
    cap(page, "Langkah 3 · Jelaskan (GenAI + RAG): penjelasan dan draf pesan. GenAI tidak mengubah keputusan atau nominal.", 5)
    sorot(page, [page.get_by_role("button", name="Minuman apa yang boleh diklaim?")], "Pengguna bisa bertanya soal kebijakan lewat contoh pertanyaan.", 4, 1.3)
    page.get_by_role("button", name="Lihat ringkasan").click()
    page.wait_for_selector("text=Ringkasan klaim", timeout=15000)
    cap(page, "Langkah 4 · Ringkasan: keputusan, nominal, dan hasil tiap tahap.", 4)

    # ---- Bagian 2: Perlu review ----
    page.goto(URL + "/?skenario=Perlu%20review")
    baca_dan_periksa(page, 1)
    cap(page, "Contoh status lain: PERLU REVIEW. Struk Rp304.326 diajukan untuk 1 orang.", 4)
    langkah2(page)
    sorot(page, [page.locator("li", has_text="Melebihi batas per orang"), page.locator("li", has_text="Pola klaim janggal")],
          "PERLU REVIEW: ada yang tidak wajar. Melebihi batas per orang dan pola klaim janggal.", 7, 1.35)
    sorot(page, [keputusan(page)], "Nominal dipotong ke batas Rp75.000 dari Rp304.326 yang diajukan, lalu ditinjau manusia.", 6)

    # ---- Bagian 3: Ditolak ----
    page.goto(URL + "/?skenario=Ditolak")
    baca_dan_periksa(page, 1)
    cap(page, "Contoh status lain: DITOLAK. Struk wajar, tetapi tidak ada catatan lembur.", 4)
    langkah2(page)
    sorot(page, [page.locator("li", has_text="Tidak ada catatan lembur pada tanggal ini")],
          "DITOLAK: syarat dasar tidak terpenuhi. Tidak ada catatan lembur pada tanggal itu.", 7, 1.5)
    sorot(page, [keputusan(page)], "Klaim ditolak, nominal disetujui Rp0. Item terlarang seperti alkohol juga berakhir ditolak.", 6)

    ctx.close()
    br.close()
print("selesai:", list(OUT.glob("*.webm")))
