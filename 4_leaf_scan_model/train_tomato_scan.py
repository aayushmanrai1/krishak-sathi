"""Train the tomato-only leaf-scan model on lab AND field photos, test it on field photos it has never seen, export ONNX.

Run from 4_leaf_scan_model/ after prepare_tomato_data.py (training environment, see README.md "Tomato-only model"):

    .venv-train/bin/python -I train_tomato_scan.py --work tomato_work --out export_tomato --compare ../1_backend_server/models

Leave-one-set-out (how well does it do on a place it has never seen?), one run per set, no export:

    .venv-train/bin/python -I train_tomato_scan.py --work tomato_work_v2 --out loso/netrokona_field \
        --holdout netrokona_field --drop leaf_miner --no-export

Writes export_tomato/tomato_scan.onnx, tomato_scan_labels.json and test_report.json. Copy the first two into
1_backend_server/models/ only if the report shows the new model is better on field photos.
Status: Implemented (2 Dec 2026). Leaf scan is a PROPOSED feature; results are hints, never a diagnosis.

Choices, in plain words:
- Model: EfficientNet-B0 (ImageNet start), 224 x 224 input, the photo squashed to a square exactly like the server does.
- Each training round draws 8,000 photos: every disease equally often, and within a disease 60 % field photos and
  40 % lab photos when both exist (field photos are fewer but matter more).
- The round with the best accuracy on FIELD validation photos is kept.
- "Temperature": the scores are softened or sharpened once after training so that "70 % sure" is right about 70 % of the
  time on field validation photos; this is built into the exported file, so the server needs no change for it.
"""
import argparse
import csv
import functools
import hashlib
import json
import math
import random
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
from torchvision import models, transforms

ALL_CLASSES = [
    "tomato__bacterial_spot", "tomato__early_blight", "tomato__healthy", "tomato__late_blight", "tomato__leaf_miner",
    "tomato__leaf_mold", "tomato__septoria_leaf_spot", "tomato__spider_mites_two_spotted_spider_mite",
    "tomato__target_spot", "tomato__tomato_mosaic_virus", "tomato__tomato_yellow_leaf_curl_virus",
]
SIZE = 224
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]
LAB = "plantvillage_lab"
HEALTHY_OR_NOT = "bangladesh_field_heldout"  # Oni & Prama: only healthy / diseased is known
SURE = 0.60  # the app says "likely" from here (app/scan_engine.py)


class Photos(Dataset):
    def __init__(self, root: Path, rows: list[dict], tf, classes: list[str]):
        self.root, self.rows, self.tf, self.classes = root, rows, tf, classes

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        r = self.rows[i]
        im = Image.open(self.root / r["file"]).convert("RGB")
        y = self.classes.index(r["label"]) if r["label"] in self.classes else -1
        return self.tf(im), y


def server_like(im: Image.Image, size: int = SIZE) -> Image.Image:
    return im.resize((size, size))  # same call as app/scan_engine.py preprocess()


MIN_SOURCE_PHOTOS = 30  # with --balance-sources, smaller sets of one disease are pooled into one share


def sample_weights(rows: list[dict], lab_share: float = 0.4, balance_sources: bool = False) -> list[float]:
    """Every class equally often; inside a class (1 - lab_share) field, lab_share lab (or 100 % of whichever exists).

    balance_sources (8 Dec 2026): inside a class, every field photo set gets the same share, so a disease is not
    learned mostly from one set's look (Septoria was learned mostly from web-style PlantDoc photos). Sets with fewer
    than MIN_SOURCE_PHOTOS photos of that disease share one portion between them."""
    count = Counter((r["label"], r["source"] == LAB) for r in rows)
    field_n = Counter(r["label"] for r in rows if r["source"] != LAB)
    src_n = Counter((r["label"], r["source"]) for r in rows if r["source"] != LAB)

    def bucket(r):
        return r["source"] if src_n[(r["label"], r["source"])] >= MIN_SOURCE_PHOTOS else "_small_sets"

    bucket_n = Counter((r["label"], bucket(r)) for r in rows if r["source"] != LAB)
    buckets_per_class = Counter(label for label, _ in bucket_n)
    weights = []
    for r in rows:
        lab = r["source"] == LAB
        has_field, has_lab = field_n[r["label"]] > 0, count[(r["label"], True)] > 0
        share = (lab_share if lab else 1 - lab_share) if (has_field and has_lab) else 1.0
        if balance_sources and not lab:
            weights.append(share / buckets_per_class[r["label"]] / bucket_n[(r["label"], bucket(r))])
        else:
            weights.append(share / count[(r["label"], lab)])
    return weights


