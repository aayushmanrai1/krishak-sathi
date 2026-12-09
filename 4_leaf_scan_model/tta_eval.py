"""Does "looking several ways" help on NEW places? (8 Dec 2026; leaf scan is a PROPOSED feature)

Takes the model saved by a leave-one-set-out run (loso_*/<place>/tomato_scan_best.pt; that place was never trained
on) and scores every photo of that place twice:
  - once, the way the server does today (photo squeezed to the model's size), and
  - several ways (as is, mirrored left-right, upside down, both), averaging the answers ("test-time augmentation").
Runs on the CPU so it does not disturb a training run on the GPU.

    cd 4_leaf_scan_model
    .venv-train/bin/python -I tta_eval.py tomato_work_v5 loso_v5 pakistan_field plantdoc_web --size 320
"""
import argparse
import csv
import functools
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torchvision import transforms

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder out
from train_tomato_scan import MEAN, STD, build_model, server_like  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("loso")
    ap.add_argument("places", nargs="+")
    ap.add_argument("--size", type=int, default=320)
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    rows = list(csv.DictReader(open(Path(args.work) / "index.csv", encoding="utf-8")))
    for place in args.places:
        ck = torch.load(Path(args.loso) / place / "tomato_scan_best.pt", map_location="cpu", weights_only=False)
        classes = list(ck["classes"])
        size = ck.get("size", args.size)
        model, _, _, _ = build_model(ck.get("arch", "efficientnet_b0"), len(classes), pretrained=False, size=size)
        model.load_state_dict(ck["model"])
        tf = transforms.Compose([transforms.Lambda(functools.partial(server_like, size=size)), transforms.ToTensor(),
                                 transforms.Normalize(ck.get("mean", MEAN), ck.get("std", STD))])
        model.eval()
        mine = [r for r in rows if r["source"] == place and r["label"] in classes]
        y = np.array([classes.index(r["label"]) for r in mine])
        one, four = [], []
        with torch.no_grad():
            for i in range(0, len(mine), 32):
                x = torch.stack([tf(Image.open(Path(args.work) / r["file"]).convert("RGB")) for r in mine[i:i + 32]])
                views = [x, x.flip(3), x.flip(2), x.flip(2).flip(3)]
                probs = [torch.softmax(model(v), 1) for v in views]
                one.append(probs[0].numpy())
                four.append(torch.stack(probs).mean(0).numpy())
        one, four = np.concatenate(one), np.concatenate(four)
        sep = classes.index("tomato__septoria_leaf_spot")
        for name, p in (("one look ", one), ("four looks", four)):
            yh = p.argmax(1)
            named = int((yh == sep).sum())
            right = int(((yh == sep) & (y == sep)).sum())
            print(f"{place:26s} {name}  n {len(y):5d}  right {100 * (yh == y).mean():5.1f}%  | Septoria named {named:4d}"
                  f"  right when named {100 * right / max(named, 1):3.0f}%", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
