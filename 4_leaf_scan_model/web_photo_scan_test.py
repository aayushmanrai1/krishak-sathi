"""Run web photos through the server's own scan code, prepared the way the app prepares a photo (PROPOSED; 8 Dec 2026).

Same steps as POST /api/scan: scan_crop(None) -> tomato -> the installed tomato model; decode_photo; book_key_for_scan.

    cd 1_backend_server
    .venv/bin/python -I ../4_leaf_scan_model/web_photo_scan_test.py "$PWD" ../5_data_and_sources/tomato/scan_test_web/test_10_photos_2026-12-08/photos /tmp/results.json 240000
"""
import base64, csv, io, json, sys
from pathlib import Path
backend = Path(sys.argv[1]); photos = Path(sys.argv[2]); out_json = Path(sys.argv[3])
sys.path.insert(0, str(backend))
from PIL import Image, ImageOps
from app.photo_rules import decode_photo
from app.problem_rules import book_key_for_scan
from app.scan_engine import engine_for, scan_crop

MAX_BYTES = int(sys.argv[4])

def like_the_app(path):
    """photo_pick.dart: longest side at most 1280 px, JPEG quality 82/70/58 until it fits, then smaller."""
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    side = 1280
    for _ in range(6):
        if max(im.size) > side:
            im.thumbnail((side, side))
        for q in (82, 70, 58):
            b = io.BytesIO(); im.save(b, "JPEG", quality=q)
            if len(b.getvalue()) <= MAX_BYTES:
                return base64.b64encode(b.getvalue()).decode()
        side = round(side * 0.75)
    raise SystemExit(f"{path.name}: could not shrink")

crop = scan_crop(None)          # what POST /api/scan does now: tomato only
engine = engine_for(crop)
results = []
for p in sorted(x for x in photos.iterdir() if x.suffix.lower() in (".jpg", ".jpeg", ".png")):
    jpeg = decode_photo(like_the_app(p))
    out = engine.predict(jpeg, crop)
    for g in out["predictions"]:
        g["book_key"] = book_key_for_scan(g["crop"], g["condition"])
    results.append({"photo": p.name, **out})
    print(p.name, out["model"], out["verdict"], [(g["condition"], g["confidence"]) for g in out["predictions"]], flush=True)
out_json.write_text(json.dumps(results, indent=1))