@torch.no_grad()
def predict(model, dl, device) -> tuple[np.ndarray, np.ndarray]:
    model.eval()
    logits, ys = [], []
    for x, y in dl:
        logits.append(model(x.to(device)).float().cpu())
        ys.append(y)
    return torch.cat(logits).numpy(), torch.cat(ys).numpy()


def softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> float:
    best_t, best_nll = 1.0, math.inf
    for t in np.arange(0.3, 4.01, 0.05):
        p = softmax(logits / t)
        nll = -np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1)).mean()
        if nll < best_nll:
            best_t, best_nll = float(t), nll
    return round(best_t, 2)


def summary(probs: np.ndarray, y: np.ndarray, classes: list[str]) -> dict:
    """Top-1 accuracy, and what the app would say: how often 'likely' (>= 60 %) and how often 'likely' is right."""
    pred = probs.argmax(1)
    conf = probs.max(1)
    sure = conf >= SURE
    out = {"n": int(len(y)), "accuracy": round(float((pred == y).mean()), 3) if len(y) else None,
           "likely_share": round(float(sure.mean()), 3) if len(y) else None,
           "accuracy_when_likely": round(float((pred[sure] == y[sure]).mean()), 3) if sure.any() else None}
    per = {}
    for c in sorted(set(y.tolist())):
        m = y == c
        per[classes[c]] = round(float((pred[m] == c).mean()), 3)
    out["per_class"] = per
    return out


def old_model_probs(models_dir: Path, rows: list[dict], root: Path) -> tuple[np.ndarray, list[str]] | None:
    """Today's installed model (crop_scan.onnx), limited to its tomato classes like the server does with crop=tomato."""
    import onnxruntime as ort
    meta_file, model_file = models_dir / "crop_scan_labels.json", models_dir / "crop_scan.onnx"
    if not meta_file.is_file():
        return None
    meta = json.loads(meta_file.read_text())
    sess = ort.InferenceSession(str(model_file), providers=["CPUExecutionProvider"])
    idx = [i for i, c in enumerate(meta["classes"]) if c.startswith("tomato__")]
    names = [meta["classes"][i] for i in idx]
    out = []
    for r in rows:
        im = Image.open(root / r["file"]).convert("RGB").resize((meta["input_size"],) * 2)
        a = (np.asarray(im, dtype="float32") / 255 - np.array(meta["mean"], "float32")) / np.array(meta["std"], "float32")
        s = sess.run(None, {sess.get_inputs()[0].name: a.transpose(2, 0, 1)[None].astype("float32")})[0][0]
        p = softmax(s[None])[0][idx]
        out.append(p / p.sum())
    return np.array(out), names


