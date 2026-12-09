"""Crop check EXPERIMENT (3 Dec 2026, Proposed; not used by the app): BioCLIP as 'eyes' + a tiny trained last layer:
is this a tomato leaf or not?

Run from 4_leaf_scan_model/:  .venv-train/bin/python -I crop_check_experiment.py bioclip tomato_work_v3 ~/Downloads <cache.npz>
BioCLIP (imageomics/bioclip, MIT licence, 598.6 MB, SHA-256 e380384f...) is in bioclip/; results in README.md.
Honest tests: (A) leave one tomato photo SET out -> how many of its leaves pass as tomato;
(B) leave one other CROP out entirely -> how many of its leaves wrongly pass as tomato.
args: <bioclip folder> <tomato_work_v3> <Downloads> <cache npz>"""
import csv, io, random, sys, zipfile
from collections import defaultdict
from pathlib import Path
import numpy as np
import torch
import open_clip
from PIL import Image

bio, work, dl, cache = (Path(a) for a in sys.argv[1:5])
random.seed(0)
dev = torch.device("mps" if torch.backends.mps.is_available() else "cpu")

if not cache.exists():
    model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-16", pretrained=None)
    st = torch.load(bio / "open_clip_pytorch_model.bin", map_location="cpu", weights_only=True)
    model.load_state_dict(st.get("state_dict", st))
    model.eval().to(dev)

    def emb(images):
        with torch.no_grad():
            x = torch.stack([preprocess(im) for im in images]).to(dev)
            return torch.nn.functional.normalize(model.encode_image(x), dim=-1).cpu().numpy()

    def zip_images(z, n):
        names = [x for x in z.namelist() if x.lower().endswith((".jpg", ".jpeg", ".png")) and "__MACOSX" not in x]
        for x in random.sample(names, min(n, len(names))):
            try:
                im = Image.open(io.BytesIO(z.read(x))).convert("RGB")
            except Exception:
                continue
            im.thumbnail((512, 512))
            yield im

    items = []  # (crop, source, image)
    by = defaultdict(list)
    for r in csv.DictReader(open(work / "index.csv")):
        by[r["source"]].append(r)
    for s, rs in by.items():
        for r in random.sample(rs, min(300, len(rs))):
            items.append(("tomato", s, Image.open(work / r["file"]).convert("RGB")))
    items += [("chilli", "chilli.zip", im) for im in zip_images(zipfile.ZipFile(dl / "chilli.zip"), 400)]
    items += [("coffee", "coffee1.zip", im) for im in zip_images(zipfile.ZipFile(dl / "coffee 1.zip"), 300)]
    veg = zipfile.ZipFile(dl / "vegetable.zip")
    for info in veg.infolist():
        if info.filename.endswith(".zip"):
            crop = info.filename.split("/")[-1].split()[0].lower()
            items += [(crop, "vegetable.zip", im) for im in zip_images(zipfile.ZipFile(io.BytesIO(veg.read(info))), 100)]
    tea = zipfile.ZipFile(dl / "Tea 2.zip")
    items += [("tea", "tea2.zip", im) for im in zip_images(zipfile.ZipFile(io.BytesIO(tea.read("Tea Compressed Dataset.zip"))), 300)]
    E = np.concatenate([emb([im for _, _, im in items[i:i + 32]]) for i in range(0, len(items), 32)])
    np.savez(cache, E=E, crop=np.array([c for c, _, _ in items]), source=np.array([s for _, s, _ in items]))
    print("embedded", len(items))

z = np.load(cache)
E, crop, source = z["E"], z["crop"], z["source"]
y = (crop == "tomato").astype(np.float32)


def fit(X, Y):
    Xt, Yt = torch.tensor(X), torch.tensor(Y)
    w = torch.zeros(X.shape[1], requires_grad=True); b = torch.zeros(1, requires_grad=True)
    pos = Yt.mean()
    weight = torch.where(Yt > 0.5, 0.5 / pos, 0.5 / (1 - pos))  # tomato and not-tomato count equally
    opt = torch.optim.LBFGS([w, b], max_iter=300)
    def closure():
        opt.zero_grad()
        logit = Xt @ w * 20 + b
        loss = (torch.nn.functional.binary_cross_entropy_with_logits(logit, Yt, reduction="none") * weight).mean() + 1e-3 * (w ** 2).sum()
        loss.backward(); return loss
    opt.step(closure)
    return lambda X2: torch.sigmoid(torch.tensor(X2) @ w * 20 + b).detach().numpy()


others = sorted(set(crop) - {"tomato"})
print("A) a whole TOMATO photo set left out: share of its leaves accepted as tomato")
for s in sorted(set(source[crop == "tomato"])):
    tr = ~((crop == "tomato") & (source == s))
    p = fit(E[tr], y[tr])(E[(crop == "tomato") & (source == s)])
    print(f"   {s:28} n={len(p):4}  accepted {100*np.mean(p >= 0.5):5.1f} %")
print("B) a whole OTHER CROP left out: share of its leaves wrongly accepted as tomato")
for c in others:
    tr = crop != c
    p = fit(E[tr], y[tr])(E[crop == c])
    print(f"   {c:28} n={len(p):4}  wrongly accepted {100*np.mean(p >= 0.5):5.1f} %")

print("C) every crop taught, but HALF of each other crop's photos kept for testing (same photo set, so optimistic)")
rng = np.random.default_rng(0)
test_mask = np.zeros(len(crop), bool)
for c in others:
    idx = np.where(crop == c)[0]; test_mask[rng.choice(idx, len(idx) // 2, replace=False)] = True
f = fit(E[~test_mask], y[~test_mask])
for c in others:
    p = f(E[test_mask & (crop == c)])
    print(f"   {c:28} n={len(p):4}  wrongly accepted {100*np.mean(p >= 0.5):5.1f} %")
