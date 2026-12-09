"""Draw one picture with each web photo, its label, the app's answer and its top 3 guesses (PROPOSED; 8 Dec 2026).

    cd 1_backend_server
    .venv/bin/python -I ../4_leaf_scan_model/web_photo_result_sheet.py ../5_data_and_sources/tomato/scan_test_web/test_10_photos_2026-12-08/photos /tmp/results.json ../5_data_and_sources/tomato/scan_test_web/test_10_photos_2026-12-08/copy_check.csv /tmp/result_sheet.jpg
"""
import csv, json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
photos, results, copies, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
TRUTH = {"early_blight": "early_blight", "late_blight": "late_blight", "septoria": "septoria_leaf_spot",
         "leaf_mold": "leaf_mold", "target_spot": "target_spot"}
NAME = {"early_blight": "Early blight", "late_blight": "Late blight", "septoria_leaf_spot": "Septoria leaf spot",
        "leaf_mold": "Leaf mould", "target_spot": "Target spot", "bacterial_spot": "Bacterial spot", "leaf_miner": "Leaf miner",
        "tomato_mosaic_virus": "Mosaic virus", "healthy": "Healthy", "spider_mites_two_spotted_spider_mite": "Spider mites",
        "tomato_yellow_leaf_curl_virus": "Yellow leaf curl"}
VERDICT = {"likely": "fairly sure", "unsure": "not very sure", "not_sure": "cannot tell"}
cp = {r["photo"]: r for r in csv.DictReader(open(copies))} if copies.is_file() else {}
res = json.loads(results.read_text())
def font(n):
    for f in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf"):
        try: return ImageFont.truetype(f, n)
        except OSError: pass
    return ImageFont.load_default()
F, B, T = font(17), font(19), font(26)
W, H, IMG = 1100, 210, 190
sheet = Image.new("RGB", (W, 70 + H * len(res) + 60), "white"); d = ImageDraw.Draw(sheet)
right1 = sum(1 for r in res if r["predictions"][0]["condition"] == TRUTH[next(k for k in TRUTH if k in r["photo"])])
d.text((15, 18), f"Tomato scan on 10 web photos (8 Dec 2026): right top guess {right1} of {len(res)}", font=T, fill="black")
for i, r in enumerate(res):
    y = 70 + i * H
    truth = TRUTH[next(k for k in TRUTH if k in r["photo"])]
    im = ImageOps.exif_transpose(Image.open(photos / r["photo"])).convert("RGB"); im.thumbnail((IMG, IMG))
    sheet.paste(im, (15, y))
    ok = r["predictions"][0]["condition"] == truth
    d.rectangle((215, y, 225, y + IMG), fill=(46, 125, 50) if ok else (198, 40, 40))
    d.text((240, y), f'{r["photo"].rsplit(".", 1)[0]}   -   photo shows: {NAME[truth]}', font=B, fill="black")
    d.text((240, y + 30), f'App says: {VERDICT[r["verdict"]]}   ({"RIGHT" if ok else "WRONG"} top guess)', font=B,
           fill=(46, 125, 50) if ok else (198, 40, 40))
    for k, g in enumerate(r["predictions"]):
        mark = "  <- the real one" if g["condition"] == truth else ""
        book = f'  [book {g["book_key"]}]' if g.get("book_key") else "  [no book page]"
        d.text((260, y + 64 + k * 26), f'{k + 1}. {NAME.get(g["condition"], g["condition"])}  {round(g["confidence"] * 100)} %{book}{mark}', font=F, fill="black")
    c = cp.get(r["photo"])
    if c:
        d.text((240, y + 148), f'Closest training photo: {c["best_source"]} (similarity {c["best_cosine"]}); not a copy if below 0.90', font=F, fill=(90, 90, 90))
    d.line((15, y + H - 8, W - 15, y + H - 8), fill=(220, 220, 220))
d.text((15, 70 + H * len(res) + 10), "Model: tomato_scan.onnx (installed). Photos prepared like the app (max 1280 px, JPEG) and run through the server's own scan code.", font=F, fill=(90, 90, 90))
sheet.save(out, quality=88)
print("right top guess", right1, "of", len(res))
