"""Copies between photo sets that the dHash check misses (3 Dec 2026; leaf scan is a PROPOSED feature).

For every photo in a prepared work folder (tomato_work_v3), BioCLIP picture fingerprints are compared with the photos
of every OTHER source set. A very close twin (cosine similarity) is often the same picture cropped, resized or with a
watermark. Prints counts per threshold, writes the pairs (>= 0.90) to a CSV and saves a sheet of pairs to check by eye.

    .venv-train/bin/python -I find_cross_set_copies.py tomato_work_v3 bioclip <cache.npz> <sheet.jpg> <pairs.csv>

First result (3 Dec 2026): only Pakistan and PlantDoc share photos; see tomato_pakistan_plantdoc_pairs.csv.
"""
import csv
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageOps

work, bioclip, cache, sheet_path, pairs_csv = (Path(a) for a in sys.argv[1:6])
rows = list(csv.DictReader(open(work / "index.csv", encoding="utf-8")))
if cache.exists():
    E = np.load(cache)["E"]
else:
    import open_clip
    model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-16", pretrained=None)
    st = torch.load(bioclip / "open_clip_pytorch_model.bin", map_location="cpu", weights_only=True)
    model.load_state_dict(st.get("state_dict", st))
    dev = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    model.eval().to(dev)
    out = []
    for i in range(0, len(rows), 64):
        ims = []
        for r in rows[i:i + 64]:
            im = Image.open(work / r["file"]).convert("RGB")
            im.thumbnail((512, 512))
            ims.append(preprocess(im))
        with torch.no_grad():
            out.append(torch.nn.functional.normalize(model.encode_image(torch.stack(ims).to(dev)), dim=-1).cpu().numpy())
        if i % 3200 == 0:
            print(i, flush=True)
    E = np.concatenate(out)
    np.savez(cache, E=E)
src = np.array([r["source"] for r in rows])
E = torch.tensor(E, dtype=torch.float32)
best = np.full(len(rows), -1.0)
best_j = np.zeros(len(rows), dtype=int)
for s in range(0, len(rows), 2048):
    S = (E[s:s + 2048] @ E.T).numpy()
    S[src[s:s + 2048, None] == src[None, :]] = -1
    best[s:s + 2048] = S.max(1)
    best_j[s:s + 2048] = S.argmax(1)
print("photos", len(rows))
for t in (0.90, 0.92, 0.94, 0.96, 0.98):
    m = best >= t
    pairs = {}
    for i in np.where(m)[0]:
        key = tuple(sorted((src[i], src[best_j[i]])))
        pairs[key] = pairs.get(key, 0) + 1
    print(f">= {t}: {m.sum()} photos with a near-twin in another set: {sorted(pairs.items(), key=lambda kv: -kv[1])[:6]}")
with open(pairs_csv, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["similarity", "file", "source", "label", "twin_file", "twin_source", "twin_label"])
    for i in np.argsort(-best):
        if best[i] < 0.90:
            break
        j = best_j[i]
        w.writerow([f"{best[i]:.4f}", rows[i]["file"], src[i], rows[i].get("label", ""), rows[j]["file"], src[j], rows[j].get("label", "")])
# sheet: pairs spread over the similarity range 0.90 .. 1.0 to see where real copies stop
cand = [i for i in np.argsort(-best) if best[i] >= 0.88 and i < best_j[i]]
pick = [cand[k] for k in np.linspace(0, len(cand) - 1, min(28, len(cand))).astype(int)] if cand else []
W = 2 * 128 + 30
sheet = Image.new("RGB", (W * 4, 150 * ((len(pick) + 3) // 4 or 1)), "white")
dr = ImageDraw.Draw(sheet)
for n, i in enumerate(pick):
    x, y = (n % 4) * W, (n // 4) * 150
    for k, idx in enumerate((i, best_j[i])):
        im = ImageOps.exif_transpose(Image.open(work / rows[idx]["file"])).convert("RGB")
        im.thumbnail((128, 128))
        sheet.paste(im, (x + 130 * k, y))
    dr.text((x, y + 130), f"{src[i][:12]}|{src[best_j[i]][:12]} {best[i]:.3f}", fill="black")
sheet.save(sheet_path, quality=85)
print("sheet:", sheet_path)
