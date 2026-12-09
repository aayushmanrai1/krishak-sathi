"""Compare two leave-one-set-out experiments on the SAME photos: with the leaf-miner label and without it.

Status: Implemented (3 Dec 2026). Leaf scan is a PROPOSED feature.

    .venv-train/bin/python -I compare_loso_runs.py --work tomato_work_v3 --with loso_v3 --without loso_v3_noleafminer

Run leave_one_out_report.py on both folders first (it writes the fair temperature for each left-out set).

Why this is needed: a run with --drop leaf_miner also drops the leaf-miner photos from its test, so its own score
looks better than it is for a farmer. A farmer with a leaf-miner leaf still gets an answer, and that answer is wrong.
So the leaf-miner photos of each left-out set are scored here with that run's saved weights and counted.

Per left-out set and model: right, "likely", right when "likely", wrong book link when "likely" (out of all photos),
and how often the answer was "leaf miner". Writes <with>/compare_leaf_miner.md.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn
from torchvision import models, transforms

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "1_backend_server"))
from app.problem_rules import book_key_for_scan  # noqa: E402

SURE = 0.60
LM = "tomato__leaf_miner"


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def book(label: str):
    crop, _, cond = label.partition("__")
    return book_key_for_scan(crop, cond)


def score_photos(run: Path, work: Path, rows: list[dict]) -> tuple[np.ndarray, list[str]]:
    ck = torch.load(run / "tomato_scan_best.pt", map_location="cpu", weights_only=False)
    classes = list(ck["classes"])
    m = models.efficientnet_b0(weights=None)
    m.classifier = nn.Sequential(nn.Dropout(0.3), nn.Linear(m.classifier[1].in_features, len(classes)))
    m.load_state_dict(ck["model"])
    m.eval()
    tf = transforms.Compose([transforms.Lambda(lambda im: im.resize((224, 224))), transforms.ToTensor(),
                             transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
    out = []
    with torch.no_grad():
        for i in range(0, len(rows), 64):
            x = torch.stack([tf(Image.open(work / r["file"]).convert("RGB")) for r in rows[i:i + 64]])
            out.append(m(x).numpy())
    return (np.concatenate(out) if out else np.zeros((0, len(classes)))), classes


def stats(probs: np.ndarray, classes: list[str], truth: list[str]) -> dict:
    pred = [classes[i] for i in probs.argmax(1)]
    conf = probs.max(1)
    n = len(truth)
    right = np.array([p == t for p, t in zip(pred, truth)])
    sure = conf >= SURE
    wrong_link = sum(1 for p, t, s in zip(pred, truth, sure) if s and book(p) is not None and book(p) != book(t))
    return {"n": n, "right": right.mean(), "likely": sure.mean(),
            "right_when_likely": right[sure].mean() if sure.any() else float("nan"),
            "wrong_link": wrong_link / n, "said_leaf_miner": np.mean([p == LM for p in pred]),
            "leaf_miner_found": (np.mean([p == LM for p, t in zip(pred, truth) if t == LM])
                                 if LM in truth else float("nan"))}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--with", dest="with_lm", required=True)
    ap.add_argument("--without", required=True)
    args = ap.parse_args()
    work, a, b = Path(args.work), Path(args.with_lm), Path(args.without)
    index = list(csv.DictReader((work / "index.csv").open(encoding="utf-8")))
    temps = {name: {s: v["temperature_used"] for s, v in json.loads((d / "summary.json").read_text())["runs"].items()}
             for name, d in (("with", a), ("without", b))}
    sets = [s for s in temps["with"] if s in temps["without"]]

    lines = ["# Leaf miner in or out? Both models tested on every photo of each left-out set", "",
             "| Left-out set | photos | model | right | \"likely\" | right when \"likely\" | wrong book link when \"likely\" | answer was \"leaf miner\" | leaf-miner photos found |",
             "|---|---|---|---|---|---|---|---|---|"]
    totals = {"with": [], "without": []}
    pct = lambda v: "–" if v != v else f"{100 * v:.0f} %"  # noqa: E731
    for s in sets:
        # with leaf miner: its own test already holds every photo of the set
        z = np.load(a / s / "test_scores.npz", allow_pickle=False)
        m = z["source"] == s
        res = {"with": stats(softmax(z["logits"][m] / temps["with"][s]), [str(c) for c in z["classes"]],
                             [str(t) for t in z["label"][m]])}
        # without: its test lacks the leaf-miner photos; score them with the saved weights and add them
        z2 = np.load(b / s / "test_scores.npz", allow_pickle=False)
        m2 = z2["source"] == s
        cls2 = [str(c) for c in z2["classes"]]
        lm_rows = [r for r in index if r["source"] == s and r["label"] == LM]
        extra, cls_pt = score_photos(b / s, work, lm_rows)
        assert cls_pt == cls2, (cls_pt, cls2)
        logits = np.concatenate([z2["logits"][m2], extra])
        truth = [str(t) for t in z2["label"][m2]] + [LM] * len(lm_rows)
        res["without"] = stats(softmax(logits / temps["without"][s]), cls2, truth)
        for name in ("with", "without"):
            r = res[name]
            totals[name].append((s, r))
            lines.append(f"| {s} | {r['n']} | {name} leaf miner | {pct(r['right'])} | {pct(r['likely'])} | "
                         f"{pct(r['right_when_likely'])} | {pct(r['wrong_link'])} | {pct(r['said_leaf_miner'])} | {pct(r['leaf_miner_found'])} |")
    original = ("netrokona_field", "pakistan_field", "plantdoc_web")
    lines.append("")
    for name in ("with", "without"):
        all5 = np.mean([r["right"] for _, r in totals[name]])
        orig3 = np.mean([r["right"] for s, r in totals[name] if s in original])
        link = np.mean([r["wrong_link"] for _, r in totals[name]])
        lines.append(f"- **{name} leaf miner**: new-place accuracy over all {len(totals[name])} left-out sets "
                     f"**{100 * all5:.0f} %**; over the first three sets (Netrokona, Pakistan, PlantDoc) {100 * orig3:.0f} %; "
                     f"wrong book link when \"likely\", average {100 * link:.1f} %.")
    text = "\n".join(lines) + "\n"
    (a / "compare_leaf_miner.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
