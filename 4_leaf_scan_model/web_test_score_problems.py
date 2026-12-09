"""Score the tomato scan on the "20 problems of Koshi Province" photos (9 Dec 2026; leaf scan is a PROPOSED feature).

Same photo path as the app (shrink + JPEG like photo_pick.dart, app.photo_rules.decode_photo, app.scan_engine
preprocess) and the app's own verdict (app.scan_engine.verdict with the model's sure_labels): "likely" (the app says
fairly sure), "unsure" or "not_sure". Photos listed in excluded.txt (failed the leaf check by eye or the copy check)
are skipped; at most KEEP photos per problem are scored, in the order of sources.csv (fixed before scoring).

For a problem the model knows (right_label in sources.csv) a photo is right when the top guess is that label. For a
problem it does not know, nothing can be right: the table shows what it said instead and how often the app would
have said "fairly sure" (a wrong "fairly sure" is the harmful case).

    cd 1_backend_server
    .venv/bin/python -I ../4_leaf_scan_model/web_test_score_problems.py "$PWD" models/tomato_scan.onnx models/tomato_scan_labels.json \
        ../5_data_and_sources/tomato/scan_test_web/test_ilam_jhapa_20_problems_2026-12-09
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

backend, model_file, labels_file, test_dir = (Path(a) for a in sys.argv[1:5])
KEEP = 5
sys.path.insert(0, str(backend))
from app.photo_rules import decode_photo  # noqa: E402
from app.scan_engine import preprocess, softmax, verdict  # noqa: E402
import onnxruntime as ort  # noqa: E402
import base64  # noqa: E402
import io  # noqa: E402
from PIL import Image, ImageOps  # noqa: E402


def like_the_app(path: Path) -> str:
    """Same as web_test_score.py: photo_pick.dart shrinks to at most 1280 px and JPEG quality 82/70/58 (<= 240 kB)."""
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    side = 1280
    for _ in range(6):
        if max(im.size) > side:
            im.thumbnail((side, side))
        for q in (82, 70, 58):
            b = io.BytesIO()
            im.save(b, "JPEG", quality=q)
            if len(b.getvalue()) <= 240000:
                return base64.b64encode(b.getvalue()).decode()
        side = round(side * 0.75)
    raise SystemExit(f"{path.name}: could not shrink")

meta = json.loads(labels_file.read_text(encoding="utf-8"))
classes = meta["classes"]
sess = ort.InferenceSession(str(model_file), providers=["CPUExecutionProvider"])
inp = sess.get_inputs()[0].name
skip = set()
if (test_dir / "excluded.txt").exists():
    skip = {ln.strip() for ln in (test_dir / "excluded.txt").read_text().splitlines() if ln.strip()}
all_rows = list(csv.DictReader(open(test_dir / "sources.csv", encoding="utf-8")))
rows = [r for r in all_rows if r["file"] and r["file"] not in skip]
kept, count = [], Counter()
for r in rows:
    if count[r["problem"]] < KEEP:
        kept.append(r)
        count[r["problem"]] += 1

short = lambda c: c.split("__", 1)[1]  # noqa: E731
results, per = [], defaultdict(list)
for r in kept:
    data = preprocess(decode_photo(like_the_app(test_dir / "photos" / r["file"])), int(meta["input_size"]),
                      meta["mean"], meta["std"])
    prob = softmax(sess.run(None, {inp: data})[0][0])
    order = np.argsort(-np.asarray(prob))
    preds = [{"crop": "tomato", "condition": short(classes[int(i)]), "confidence": float(prob[i])} for i in order[:3]]
    res = {"file": r["file"], "problem": r["problem"], "right_label": r["right_label"],
           "guess": classes[int(order[0])], "confidence": round(float(prob[order[0]]), 3),
           "top3": [(classes[int(i)], round(float(prob[i]), 3)) for i in order[:3]],
           "verdict": verdict(preds, meta.get("sure_labels")), "page": r["page"]}
    res["right"] = bool(r["right_label"]) and res["guess"] == r["right_label"]
    res["in_top3"] = bool(r["right_label"]) and any(t[0] == r["right_label"] for t in res["top3"])
    results.append(res)
    per[r["problem"]].append(res)

order_keys = list(dict.fromkeys(r["problem"] for r in all_rows))
print(f"model {model_file.name} ({meta.get('network', '?')}); photos scored: {len(results)}\n")
print(f"{'problem':24} {'model knows':12} {'n':>2} {'right':>5} {'top3':>4} {'fairly sure':>11}  what it said")
known_n = known_right = known_top3 = 0
for k in order_keys:
    rs = per.get(k, [])
    if not rs:
        print(f"{k:24} {'':12} {0:2d}   (no usable photo)")
        continue
    knows = bool(rs[0]["right_label"])
    said = Counter(short(r["guess"]) for r in rs).most_common(3)
    likely = [r for r in rs if r["verdict"] == "likely"]
    if knows:
        known_n += len(rs); known_right += sum(r["right"] for r in rs); known_top3 += sum(r["in_top3"] for r in rs)
        sure_txt = f"{len(likely)} ({sum(r['right'] for r in likely)} right)"
        print(f"{k:24} {'yes':12} {len(rs):2d} {sum(r['right'] for r in rs):5d} {sum(r['in_top3'] for r in rs):4d} {sure_txt:>11}  {said}")
    else:
        print(f"{k:24} {'no':12} {len(rs):2d} {'-':>5} {'-':>4} {str(len(likely)) + ' (wrong)':>11}  {said}")
unknown = [r for r in results if not r["right_label"]]
print(f"\nproblems the model knows: {known_right}/{known_n} right ({100 * known_right / max(known_n, 1):.0f} %), "
      f"truth in top 3: {known_top3}/{known_n}")
print(f"problems it does not know: {len(unknown)} photos; app would say 'fairly sure' (always wrong) on "
      f"{sum(r['verdict'] == 'likely' for r in unknown)}; 'unsure' {sum(r['verdict'] == 'unsure' for r in unknown)}; "
      f"'not sure' {sum(r['verdict'] == 'not_sure' for r in unknown)}")
(test_dir / "results_installed_model.json").write_text(
    json.dumps({"model": model_file.name, "model_sha256": meta.get("model_sha256"), "results": results}, indent=1),
    encoding="utf-8")
