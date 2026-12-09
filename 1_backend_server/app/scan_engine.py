"""Crop-leaf scanning (PROPOSED). Runs a small image model on the server; nothing is stored.

Files expected in 1_backend_server/models/ (made by 4_leaf_scan_model/train_crop_scan.py, copied here by hand):
    crop_scan.onnx        the model (outputs one raw score per class)
    crop_scan_labels.json classes ("crop__condition"), image size, mean/std, sha256 of the model, test accuracy
Optional, one crop only (2 Dec 2026), made by 4_leaf_scan_model/train_tomato_scan.py on lab AND field photos:
    tomato_scan.onnx, tomato_scan_labels.json   used instead of the all-crops model when the farmer picks Tomato

Safety measures: the model path is fixed (never taken from a request), the file's SHA-256 must match the labels file,
image size is checked BEFORE the picture is decoded (a tiny file can hide a huge image), and the result is only ever a hint.
"""
import hashlib
import io
import json
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

# Tomato only (student's decision, 8 Dec 2026): the project's scan covers tomato only, because a scan model gives
# a tomato answer for any plant (a chilli photo came back as "Tomato early blight 67 %"). Until 8 Dec 2026 the list was:
# tomato, potato, cauliflower, cabbage, green_beans, brinjal, chilli, maize, broccoli, turnip, capsicum, tea, coffee.
SCAN_CROPS = ["tomato"]
MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
MAX_PIXELS = 4_000_000
SURE, UNSURE = 0.60, 0.40
# Crops that may have their own model. If its files are missing or invalid, the all-crops model answers as before.
CROP_MODELS = {"tomato": "tomato_scan"}


SCANS_PER_HOUR = 20
_RECENT: dict[str, deque] = defaultdict(deque)


def allow_scan(user_id: str, now: float | None = None) -> bool:
    """True if this farmer may scan now (max 20 per hour), and counts it."""
    now = time.time() if now is None else now
    q = _RECENT[user_id]
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= SCANS_PER_HOUR:
        return False
    q.append(now)
    return True


class ScanError(ValueError):
    pass


def scan_crop(requested: str | None) -> str:
    """The crop a scan is checked as. Tomato only (8 Dec 2026): no crop given means tomato; any other crop is refused."""
    crop = requested or "tomato"
    if crop not in SCAN_CROPS:
        raise ScanError("Only tomato can be scanned. This project covers tomato only.")
    return crop


def softmax(scores):
    import numpy as np
    x = np.asarray(scores, dtype="float64")
    x = x - x.max()
    e = np.exp(x)
    return e / e.sum()


def rank(probs, classes: list[str], crop: str | None, top_k: int = 3) -> list[dict]:
    """Best guesses. If the farmer said which crop it is, only that crop's classes are considered."""
    picked = [i for i, c in enumerate(classes) if crop is None or c.split("__", 1)[0] == crop]
    if not picked:
        raise ScanError("This crop is not supported by the installed model.")
    total = sum(float(probs[i]) for i in picked) or 1.0
    scored = sorted(((float(probs[i]) / total, classes[i]) for i in picked), reverse=True)[:top_k]
    out = []
    for conf, name in scored:
        crop_code, _, condition = name.partition("__")
        out.append({"crop": crop_code, "condition": condition, "confidence": round(conf, 3), "healthy": condition == "healthy"})
    return out


def verdict(predictions: list[dict], sure_labels: list[str] | None = None) -> str:
    """likely / unsure / not_sure. With sure_labels (8 Dec 2026), only those labels may be "likely": the others were
    right too rarely when the model was sure on photo sets it never trained on (early blight 31 %, Septoria 58 %), so
    the best they get is "unsure". Without the list (all-crops model) every label may be "likely", as before."""
    best = predictions[0]
    top = best["confidence"]
    if top >= SURE:
        if sure_labels is None or f'{best["crop"]}__{best["condition"]}' in sure_labels:
            return "likely"
        return "unsure"
    return "unsure" if top >= UNSURE else "not_sure"


def preprocess(jpeg: bytes, size: int, mean: list[float], std: list[float]):
    import numpy as np
    from PIL import Image
    try:
        image = Image.open(io.BytesIO(jpeg))
        if image.format != "JPEG":
            raise ScanError("Only JPEG photos are accepted.")
        if image.width * image.height > MAX_PIXELS:   # checked before the picture is decoded
            raise ScanError("The photo is too large. Please use a smaller photo.")
        image = image.convert("RGB").resize((size, size))
    except ScanError:
        raise
    except Exception:
        raise ScanError("The photo could not be read. Please choose another photo.")
    arr = np.asarray(image, dtype="float32") / 255.0
    arr = (arr - np.asarray(mean, dtype="float32")) / np.asarray(std, dtype="float32")
    return arr.transpose(2, 0, 1)[None, ...].astype("float32")   # 1 x 3 x H x W


