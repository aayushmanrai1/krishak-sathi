"""Quick test (8 Dec 2026; leaf scan is a PROPOSED feature): does BioCLIP cope with NEW places better than our own model?

BioCLIP (open_clip ViT-B-16 trained on millions of labelled plant and animal photos, weights in bioclip/, MIT licence)
turns each photo into 512 numbers (a "fingerprint"). find_cross_set_copies.py already saved these for every photo of a
work folder. Here a small classifier is trained on the fingerprints, leave-one-set-out: one whole photo set (one place)
is left out of training and the classifier is tested on all its photos, exactly like the loso_* runs. Training photos
are weighted with the same rule as train_tomato_scan.py (sample_weights: every disease equally, lab share, every field
set of a disease equally).

    cd 4_leaf_scan_model
    .venv-train/bin/python -I bioclip_probe_loso.py tomato_work_v5 <fingerprints.npz> [--hidden 0|512] [--wd 1e-4]

Prints per place: photos, right %, and how often "Septoria" was said and was right. Nothing here is installed in the app.
"""
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_tomato_scan import sample_weights  # noqa: E402

PLACES = ["pakistan_field", "plantdoc_web", "netrokona_field", "bangladesh_rachin_field", "bangladesh_hossain_field",
          "ghana_ccmt_field", "bangladesh_pirojpur_field"]
TEST_ONLY = {"bangladesh_field_heldout", "wikimedia_web"}


def train_classifier(X, y, w, n_classes, hidden, wd, epochs=60, seed=0):
    torch.manual_seed(seed)
    d = X.shape[1]
    model = (torch.nn.Linear(d, n_classes) if hidden == 0 else
             torch.nn.Sequential(torch.nn.Linear(d, hidden), torch.nn.GELU(), torch.nn.Dropout(0.3),
                                 torch.nn.Linear(hidden, n_classes)))
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=wd)
    X, y = torch.tensor(X), torch.tensor(y)
    p = torch.tensor(w, dtype=torch.float64)
    p = p / p.sum()
    steps = max(1, len(X) // 256)
    for _ in range(epochs):
        idx = torch.multinomial(p, steps * 256, replacement=True).view(steps, 256)
        for b in idx:
            loss = torch.nn.functional.cross_entropy(model(X[b] * 10), y[b], label_smoothing=0.1)
            opt.zero_grad()
            loss.backward()
            opt.step()
    model.eval()
    return model


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("fingerprints")
    ap.add_argument("--hidden", type=int, default=0, help="0 = straight line (logistic regression); else one hidden layer")
    ap.add_argument("--wd", type=float, default=1e-4)
    ap.add_argument("--lab-share", type=float, default=0.3)
    ap.add_argument("--places", default=",".join(PLACES))
    ap.add_argument("--save-scores", default=None, help="folder: write <place>.npz with the probabilities")
    args = ap.parse_args()
    torch.set_num_threads(4)

    rows = list(csv.DictReader(open(Path(args.work) / "index.csv", encoding="utf-8")))
    E = np.load(args.fingerprints)["E"].astype(np.float32)
    assert len(E) == len(rows), "fingerprints do not match this work folder"
    classes = sorted({r["label"] for r in rows if r["source"] not in TEST_ONLY})
    ci = {c: i for i, c in enumerate(classes)}
    sep = ci.get("tomato__septoria_leaf_spot")
    total_n = total_right = 0
    per_place = []
    for place in args.places.split(","):
        tr = [i for i, r in enumerate(rows) if r["split"] == "train" and r["source"] != place
              and r["source"] not in TEST_ONLY and r["label"] in ci]
        te = [i for i, r in enumerate(rows) if r["source"] == place and r["label"] in ci]
        w = sample_weights([rows[i] for i in tr], args.lab_share, True)
        y_tr = np.array([ci[rows[i]["label"]] for i in tr])
        model = train_classifier(E[tr], y_tr, w, len(classes), args.hidden, args.wd)
        with torch.no_grad():
            prob = torch.softmax(model(torch.tensor(E[te]) * 10), 1).numpy()
        y = np.array([ci[rows[i]["label"]] for i in te])
        yh = prob.argmax(1)
        named = int((yh == sep).sum())
        right_sep = int(((yh == sep) & (y == sep)).sum())
        total_n += len(te)
        total_right += int((yh == y).sum())
        per_place.append((yh == y).mean())
        print(f"{place:26s} n {len(te):5d}  right {100 * (yh == y).mean():5.1f}%  | Septoria really {(y == sep).sum():4d}"
              f"  named {named:4d}  right when named {100 * right_sep / max(named, 1):3.0f}%", flush=True)
        if args.save_scores:
            Path(args.save_scores).mkdir(parents=True, exist_ok=True)
            np.savez(Path(args.save_scores) / f"{place}.npz", prob=prob, y=y, classes=np.array(classes))
    print(f"average over places: {100 * np.mean(per_place):.1f}%   all photos together: {total_right}/{total_n} = "
          f"{100 * total_right / total_n:.1f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
