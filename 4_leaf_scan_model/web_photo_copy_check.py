"""Are new web photos copies of any photo in the tomato training/test sets? (leaf scan: PROPOSED; 8 Dec 2026)

BioCLIP picture fingerprints (cosine similarity, copy if >= 0.90) and a 64-bit difference hash, against every photo in
the given work folders. Prints the closest training photo for each new photo, writes a CSV and a sheet of pairs.
The fingerprints of the ~19 400 training photos take a few minutes; they are saved in <cache.npz> for next time.

    cd 4_leaf_scan_model
    .venv-train/bin/python -I web_photo_copy_check.py bioclip ../5_data_and_sources/tomato/scan_test_web/test_10_photos_2026-12-08/photos /tmp/train_bioclip_cache.npz \
        /tmp/copy_check.csv /tmp/copy_check_pairs.jpg tomato_work_v4 tomato_work_v3 tomato_work_v2
"""
import csv, sys
from pathlib import Path
import numpy as np, torch
from PIL import Image, ImageDraw, ImageOps

bioclip, new_dir, cache, out_csv, sheet_path = (Path(a) for a in sys.argv[1:6])
works = [Path(a) for a in sys.argv[6:]]

def dhash(im):
    g = np.asarray(im.convert("L").resize((9, 8)), dtype=np.int16)
    return int("".join("1" if b else "0" for b in (g[:, 1:] > g[:, :-1]).flatten()), 2)

rows, seen = [], set()
for w in works:
    for r in csv.DictReader(open(w / "index.csv", encoding="utf-8")):
        if r["sha1"] in seen or not (w / r["file"]).is_file():
            continue
        seen.add(r["sha1"]); rows.append({**r, "path": str(w / r["file"])})
print("training/test photos to compare:", len(rows), flush=True)

import open_clip
model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-16", pretrained=None)
st = torch.load(bioclip / "open_clip_pytorch_model.bin", map_location="cpu", weights_only=True)
model.load_state_dict(st.get("state_dict", st))
dev = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
model.eval().to(dev)

def embed(paths):
    out = []
    for i in range(0, len(paths), 64):
        ims = []
        for p in paths[i:i + 64]:
            im = ImageOps.exif_transpose(Image.open(p)).convert("RGB"); im.thumbnail((512, 512)); ims.append(preprocess(im))
        with torch.no_grad():
            out.append(torch.nn.functional.normalize(model.encode_image(torch.stack(ims).to(dev)), dim=-1).cpu().numpy())
        if i % 3200 == 0:
            print(" ", i, flush=True)
    return np.concatenate(out)

if cache.exists():
    E = np.load(cache)["E"]
else:
    E = embed([r["path"] for r in rows]); np.savez(cache, E=E)
new = sorted(p for p in new_dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
N = embed([str(p) for p in new])
S = N @ E.T
th = np.array([int(r["dhash"]) for r in rows], dtype=np.uint64)
res = []
for i, p in enumerate(new):
    j = int(S[i].argmax())
    h = dhash(ImageOps.exif_transpose(Image.open(p)).convert("RGB"))
    bits = np.unpackbits(np.bitwise_xor(th, np.uint64(h)).view(np.uint8).reshape(-1, 8), axis=1).sum(axis=1)
    k = int(bits.argmin())
    res.append({"photo": p.name, "best_cosine": round(float(S[i, j]), 3), "best_source": rows[j]["source"], "best_label": rows[j]["label"],
                "best_file": rows[j]["path"], "min_dhash_bits": int(bits[k]), "dhash_source": rows[k]["source"]})
    print(res[-1]["photo"], res[-1]["best_cosine"], res[-1]["best_source"], res[-1]["best_label"], "dhash", res[-1]["min_dhash_bits"], flush=True)
with open(out_csv, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(res[0])); w.writeheader(); w.writerows(res)
# sheet: new photo | its closest training photo
W, H = 260, 220
sheet = Image.new("RGB", (2 * W, len(res) * H), "white"); d = ImageDraw.Draw(sheet)
for i, r in enumerate(res):
    for c, p in enumerate([new_dir / r["photo"], Path(r["best_file"])]):
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB"); im.thumbnail((W - 10, H - 30)); sheet.paste(im, (c * W + 5, i * H + 5))
    d.text((5, i * H + H - 22), f'{r["photo"][:28]}', fill="black")
    d.text((W + 5, i * H + H - 22), f'{r["best_source"][:18]} cos {r["best_cosine"]}', fill="black")
sheet.save(sheet_path, quality=85)