class ScanEngine:
    def __init__(self, models_dir: Path = MODELS_DIR, session=None, name: str = "crop_scan", only_crop: str | None = None):
        self.dir = Path(models_dir)
        self.name, self.only_crop = name, only_crop   # fixed in code, never taken from a request
        self._lock = threading.Lock()
        self._session = session
        self.meta: dict | None = None
        self.reason: str | None = "model_missing"
        self._loaded = False
        if session is not None:   # tests
            self._loaded = True

    def _load(self) -> None:
        with self._lock:
            if self._loaded:
                return
            self._loaded = True
            labels_file, model_file = self.dir / f"{self.name}_labels.json", self.dir / f"{self.name}.onnx"
            if not labels_file.is_file() or not model_file.is_file():
                self.reason = "model_missing"
                return
            try:
                meta = json.loads(labels_file.read_text(encoding="utf-8"))
                classes = meta["classes"]
                if not classes or any("__" not in c for c in classes):
                    raise ValueError("bad classes")
                if self.only_crop and any(c.split("__", 1)[0] != self.only_crop for c in classes):
                    raise ValueError("a one-crop model with other crops in it")
                sure = meta.get("sure_labels")   # optional (8 Dec 2026): labels that may be called "likely"
                if sure is not None and (not isinstance(sure, list) or any(s not in classes for s in sure)):
                    raise ValueError("sure_labels must be a list of the model's own labels")
                if hashlib.sha256(model_file.read_bytes()).hexdigest() != meta.get("model_sha256"):
                    self.reason = "model_changed"
                    return
            except Exception:
                self.reason = "model_invalid"
                return
            try:
                import onnxruntime as ort
            except ImportError:
                self.reason = "runtime_missing"
                return
            try:
                session = ort.InferenceSession(str(model_file), providers=["CPUExecutionProvider"])
                if int(session.get_outputs()[0].shape[-1]) != len(classes):
                    self.reason = "model_invalid"
                    return
            except Exception:
                self.reason = "model_invalid"
                return
            self._session, self.meta, self.reason = session, meta, None

    def status(self) -> dict:
        self._load()
        if self._session is None:
            return {"ready": False, "reason": self.reason, "crops": []}
        crops = sorted({c.split("__", 1)[0] for c in self.meta["classes"]} & set(SCAN_CROPS))
        return {"ready": True, "reason": None, "crops": crops}

    def predict(self, jpeg: bytes, crop: str | None) -> dict:
        self._load()
        if self._session is None:
            raise ScanError("Scanning is not ready yet.")
        meta = self.meta
        data = preprocess(jpeg, int(meta["input_size"]), meta["mean"], meta["std"])
        name = self._session.get_inputs()[0].name
        scores = self._session.run(None, {name: data})[0][0]
        preds = rank(softmax(scores), meta["classes"], crop)
        return {"verdict": verdict(preds, meta.get("sure_labels")), "predictions": preds, "test_accuracy": meta.get("test_accuracy"), "model": self.name}


_engines: dict[str, ScanEngine] = {}


def get_engine(name: str = "crop_scan") -> ScanEngine:
    """The all-crops model, or (with a name from CROP_MODELS) one crop's own model. Loaded once, on first use."""
    if name not in _engines:
        only = next((crop for crop, n in CROP_MODELS.items() if n == name), None)
        _engines[name] = ScanEngine(name=name, only_crop=only)
    return _engines[name]


def engine_for(crop: str | None) -> ScanEngine:
    """The crop's own model when the farmer named the crop and that model is installed; otherwise the all-crops model."""
    if crop in CROP_MODELS:
        own = get_engine(CROP_MODELS[crop])
        if own.status()["ready"]:
            return own
    return get_engine()


def scan_status() -> dict:
    """Ready if an installed model knows a crop in SCAN_CROPS (only tomato since 8 Dec 2026); crops = those crops."""
    main = get_engine().status()
    own = [crop for crop, name in CROP_MODELS.items() if get_engine(name).status()["ready"] and crop in SCAN_CROPS]
    crops = sorted(set(main["crops"]) | set(own))
    if not crops:   # no model, or the installed model knows no crop we scan
        return {"ready": False, "reason": main["reason"] or "no_supported_crop", "crops": []}
    return {"ready": True, "reason": None, "crops": crops}
