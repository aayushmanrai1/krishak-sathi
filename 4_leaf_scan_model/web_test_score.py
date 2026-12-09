"""Score a tomato scan model on the online test photos, through the server's own photo code (8 Dec 2026; PROPOSED).

Each photo is shrunk and saved as JPEG the way the app does it (web_photo_scan_test.like_the_app), checked by
app.photo_rules.decode_photo, prepared by app.scan_engine.preprocess, then scored by the given ONNX model. The right
answer is the disease in the photo's file name (from its Wikimedia title; see sources.csv). Works for the installed model
or a new candidate (its .onnx and _labels.json), so a candidate can be judged BEFORE it is installed.

    cd 1_backend_server
    .venv/bin/python -I ../4_leaf_scan_model/web_test_score.py "$PWD" models/tomato_scan.onnx models/tomato_scan_labels.json \
        ../5_data_and_sources/tomato/scan_test_web/test_100_photos_2026-12-08 results_installed.json
"""
import base64
import io
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

backend, model_file, labels_file, test_dir, out_json = (Path(a) for a in sys.argv[1:6])
sys.path.insert(0, str(backend))
from app.photo_rules import decode_photo  # noqa: E402
from app.scan_engine import preprocess, softmax  # noqa: E402
import onnxruntime as ort  # noqa: E402

MAX_BYTES = 240000


def like_the_app(path: Path) -> str:
    """photo_pick.dart: longest side at most 1280 px, JPEG quality 82/70/58 until it fits, then smaller."""
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    side = 1280
    for _ in range(6):
        if max(im.size) > side:
            im.thumbnail((side, side))
        for q in (82, 70, 58):
            b = io.BytesIO()
            im.save(b, "JPEG", quality=q)
            if len(b.getvalue()) <= MAX_BYTES:
                return base64.b64encode(b.getvalue()).decode()
        side = round(side * 0.75)
    raise SystemExit(f"{path.name}: could not shrink")


meta = json.loads(labels_file.read_text(encoding="utf-8"))
classes = meta["classes"]
sess = ort.InferenceSession(str(model_file), providers=["CPUExecutionProvider"])
inp = sess.get_inputs()[0].name
skip = set()
if (test_dir / "excluded.txt").exists():   # photos removed by the copy check (copies of training photos)
    skip = {ln.strip() for ln in (test_dir / "excluded.txt").read_text().splitlines() if ln.strip()}
results, per = [], defaultdict(Counter)
for p in sorted((test_dir / "photos").iterdir()):
    if p.name in skip or p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
        continue
    truth = "tomato__" + p.name.split("__", 1)[0]
    if truth not in classes:
        continue
    data = preprocess(decode_photo(like_the_app(p)), int(meta["input_size"]), meta["mean"], meta["std"])
    prob = softmax(sess.run(None, {inp: data})[0][0])
    order = np.argsort(-np.asarray(prob))
    guess = classes[int(order[0])]
    results.append({"file": p.name, "truth": truth, "guess": guess, "confidence": round(float(prob[order[0]]), 3),
                    "top3": [(classes[int(i)], round(float(prob[i]), 3)) for i in order[:3]]})
    per[truth]["n"] += 1
    per[truth]["right"] += guess == truth
n = len(results)
right = sum(r["guess"] == r["truth"] for r in results)
named = Counter(r["guess"] for r in results)
print(f"model {model_file} ({meta.get('trained', '?')}, {meta.get('input_size')} px)")
print(f"photos {n}   right {right}/{n} = {100 * right / max(n, 1):.1f}%")
for c in sorted(per):
    print(f"  {c[8:]:38s} {per[c]['right']:3d}/{per[c]['n']:3d}   named {named[c]:3d} times")
print("average of per-disease accuracy: %.1f%%" % (100 * np.mean([per[c]["right"] / per[c]["n"] for c in per])))
out_json.write_text(json.dumps({"model": str(model_file), "n": n, "right": right, "results": results}, indent=1),
                    encoding="utf-8")
