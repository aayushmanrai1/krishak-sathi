"""Step 2 of training: teach a small image model (MobileNetV3-small, pretrained) the classes in the folder made by
collect_dataset.py, then export crop_scan.onnx + crop_scan_labels.json for the backend. Run on Google Colab (free GPU).
UNTESTED here (no GPU / no data in the build environment). Read the printed accuracy per class before trusting it.

  python train_crop_scan.py --data data --out export --epochs 8
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms

SIZE = 224
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]   # must match 1_backend_server/models/crop_scan_labels.json (written below)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="export")
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--ckpt", default="", help="file on Google Drive where progress is saved after every round, so a disconnect can resume")
    args = ap.parse_args()
    torch.manual_seed(1)
    np.random.seed(1)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    train_tf = transforms.Compose([transforms.RandomResizedCrop(SIZE, scale=(0.6, 1.0)), transforms.RandomHorizontalFlip(),
                                   transforms.RandomVerticalFlip(), transforms.ColorJitter(0.3, 0.3, 0.3, 0.05),
                                   transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
    eval_tf = transforms.Compose([transforms.Resize((SIZE, SIZE)), transforms.ToTensor(), transforms.Normalize(MEAN, STD)])  # same as the backend
    base = datasets.ImageFolder(args.data)
    classes = base.classes
    assert all("__" in c for c in classes), "every class folder must be named crop__condition"

    # 80 / 10 / 10 split, kept apart per class so every class appears in each part
    rng = np.random.default_rng(1)
    train_i, val_i, test_i = [], [], []
    for c in range(len(classes)):
        idx = np.where(np.array(base.targets) == c)[0]
        rng.shuffle(idx)
        a, b = int(len(idx) * 0.8), int(len(idx) * 0.9)
        train_i += idx[:a].tolist(); val_i += idx[a:b].tolist(); test_i += idx[b:].tolist()

    def loader(indices, tf, shuffle):
        ds = datasets.ImageFolder(args.data, transform=tf)
        return DataLoader(Subset(ds, indices), batch_size=args.batch, shuffle=shuffle, num_workers=2)

    train_dl, val_dl, test_dl = loader(train_i, train_tf, True), loader(val_i, eval_tf, False), loader(test_i, eval_tf, False)

    model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, len(classes))
    model.to(device)
    counts = np.bincount(np.array(base.targets)[train_i], minlength=len(classes))
    weights = torch.tensor(counts.sum() / (len(classes) * np.maximum(counts, 1)), dtype=torch.float32, device=device)
    loss_fn = nn.CrossEntropyLoss(weight=weights, label_smoothing=0.05)

    def run_eval(dl):
        model.eval()
        preds, labels = [], []
        with torch.no_grad():
            for x, y in dl:
                preds += model(x.to(device)).argmax(1).cpu().tolist(); labels += y.tolist()
        return np.array(preds), np.array(labels)

    best, best_state, start = 0.0, None, 0
    import os
    if args.ckpt and os.path.exists(args.ckpt):
        ck = torch.load(args.ckpt, map_location="cpu")
        if ck.get("classes") == classes:
            model.load_state_dict(ck["model"]); best, best_state, start = ck["best"], ck["best_state"], ck["epoch"] + 1
            print(f"Resuming from saved progress: rounds done = {start}, best accuracy so far {best:.3f}")
    for epoch in range(start, args.epochs):
        for p in model.features.parameters():          # first 2 epochs: only the new top layer learns
            p.requires_grad = epoch >= 2
        opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-3 if epoch < 2 else 3e-4)
        model.train()
        for x, y in train_dl:
            opt.zero_grad()
            loss_fn(model(x.to(device)), y.to(device)).backward()
            opt.step()
        p, l = run_eval(val_dl)
        acc = float((p == l).mean())
        print(f"epoch {epoch + 1}/{args.epochs}  validation accuracy {acc:.3f}")
        if acc >= best:
            best, best_state = acc, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        if args.ckpt:
            torch.save({"classes": classes, "model": {k: v.detach().cpu() for k, v in model.state_dict().items()}, "best": best, "best_state": best_state, "epoch": epoch}, args.ckpt + ".tmp")
            os.replace(args.ckpt + ".tmp", args.ckpt)
            print("   progress saved to Drive")
    model.load_state_dict(best_state)

    p, l = run_eval(test_dl)
    test_acc = float((p == l).mean())
    per_class = {classes[c]: round(float((p[l == c] == c).mean()), 3) for c in range(len(classes)) if (l == c).any()}
    print(f"\nTEST accuracy (photos the model never saw): {test_acc:.3f}")
    for name, acc in sorted(per_class.items(), key=lambda kv: kv[1]):
        print(f"  {name:34} {acc:.2f}")
    print("Note: these photos come from the same datasets as the training photos. Real phone photos in Ilam will score lower.")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    model.eval().cpu()
    onnx_path = out / "crop_scan.onnx"
    args_export = dict(input_names=["input"], output_names=["scores"], dynamic_axes={"input": {0: "batch"}, "scores": {0: "batch"}}, opset_version=17)
    try:
        torch.onnx.export(model, torch.zeros(1, 3, SIZE, SIZE), str(onnx_path), dynamo=False, **args_export)   # classic exporter
    except TypeError:                                                                                         # older torch has no 'dynamo' option
        torch.onnx.export(model, torch.zeros(1, 3, SIZE, SIZE), str(onnx_path), **args_export)
    meta = {"version": 1, "input_size": SIZE, "mean": MEAN, "std": STD, "classes": classes,
            "model_sha256": hashlib.sha256(onnx_path.read_bytes()).hexdigest(), "test_accuracy": round(test_acc, 3),
            "per_class_accuracy": per_class, "trained_on": "open datasets listed in 4_leaf_scan_model/README.md"}
    (out / "crop_scan_labels.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    import onnxruntime as ort   # check that the exported file gives the same answer as the trained model
    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    x = torch.randn(1, 3, SIZE, SIZE)
    a = sess.run(None, {"input": x.numpy()})[0]
    b = model(x).detach().numpy()
    assert np.allclose(a, b, atol=1e-3), "ONNX export does not match the trained model"
    print(f"\nDone. Copy BOTH files from '{out}' into 1_backend_server/models/ on your computer.")


if __name__ == "__main__":
    main()
