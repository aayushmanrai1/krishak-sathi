"""Crop check EXPERIMENT, all crops (3 Dec 2026, Proposed; not used by the app).

Question: can BioCLIP plus a small trained last layer tell WHICH CROP a leaf photo shows, on photos from a photo set it
has never seen? And, most important for the app: how often does a non-tomato leaf get called "tomato"?

    .venv-train/bin/python -I crop_check_all_crops.py --bioclip bioclip --tomato tomato_work_v3 \
        --crops ../5_data_and_sources/crop_check --downloads ~/Downloads --cache crop_check_emb --out crop_check_report.md

--cache is a folder: each photo set's BioCLIP fingerprints are saved there once, so later runs are quick.
--no-inat leaves out the iNaturalist photos (used for the first run, 3 Dec 2026, while they were still downloading).

Test (leave one photo set out): for every photo set, the last layer is trained on all OTHER sets and tested on that
one. If a crop has only that one set, the crop is unknown to the checker in that run ("never seen"): then the checker
should not call it tomato, and should be unsure.
Up to 300 photos per set are used (picked at random, fixed seed). Paths with "augment" in them are skipped.
"""
import argparse
import csv
import io
import random
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch
from PIL import Image

PER_SET = 300
IMG = (".jpg", ".jpeg", ".png")
GROUP = {"cabbage": "cabbage_family", "cauliflower": "cabbage_family", "broccoli": "cabbage_family"}


def zip_members(z: zipfile.ZipFile, prefix=""):
    """(path, bytes) of every picture in a zip, also inside zips within it; artificial copies skipped."""
    for info in z.infolist():
        name = prefix + info.filename
        if info.is_dir() or "__MACOSX" in name or "augment" in name.lower():
            continue
        if name.lower().endswith(".zip") and info.file_size < 2_500_000_000:
            yield from zip_members(zipfile.ZipFile(io.BytesIO(z.read(info))), name + ":")
        elif name.lower().endswith(IMG):
            yield name, (lambda i=info, zz=z: zz.read(i))


def folder_pictures(root: Path):
    for p in sorted(root.rglob("*")):
        if "augment" in str(p).lower():
            continue
        if p.suffix.lower() in IMG:
            yield str(p.relative_to(root)), p.read_bytes
        elif p.suffix.lower() in (".zip", ".bin") and zipfile.is_zipfile(p):  # download_mendeley_set.py saves zips as .bin
            yield from zip_members(zipfile.ZipFile(p), p.name + ":")


def sources(args):
    """{(crop, set name): [(path, reader)]}"""
    rng = random.Random(0)
    out = defaultdict(list)
    for r in csv.DictReader(open(Path(args.tomato) / "index.csv", encoding="utf-8")):
        out[("tomato", "tomato:" + r["source"])].append((r["file"], (lambda f=Path(args.tomato) / r["file"]: f.read_bytes())))
    crops = Path(args.crops)
    for d in sorted(p for p in crops.iterdir() if p.is_dir() and p.name not in ("inaturalist",)):
        crop = GROUP.get(d.name.split("_")[0], d.name.split("_")[0])
        if d.name.startswith("beans_ibean"):
            import pyarrow.parquet as pq
            for f in sorted(d.glob("*.parquet")):
                for i, img in enumerate(pq.read_table(f).column("image").to_pylist()):
                    out[("beans", "beans:ibean_uganda")].append((f"{f.name}#{i}", (lambda b=img["bytes"]: b)))
            continue
        for path, reader in folder_pictures(d):
            out[(crop, f"{crop}:{d.name}")].append((path, reader))
    credits = crops / "inaturalist" / "credits.csv"
    excluded = set()
    if credits.exists():  # photos marked by check_inaturalist_taxa.py (wrong plant, or listed under two crops)
        excluded = {r["file"] for r in csv.DictReader(credits.open(encoding="utf-8")) if r.get("excluded")}
    for d in sorted(p for p in (crops / "inaturalist").iterdir() if p.is_dir()):
        crop = {"cabbage_family": "cabbage_family", "turnip_rapa": "turnip"}.get(d.name, d.name)
        for p in sorted(d.glob("*.jpg")):
            if f"{d.name}/{p.name}" not in excluded:
                out[(crop, f"{crop}:inaturalist")].append((p.name, p.read_bytes))
    dl = Path(args.downloads).expanduser()
    for path, reader in zip_members(zipfile.ZipFile(dl / "chilli.zip")):
        out[("chilli", "chilli:tm3v4zmh7c_bangladesh")].append((path, reader))
    for path, reader in zip_members(zipfile.ZipFile(dl / "coffee 1.zip")):
        out[("coffee", "coffee:k36wnd6knb_uganda")].append((path, reader))
    for path, reader in zip_members(zipfile.ZipFile(dl / "vegetable.zip")):
        crop = path.split(":")[0].split("/")[-1].split()[0].lower()
        out[(GROUP.get(crop, crop), f"{GROUP.get(crop, crop)}:rh8c5tgg5k_{crop}")].append((path, reader))
    tea = zipfile.ZipFile(dl / "Tea 2.zip")
    inner = zipfile.ZipFile(io.BytesIO(tea.read("Tea Compressed Dataset.zip")))
    for path, reader in zip_members(inner):
        out[("tea", "tea:rrff4vb35m_compressed")].append((path, reader))
    for k in list(out):
        rng.shuffle(out[k])
    return out


