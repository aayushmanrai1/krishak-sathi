"""Export a trained tomato model again with another temperature, without retraining (9 Dec 2026; leaf scan: PROPOSED).

The temperature only divides the scores before the percentages are worked out (how sure the app sounds); the guesses
and their order do not change. train_tomato_scan.py bakes it into the ONNX file, so a better temperature found later
(from more leave-one-set-out runs) needs a new export. This reads <folder>/tomato_scan_best.pt, writes
<folder>/tomato_scan.onnx again, checks it against PyTorch, and updates "temperature" and "model_sha256" in
<folder>/tomato_scan_labels.json. Nothing else in the labels file changes.

    cd 4_leaf_scan_model
    .venv-train/bin/python -I reexport_with_temperature.py export_tomato_v7_dino2 1.2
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


class Export(nn.Module):
    def __init__(self, m, t):
        super().__init__()
        self.m, self.t = m, t

    def forward(self, x):
        return self.m(x) / self.t


def main() -> None:
    folder, temperature = Path(sys.argv[1]), float(sys.argv[2])
    ck = torch.load(folder / "tomato_scan_best.pt", map_location="cpu", weights_only=False)
    model, _, _, _ = build_model(ck["arch"], len(ck["classes"]), pretrained=False, size=ck["size"])
    model.load_state_dict(ck["model"])
    model.eval()
    wrapped = Export(model, temperature).eval()
    onnx_file = folder / "tomato_scan.onnx"
    size = ck["size"]
    torch.onnx.export(wrapped, torch.zeros(1, 3, size, size), str(onnx_file), input_names=["input"],
                      output_names=["scores"], dynamic_axes={"input": {0: "batch"}, "scores": {0: "batch"}},
                      opset_version=17, dynamo=False)
    import onnxruntime as ort
    sess = ort.InferenceSession(str(onnx_file), providers=["CPUExecutionProvider"])
    x = torch.randn(4, 3, size, size)
    diff = float(np.abs(sess.run(None, {"input": x.numpy()})[0] - wrapped(x).detach().numpy()).max())
    print("ONNX matches PyTorch, largest difference:", diff)
    assert diff < 1e-3
    meta_file = folder / "tomato_scan_labels.json"
    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    assert meta["classes"] == ck["classes"], "labels file does not belong to this checkpoint"
    meta["temperature"] = temperature
    meta["model_sha256"] = hashlib.sha256(onnx_file.read_bytes()).hexdigest()
    meta_file.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print("temperature", temperature, "sha256", meta["model_sha256"][:12])


if __name__ == "__main__":
    main()