def build_model(arch: str, n_classes: int, pretrained: bool = True, size: int = SIZE):
    """(model, its new last layer, mean, std). efficientnet_b0 is the network used until 8 Dec 2026."""
    if arch == "efficientnet_b0":
        model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None)
        model.classifier = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.classifier[1].in_features, n_classes))
        return model, model.classifier, list(MEAN), list(STD)
    if arch.startswith("timm:"):
        import timm
        extra = {"img_size": size} if "vit" in arch or "eva" in arch else {}  # vision transformers need the size
        model = timm.create_model(arch[5:], pretrained=pretrained, num_classes=n_classes, drop_rate=0.3, **extra)
        cfg = model.pretrained_cfg
        return model, model.get_classifier(), [float(v) for v in cfg["mean"]], [float(v) for v in cfg["std"]]
    raise SystemExit(f"unknown network: {arch}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=int, default=14)
    ap.add_argument("--per-epoch", type=int, default=8000)
    ap.add_argument("--batch", type=int, default=48)
    ap.add_argument("--compare", default=None, help="folder with today's crop_scan.onnx, to compare on the same test photos")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--holdout", default=None, help="one source used ONLY for testing (leave-one-set-out)")
    ap.add_argument("--drop", default="", help="labels to leave out, comma separated, e.g. leaf_miner")
    ap.add_argument("--temperature", type=float, default=None, help="use this instead of fitting it on validation photos")
    ap.add_argument("--new-place-accuracy", type=float, default=None, help="leave-one-set-out accuracy, shown in the app")
    ap.add_argument("--no-export", action="store_true")
    # 8 Dec 2026 (see IMPROVEMENT_PLAN_2026-12-08.md); the defaults keep the 3 Dec 2026 recipe
    ap.add_argument("--size", type=int, default=SIZE, help="input size in pixels (stored photos are at most 384)")
    ap.add_argument("--lab-share", type=float, default=0.4, help="share of lab photos in a disease that has both")
    ap.add_argument("--balance-sources", action="store_true", help="every field photo set of a disease counts equally")
    # memory on a 16 GB Mac (8 Dec 2026): fewer helper processes and smaller test batches; speed only, same results
    ap.add_argument("--workers", type=int, default=8, help="helper processes that load training photos")
    ap.add_argument("--eval-workers", type=int, default=4, help="helper processes per validation/test loader")
    ap.add_argument("--eval-batch", type=int, default=64)
    # 8 Dec 2026 (night): other picture networks, to see which copes best with new places
    ap.add_argument("--arch", default="efficientnet_b0",
                    help="efficientnet_b0 (torchvision, as before) or timm:<name>, e.g. timm:convnext_nano.in12k_ft_in1k")
    ap.add_argument("--checkpointing", action="store_true", help="timm only: less memory, about 30 %% slower")
    ap.add_argument("--leave-out", action="append", default=[], metavar="SOURCE:LABEL",
                    help="photos of one set and disease not used at all (doubtful labels), e.g. "
                         "ghana_ccmt_field:septoria_leaf_spot; may be given more than once (9 Dec 2026)")
    ap.add_argument("--freeze-blocks", type=int, default=0,
                    help="timm ViT only: keep the picture input layers and the first N blocks as pretrained "
                         "(not trained), so more of what the network already knows survives (9 Dec 2026)")
    ap.add_argument("--warmup-rounds", type=float, default=0.0,
                    help="after the first round, raise the learning rate slowly over this many rounds (ViT networks "
                         "lose what they learned before without it; 9 Dec 2026)")
    ap.add_argument("--lr", type=float, default=4e-4,
                    help="learning rate after the first round (4e-4 for efficientnet_b0; bigger networks need less)")
    args = ap.parse_args()
    size = args.size
    print(f"input {size} px, lab share {args.lab_share}, balance sources: {args.balance_sources}, network {args.arch}, "
          f"learning rate {args.lr}, warm-up rounds {args.warmup_rounds}")
    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
    work, out = Path(args.work), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader((work / "index.csv").open(encoding="utf-8")))
    drop = {d if d.startswith("tomato__") else f"tomato__{d}" for d in args.drop.split(",") if d}
    CLASSES = [c for c in ALL_CLASSES if c not in drop]
    rows = [r for r in rows if r["label"] not in drop]
    for lo in args.leave_out:
        src, lab = lo.split(":")
        lab = lab if lab.startswith("tomato__") else f"tomato__{lab}"
        before = len(rows)
        rows = [r for r in rows if not (r["source"] == src and r["label"] == lab)]
        if before == len(rows):
            raise SystemExit(f"--leave-out {lo}: no such photos")
        print(f"left out (doubtful labels): {src} {lab}: {before - len(rows)} photos")
    if args.holdout:
        held = [r for r in rows if r["source"] == args.holdout]
        if not held:
            raise SystemExit(f"no photos from {args.holdout}")
        for r in held:
            r["split"] = "test"
        # a photo from another set that looks almost the same as a held-out photo is not trained on either
        hh = np.array([int(r["dhash"]) for r in held], dtype=np.uint64)
        def near(r):
            x = np.bitwise_xor(hh, np.uint64(int(r["dhash"])))
            return np.unpackbits(x.view(np.uint8).reshape(-1, 8), axis=1).sum(axis=1).min() <= 4
        before = len(rows)
        rows = [r for r in rows if r["split"] == "test" or not near(r)]
        print(f"held out: {args.holdout} ({len(held)} photos); near copies dropped from training: {before - len(rows)}")
    print("classes:", len(CLASSES), "dropped:", sorted(drop) or "none")
    train = [r for r in rows if r["split"] == "train"]
    val = [r for r in rows if r["split"] == "val"]
    test = [r for r in rows if r["split"] == "test"]
    print(f"train {len(train)}  val {len(val)}  test {len(test)}")
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    print("device:", device)

    model, head, mean, std = build_model(args.arch, len(CLASSES), size=size)
    if args.checkpointing:
        model.set_grad_checkpointing(True)
    norm = [transforms.ToTensor(), transforms.Normalize(mean, std)]
    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(size, scale=(0.25, 1.0), ratio=(0.6, 1.67)),
        transforms.RandomHorizontalFlip(), transforms.RandomVerticalFlip(),
        transforms.RandomApply([transforms.RandomRotation(25)], p=0.4),
        transforms.ColorJitter(0.35, 0.35, 0.3, 0.04),
        transforms.RandomApply([transforms.GaussianBlur(5, sigma=(0.1, 1.8))], p=0.2),
        transforms.RandomGrayscale(p=0.03),
        *norm,
        transforms.RandomErasing(p=0.2, scale=(0.02, 0.12)),
    ])
    eval_tf = transforms.Compose([transforms.Lambda(functools.partial(server_like, size=size)), *norm])

    sampler = WeightedRandomSampler(sample_weights(train, args.lab_share, args.balance_sources),
                                    num_samples=args.per_epoch, replacement=True)
    dl_train = DataLoader(Photos(work, train, train_tf, CLASSES), batch_size=args.batch, sampler=sampler,
                          num_workers=args.workers, persistent_workers=True, drop_last=True)

    def loader(rs, keep=False):
        return DataLoader(Photos(work, rs, eval_tf, CLASSES), batch_size=args.eval_batch, shuffle=False,
                          num_workers=args.eval_workers, persistent_workers=keep)

    def free_gpu_memory():
        if device.type == "mps":
            torch.mps.empty_cache()

    field_val = [r for r in val if r["source"] != LAB]
    dl_val_field, dl_val_lab = loader(field_val, True), loader([r for r in val if r["source"] == LAB], True)

    model.to(device)
    head_ids = {id(p) for p in head.parameters()}
    frozen_ids = set()
    if args.freeze_blocks:
        parts = [model.patch_embed, *model.blocks[:args.freeze_blocks]]
        frozen_ids = {id(p) for part in parts for p in part.parameters()}
        frozen_ids |= {id(getattr(model, n)) for n in ("cls_token", "pos_embed", "reg_token")
                       if isinstance(getattr(model, n, None), torch.nn.Parameter)}
        print(f"frozen: input layers and the first {args.freeze_blocks} of {len(model.blocks)} blocks")
    loss_fn = nn.CrossEntropyLoss(label_smoothing=0.1)
    best, best_state = -1.0, None
    steps_per_epoch = args.per_epoch // args.batch
    opt = None
    for epoch in range(args.epochs):
        t0 = time.time()
        head_only = epoch == 0  # first round: only the new last layer learns
        for p in model.parameters():
            p.requires_grad = ((not head_only) or id(p) in head_ids) and id(p) not in frozen_ids
        if epoch <= 1:
            opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-3 if head_only else args.lr,
                                    weight_decay=0.05)
            total = (args.epochs - 1) * steps_per_epoch
            warm = max(1, int(args.warmup_rounds * steps_per_epoch))
            sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (min(1.0, (s + 1) / warm) if args.warmup_rounds else 1.0) * (0.5 * (1 + math.cos(math.pi * min(s / max(total, 1), 1))) * 0.97 + 0.03)) if not head_only else None
        model.train()
        seen, correct, loss_sum = 0, 0, 0.0
        for x, y in dl_train:
            x, y = x.to(device), y.to(device)
            logits = model(x)
            loss = loss_fn(logits, y)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            if sched is not None:
                sched.step()
            seen += len(y); correct += (logits.argmax(1) == y).sum().item(); loss_sum += loss.item() * len(y)
        free_gpu_memory()
        lf, yf = predict(model, dl_val_field, device)
        ll, yl = predict(model, dl_val_lab, device)
        acc_f = float((lf.argmax(1) == yf).mean())
        acc_l = float((ll.argmax(1) == yl).mean())
        print(f"round {epoch + 1}/{args.epochs}  train acc {correct / seen:.3f}  loss {loss_sum / seen:.3f}  "
              f"val field {acc_f:.3f}  val lab {acc_l:.3f}  ({time.time() - t0:.0f} s)", flush=True)
        if acc_f > best:
            best, best_state = acc_f, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_state)
    torch.save({"classes": CLASSES, "model": best_state, "arch": args.arch, "size": size, "mean": mean, "std": std},
               out / "tomato_scan_best.pt")
    del dl_train, opt
    free_gpu_memory()

    lf, yf = predict(model, dl_val_field, device)
    temperature = args.temperature if args.temperature else fit_temperature(lf, yf)
    print("temperature:", temperature, "(given)" if args.temperature else "(fitted on field validation photos)")

    # test, per source
    report = {}
    lt, yt = predict(model, loader(test), device)
    np.savez(out / "test_scores.npz", logits=lt, y=yt, classes=np.array(CLASSES),
             source=np.array([r["source"] for r in test]), label=np.array([r["label"] for r in test]))
    pt = softmax(lt / temperature)
    by_source = defaultdict(list)
    for i, r in enumerate(test):
        by_source[r["source"]].append(i)
    old = old_model_probs(Path(args.compare), test, work) if args.compare else None
    for source, idx in sorted(by_source.items()):
        idx = np.array(idx)
        y = yt[idx]
        if source == HEALTHY_OR_NOT:  # only healthy / diseased labels
            truth_healthy = np.array([test[i]["label"] == "tomato__healthy" for i in idx])
            said_healthy = pt[idx].argmax(1) == CLASSES.index("tomato__healthy")
            entry = {"n": int(len(idx)), "healthy_or_not_accuracy": round(float((truth_healthy == said_healthy).mean()), 3)}
            if old:
                op, names = old
                old_h = op[idx].argmax(1) == names.index("tomato__healthy")
                entry["old_model_healthy_or_not_accuracy"] = round(float((truth_healthy == old_h).mean()), 3)
            report[source] = entry
            continue
        entry = summary(pt[idx], y, CLASSES)
        if old:
            op, names = old
            known = np.array([CLASSES[c] in names for c in y])  # the old model has no leaf_miner class
            if known.any():
                old_y = np.array([names.index(CLASSES[c]) for c in y[known]])
                entry["old_model"] = summary(op[idx][known], old_y, names)
                entry["new_model_same_photos"] = summary(pt[idx][known], y[known], CLASSES)
        report[source] = entry
    field_idx = np.array([i for i, r in enumerate(test) if r["source"] not in (LAB, HEALTHY_OR_NOT)])
    report["ALL_FIELD_PHOTOS"] = summary(pt[field_idx], yt[field_idx], CLASSES)
    for i in np.where(np.array([r["source"] == "wikimedia_web" for r in test]))[0]:
        top = np.argsort(-pt[i])[:3]
        report.setdefault("wikimedia_detail", []).append(
            {"label": test[i]["label"], "top3": [(CLASSES[j], round(float(pt[i][j]), 3)) for j in top]})

    (out / "test_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    if args.no_export:
        print(json.dumps({k: {kk: v.get(kk) for kk in ("n", "accuracy", "likely_share", "accuracy_when_likely", "healthy_or_not_accuracy")} for k, v in report.items() if isinstance(v, dict)}, indent=1))
        return

    # export: scores already divided by the temperature
    class Export(nn.Module):
        def __init__(self, m, t):
            super().__init__()
            self.m, self.t = m, t

        def forward(self, x):
            return self.m(x) / self.t

    cpu_model = Export(model.to("cpu").eval(), temperature).eval()  # export restores the mode it found
    onnx_file = out / "tomato_scan.onnx"
    torch.onnx.export(cpu_model, torch.zeros(1, 3, size, size), str(onnx_file), input_names=["input"],
                      output_names=["scores"], dynamic_axes={"input": {0: "batch"}, "scores": {0: "batch"}},
                      opset_version=17, dynamo=False)
    import onnxruntime as ort
    sess = ort.InferenceSession(str(onnx_file), providers=["CPUExecutionProvider"])
    x, _ = next(iter(loader(test[:8])))
    diff = np.abs(sess.run(None, {"input": x.numpy()})[0] - cpu_model(x).detach().numpy()).max()
    print("ONNX matches PyTorch, largest difference:", float(diff))
    assert diff < 1e-3

    lab_idx = np.array([i for i, r in enumerate(test) if r["source"] == LAB])
    meta = {
        "version": 1, "input_size": size, "mean": mean, "std": std, "classes": CLASSES, "network": args.arch,
        "model_sha256": hashlib.sha256(onnx_file.read_bytes()).hexdigest(),
        "test_accuracy": args.new_place_accuracy if args.new_place_accuracy is not None else report["ALL_FIELD_PHOTOS"]["accuracy"],
        "test_accuracy_means": ("leave-one-set-out: average accuracy on a whole photo set from a place left out of training"
                                if args.new_place_accuracy is not None else "accuracy on field photos the model never saw"),
        "test_accuracy_lab": summary(pt[lab_idx], yt[lab_idx], CLASSES)["accuracy"] if len(lab_idx) else None,
        "per_class_accuracy": report["ALL_FIELD_PHOTOS"]["per_class"],
        "temperature": temperature,
        "test_by_source": {k: v for k, v in report.items() if k not in ("wikimedia_detail",)},
        "trained_on": "tomato sets listed in 5_data_and_sources/tomato/scan_datasets/README.md",
        "left_out_doubtful_labels": args.leave_out,
        "trained": time.strftime("%Y-%m-%d"),
    }
    (out / "tomato_scan_labels.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