def embed_all(args, srcs):
    """BioCLIP picture fingerprints of up to PER_SET photos per set. Each set is saved in the --cache folder as
    <set>.npz, so a later run only works on sets that are new."""
    cache = Path(args.cache)
    cache.mkdir(exist_ok=True)
    model = None
    E, C, S, bad = [], [], [], Counter()
    for (crop, src), items in sorted(srcs.items()):
        f = cache / (src.replace(":", "__") + ".npz")
        if f.exists():
            e = np.load(f, allow_pickle=False)["E"]
            E.append(e)
            C += [crop] * len(e)
            S += [src] * len(e)
            continue
        if model is None:
            import open_clip
            model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-16", pretrained=None)
            st = torch.load(Path(args.bioclip) / "open_clip_pytorch_model.bin", map_location="cpu", weights_only=True)
            model.load_state_dict(st.get("state_dict", st))
            dev = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
            model.eval().to(dev)
        ims, first = [], len(E)
        for path, reader in items:
            if len(ims) >= PER_SET:
                break
            try:
                im = Image.open(io.BytesIO(reader())).convert("RGB")
                im.thumbnail((512, 512))
                ims.append(im)
            except Exception:  # noqa: BLE001
                bad[src] += 1
        if not ims:
            print(f"  {src:45} no readable photos, left out", flush=True)
            continue
        for i in range(0, len(ims), 32):
            with torch.no_grad():
                x = torch.stack([preprocess(im) for im in ims[i:i + 32]]).to(dev)
                E.append(torch.nn.functional.normalize(model.encode_image(x), dim=-1).cpu().numpy())
        np.savez(f, E=np.concatenate(E[first:]))
        C += [crop] * len(ims)
        S += [src] * len(ims)
        print(f"  {src:45} {len(ims):4} photos" + (f" ({bad[src]} unreadable)" if bad[src] else ""), flush=True)
    return np.concatenate(E), C, S


def fit(X, y, n_classes):
    Xt, yt = torch.tensor(X), torch.tensor(y)
    counts = torch.bincount(yt, minlength=n_classes).float().clamp(min=1)
    W = torch.zeros(X.shape[1], n_classes, requires_grad=True)
    b = torch.zeros(n_classes, requires_grad=True)
    opt = torch.optim.LBFGS([W, b], max_iter=300)

    def closure():
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(Xt @ W * 20 + b, yt, weight=1.0 / counts) + 1e-3 * (W ** 2).sum()
        loss.backward()
        return loss
    opt.step(closure)
    return lambda X2: torch.softmax(torch.tensor(X2) @ W * 20 + b, dim=1).detach().numpy()


def main() -> None:
    ap = argparse.ArgumentParser()
    for a in ("--bioclip", "--tomato", "--crops", "--downloads", "--cache", "--out"):
        ap.add_argument(a, required=True)
    ap.add_argument("--no-inat", action="store_true", help="leave out the iNaturalist photos")
    args = ap.parse_args()
    srcs = sources(args)
    if args.no_inat:
        srcs = {k: v for k, v in srcs.items() if not k[1].endswith(":inaturalist")}
    E, crop, source = embed_all(args, srcs)
    crop, source = np.array(crop), np.array(source)
    lines = ["# Crop check: BioCLIP + small last layer, one photo set left out at a time", "",
             f"Sets: {len(set(source))}, photos: {len(source)}, crops: {len(set(crop))}"
             + (" (iNaturalist left out)" if args.no_inat else "") + ".", "",
             "| Left-out photo set | photos | crop known from other sets? | right crop | called \"tomato\" | called \"tomato\" and sure (≥ 60 %) | top answers | sure (≥ 60 %) |",
             "|---|---|---|---|---|---|---|---|"]
    summary = defaultdict(list)
    for s in sorted(set(source)):
        test = source == s
        train = ~test
        names = sorted(set(crop[train]))
        y = np.array([names.index(c) for c in crop[train]])
        P = fit(E[train], y, len(names))(E[test])
        pred = np.array([names[i] for i in P.argmax(1)])
        c = crop[test][0]
        known = c in names
        right = float(np.mean(pred == c))
        tomato = float(np.mean(pred == "tomato"))
        tomato_sure = float(np.mean((pred == "tomato") & (P.max(1) >= 0.6)))
        sure = float(np.mean(P.max(1) >= 0.6))
        top = ", ".join(f"{k} {v}" for k, v in Counter(pred).most_common(3))
        lines.append(f"| {s} | {int(test.sum())} | {'yes' if known else '**no**'} | {100 * right:.0f} % | {100 * tomato:.0f} % | {100 * tomato_sure:.0f} % | {top} | {100 * sure:.0f} % |")
        summary["tomato" if c == "tomato" else ("other_known" if known else "other_unknown")].append(
            (s, right, tomato, int(test.sum()), tomato_sure))
        print(lines[-1], flush=True)

    def wavg(rows, k):
        n = sum(r[3] for r in rows)
        return sum(r[k] * r[3] for r in rows) / n if n else float("nan")
    lines += ["",
              f"- Tomato photo sets left out ({len(summary['tomato'])}): accepted as tomato **{100 * wavg(summary['tomato'], 1):.0f} %**, "
              f"and sure {100 * wavg(summary['tomato'], 4):.0f} % (photo-weighted).",
              f"- Other crops, crop known from other sets ({len(summary['other_known'])} sets): right crop {100 * wavg(summary['other_known'], 1):.0f} %; "
              f"wrongly called tomato **{100 * wavg(summary['other_known'], 2):.1f} %**, and sure {100 * wavg(summary['other_known'], 4):.1f} %.",
              f"- Other crops never seen by the checker ({len(summary['other_unknown'])} sets): wrongly called tomato "
              f"**{100 * wavg(summary['other_unknown'], 2):.1f} %**, and sure {100 * wavg(summary['other_unknown'], 4):.1f} %."]
    text = "\n".join(lines) + "\n"
    Path(args.out).write_text(text, encoding="utf-8")
    print("\n".join(lines[-3:]))


if __name__ == "__main__":
    main()
