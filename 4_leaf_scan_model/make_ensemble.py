"""Put two trained tomato models into ONE ONNX file that averages their answers (9 Dec 2026; leaf scan: PROPOSED).

Each model's scores are divided by its own temperature and turned into percentages; the two sets of percentages are
averaged. The file outputs the logarithm of that average, so the server's own softmax (app/scan_engine.py) gives back
exactly the averaged percentages: the server needs no change. Both models must have the same labels, input size and
mean/std (true for the DINOv2 small and base models trained with train_tomato_scan.py).

    cd 4_leaf_scan_model
    .venv-train/bin/python -I make_ensemble.py export_tomato_v7_dino2 export_tomato_v7_vitb export_tomato_v7_ensemble

Writes <out>/tomato_scan.onnx and <out>/tomato_scan_labels.json (copied from the first model's labels file, with the new
SHA-256, "temperature": 1.0 because the temperatures are inside, and a note saying which models are inside).
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_tomato_scan import build_model  # noqa: E402


class Average(nn.Module):
    def __init__(self, models, temps):
        super().__init__()
        self.models = nn.ModuleList(models)
        self.temps = temps

    def forward(self, x):
        p = sum(torch.softmax(m(x) / t, dim=1) for m, t in zip(self.models, self.temps)) / len(self.models)
        return torch.log(p.clamp_min(1e-9))


def main() -> None:
    a, b, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    models, temps, metas = [], [], []
    for folder in (a, b):
        ck = torch.load(folder / "tomato_scan_best.pt", map_location="cpu", weights_only=False)
        meta = json.loads((folder / "tomato_scan_labels.json").read_text(encoding="utf-8"))
        m, _, _, _ = build_model(ck["arch"], len(ck["classes"]), pretrained=False, size=ck["size"])
        m.load_state_dict(ck["model"])
        models.append(m.eval()); temps.append(float(meta["temperature"])); metas.append(meta)
    for k in ("classes", "input_size", "mean", "std"):
        assert metas[0][k] == metas[1][k], f"the two models differ in {k}"
    size = metas[0]["input_size"]
    ens = Average(models, temps).eval()
    onnx_file = out / "tomato_scan.onnx"
    torch.onnx.export(ens, torch.zeros(1, 3, size, size), str(onnx_file), input_names=["input"], output_names=["scores"],
                      dynamic_axes={"input": {0: "batch"}, "scores": {0: "batch"}}, opset_version=17, dynamo=False)
    import onnxruntime as ort
    sess = ort.InferenceSession(str(onnx_file), providers=["CPUExecutionProvider"])
    x = torch.randn(2, 3, size, size)
    diff = float(np.abs(sess.run(None, {"input": x.numpy()})[0] - ens(x).detach().numpy()).max())
    print("ONNX matches PyTorch, largest difference:", diff)
    assert diff < 1e-3
    meta = dict(metas[0])
    meta["model_sha256"] = hashlib.sha256(onnx_file.read_bytes()).hexdigest()
    meta["temperature"] = 1.0
    meta["network"] = f"average of {metas[0].get('network')} and {metas[1].get('network')}"
    meta["ensemble_note"] = (f"Averages the percentages of {a.name} (temperature {temps[0]}) and {b.name} (temperature "
                             f"{temps[1]}); the file outputs log(average), so the server's softmax gives the average.")
    for k in ("test_by_source", "per_class_accuracy", "test_accuracy_lab"):
        meta.pop(k, None)   # these were measured on the first model alone
    (out / "tomato_scan_labels.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print("written", onnx_file, round(onnx_file.stat().st_size / 1e6), "MB, sha256", meta["model_sha256"][:12])


if __name__ == "__main__":
    main()
