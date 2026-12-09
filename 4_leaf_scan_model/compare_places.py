"""Right answers on each left-out place, for several leave-one-set-out folders side by side (9 Dec 2026).

Leaf scan is a PROPOSED feature. Each folder holds one sub-folder per left-out photo set, with test_scores.npz written
by train_tomato_scan.py --holdout. Only places that every folder has are averaged, so the averages compare like with
like. "Septoria named" shows the old problem (the model saying Septoria too often).

    cd 4_leaf_scan_model
    .venv-train/bin/python -I compare_places.py loso_v4 loso_v5 loso_v7

Optional: --places a,b,c to choose the places. A folder written as loso_v7+loso_v7_dino means the two models together
(their probabilities averaged; both runs must have the same left-out photos in the same order).
"""
import argparse
from pathlib import Path

import numpy as np


def softmax(z):
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def place_result(folder: Path, place: str):
    parts = [Path(str(folder.parent / x)) for x in folder.name.split("+")]
    files = [f / place / "test_scores.npz" for f in parts]
    if not all(f.is_file() for f in files):
        return None
    ds = [np.load(f) for f in files]
    d = ds[0]
    for e in ds[1:]:
        assert (e["y"] == d["y"]).all() and (e["source"] == d["source"]).all(), "different test photos"
    prob = np.mean([softmax(e["logits"]) for e in ds], axis=0)
    m = d["source"] == place
    cls = [str(c).split("__")[1] for c in d["classes"]]
    yh, y = prob[m].argmax(1), d["y"][m]
    sep = cls.index("septoria_leaf_spot")
    named = int((yh == sep).sum())
    return {"n": int(m.sum()), "right": float((yh == y).mean()), "sep_named": named,
            "sep_right": int(((yh == sep) & (y == sep)).sum()), "sep_real": int((y == sep).sum())}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--places", default="")
    a = ap.parse_args()
    folders = [Path(f) for f in a.folders]
    if a.places:
        places = a.places.split(",")
    else:
        places = sorted({p.name for f in folders if "+" not in f.name for p in f.iterdir()
                         if (p / "test_scores.npz").is_file()})
    res = {(f.name, p): place_result(f, p) for f in folders for p in places}
    w = max(len(f.name) for f in folders) + 2
    print("place".ljust(28) + "photos  " + "".join(f.name.rjust(w) for f in folders))
    for p in places:
        n = next((r["n"] for f in folders if (r := res[(f.name, p)])), 0)
        cells = "".join((f"{100 * r['right']:.1f}%" if (r := res[(f.name, p)]) else "-").rjust(w) for f in folders)
        print(p.ljust(28) + str(n).rjust(6) + "  " + cells)
    common = [p for p in places if all(res[(f.name, p)] for f in folders)]
    if common:
        print(f"average over the {len(common)} places all folders have:".ljust(36)
              + "".join(f"{100 * np.mean([res[(f.name, p)]['right'] for p in common]):.1f}%".rjust(w) for f in folders))
        for f in folders:
            named = sum(res[(f.name, p)]["sep_named"] for p in common)
            right = sum(res[(f.name, p)]["sep_right"] for p in common)
            real = sum(res[(f.name, p)]["sep_real"] for p in common)
            print(f"  {f.name}: Septoria really {real}, named {named}, right when named {100 * right / max(named, 1):.0f}%")


if __name__ == "__main__":
    main()
