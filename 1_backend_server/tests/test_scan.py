import hashlib
import io
import json

import numpy as np
import pytest
from PIL import Image

from app import scan_engine as se

CLASSES = ["tomato__healthy", "tomato__late_blight", "potato__early_blight", "potato__healthy"]


def jpeg(size=(64, 48)):
    b = io.BytesIO()
    Image.new("RGB", size, (30, 160, 40)).save(b, "JPEG")
    return b.getvalue()


class FakeSession:
    def __init__(self, scores):
        self.scores = scores
    def get_inputs(self):
        return [type("I", (), {"name": "x"})()]
    def run(self, _o, feed):
        assert feed["x"].shape == (1, 3, 32, 32) and feed["x"].dtype == np.float32
        return [np.asarray([self.scores], dtype="float32")]


def engine(scores):
    e = se.ScanEngine(session=FakeSession(scores))
    e.meta = {"classes": CLASSES, "input_size": 32, "mean": [0.5] * 3, "std": [0.5] * 3, "test_accuracy": 0.9}
    return e


def test_rank_limits_to_chosen_crop():
    probs = [0.05, 0.05, 0.8, 0.1]
    top = se.rank(probs, CLASSES, "tomato")
    assert {p["crop"] for p in top} == {"tomato"} and abs(sum(p["confidence"] for p in top) - 1) < 0.01
    assert se.rank(probs, CLASSES, None)[0]["condition"] == "early_blight"
    with pytest.raises(se.ScanError):
        se.rank(probs, CLASSES, "maize")


@pytest.mark.parametrize("conf,expected", [(0.9, "likely"), (0.5, "unsure"), (0.2, "not_sure")])
def test_verdict(conf, expected):
    assert se.verdict([{"confidence": conf}]) == expected


def guess(condition, conf):
    return [{"crop": "tomato", "condition": condition, "confidence": conf}]


def test_only_sure_labels_may_be_likely():
    sure = ["tomato__healthy", "tomato__late_blight"]
    assert se.verdict(guess("late_blight", 0.9), sure) == "likely"
    assert se.verdict(guess("septoria_leaf_spot", 0.9), sure) == "unsure"   # never "fairly sure" (8 Dec 2026)
    assert se.verdict(guess("septoria_leaf_spot", 0.5), sure) == "unsure"
    assert se.verdict(guess("septoria_leaf_spot", 0.2), sure) == "not_sure"
    assert se.verdict(guess("septoria_leaf_spot", 0.9)) == "likely"       # no list (all-crops model): as before


def test_predict_uses_the_models_sure_labels():
    e = tomato_engine([0, 0, 5])   # leaf_miner wins clearly
    e.meta["sure_labels"] = ["tomato__healthy"]
    assert e.predict(jpeg(), "tomato")["verdict"] == "unsure"
    e.meta["sure_labels"] = ["tomato__leaf_miner"]
    assert e.predict(jpeg(), "tomato")["verdict"] == "likely"


def test_bad_sure_labels_refused(tmp_path):
    (tmp_path / "tomato_scan.onnx").write_bytes(b"model")
    (tmp_path / "tomato_scan_labels.json").write_text(json.dumps(
        {"classes": TOMATO, "sure_labels": ["tomato__septoria_leaf_spot"], "model_sha256": hashlib.sha256(b"model").hexdigest()}))
    e = se.ScanEngine(models_dir=tmp_path, name="tomato_scan", only_crop="tomato")
    assert e.status()["reason"] == "model_invalid"   # a label the model does not have


def test_predict_end_to_end():
    r = engine([0.0, 5.0, 0.0, 0.0]).predict(jpeg(), "tomato")
    assert r["predictions"][0]["condition"] == "late_blight" and r["verdict"] == "likely" and r["test_accuracy"] == 0.9


def test_rejects_huge_dimensions_before_decoding():
    with pytest.raises(se.ScanError):
        se.preprocess(jpeg((3000, 3000)), 32, [0.5] * 3, [0.5] * 3)


def test_rejects_non_jpeg():
    b = io.BytesIO(); Image.new("RGB", (40, 40)).save(b, "PNG")
    with pytest.raises(se.ScanError):
        se.preprocess(b.getvalue(), 32, [0.5] * 3, [0.5] * 3)
    with pytest.raises(se.ScanError):
        se.preprocess(b"garbage" * 50, 32, [0.5] * 3, [0.5] * 3)


def test_not_ready_without_model(tmp_path):
    e = se.ScanEngine(models_dir=tmp_path)
    assert e.status() == {"ready": False, "reason": "model_missing", "crops": []}
    with pytest.raises(se.ScanError):
        e.predict(jpeg(), None)


def test_changed_model_file_refused(tmp_path):
    (tmp_path / "crop_scan.onnx").write_bytes(b"model")
    (tmp_path / "crop_scan_labels.json").write_text(json.dumps({"classes": CLASSES, "model_sha256": hashlib.sha256(b"other").hexdigest()}))
    assert se.ScanEngine(models_dir=tmp_path).status()["reason"] == "model_changed"


def test_status_lists_only_tomato():
    # the model knows potato too, but the scan is tomato only since 8 Dec 2026
    assert engine([0, 0, 0, 0]).status() == {"ready": True, "reason": None, "crops": ["tomato"]}


def test_scan_crop_is_tomato_only():
    assert se.scan_crop("tomato") == "tomato"
    assert se.scan_crop(None) == "tomato"   # no crop given: checked as tomato
    assert se.scan_crop("") == "tomato"
    for other in ["potato", "chilli", "brinjal", "tea", "banana"]:
        with pytest.raises(se.ScanError, match="Only tomato"):
            se.scan_crop(other)


def test_rate_limit():
    se._RECENT.clear()
    assert all(se.allow_scan("u", now=1000.0 + i) for i in range(20))
    assert se.allow_scan("u", now=1100.0) is False
    assert se.allow_scan("u", now=1000.0 + 3700) is True


# --- the tomato-only model (2 Dec 2026) ---

TOMATO = ["tomato__healthy", "tomato__late_blight", "tomato__leaf_miner"]


def tomato_engine(scores):
    e = se.ScanEngine(session=FakeSession(scores), name="tomato_scan", only_crop="tomato")
    e.meta = {"classes": TOMATO, "input_size": 32, "mean": [0.5] * 3, "std": [0.5] * 3, "test_accuracy": 0.8}
    return e


@pytest.fixture
def engines(monkeypatch):
    found = {}
    monkeypatch.setattr(se, "_engines", found)
    return found


def test_tomato_picked_uses_tomato_model(engines):
    engines["crop_scan"], engines["tomato_scan"] = engine([0, 0, 0, 0]), tomato_engine([0, 0, 5])
    out = se.engine_for("tomato").predict(jpeg(), "tomato")
    assert out["model"] == "tomato_scan"
    assert out["predictions"][0]["condition"] == "leaf_miner" and out["test_accuracy"] == 0.8


def test_other_crop_or_no_crop_uses_all_crops_model(engines):
    engines["crop_scan"], engines["tomato_scan"] = engine([0, 0, 0, 0]), tomato_engine([0, 0, 5])
    assert se.engine_for("potato").name == "crop_scan"
    assert se.engine_for(None).name == "crop_scan"


def test_missing_tomato_model_falls_back(engines, tmp_path):
    engines["crop_scan"] = engine([0, 0, 0, 0])
    engines["tomato_scan"] = se.ScanEngine(models_dir=tmp_path, name="tomato_scan", only_crop="tomato")
    assert se.engine_for("tomato").name == "crop_scan"


def test_tomato_model_with_other_crops_refused(tmp_path):
    (tmp_path / "tomato_scan.onnx").write_bytes(b"model")
    (tmp_path / "tomato_scan_labels.json").write_text(json.dumps(
        {"classes": ["tomato__healthy", "potato__healthy"], "model_sha256": hashlib.sha256(b"model").hexdigest()}))
    e = se.ScanEngine(models_dir=tmp_path, name="tomato_scan", only_crop="tomato")
    assert e.status()["reason"] == "model_invalid"


def test_status_with_only_the_tomato_model(engines, tmp_path):
    engines["crop_scan"] = se.ScanEngine(models_dir=tmp_path)
    engines["tomato_scan"] = tomato_engine([0, 0, 0])
    assert se.scan_status() == {"ready": True, "reason": None, "crops": ["tomato"]}


def test_status_offers_tomato_only(engines):
    engines["crop_scan"], engines["tomato_scan"] = engine([0, 0, 0, 0]), tomato_engine([0, 0, 0])
    assert se.scan_status()["crops"] == ["tomato"]   # the all-crops model knows potato, but it is not offered


def test_status_not_ready_when_no_model_knows_tomato(engines, tmp_path):
    potato_only = se.ScanEngine(session=FakeSession([0, 0]))
    potato_only.meta = {"classes": ["potato__early_blight", "potato__healthy"], "input_size": 32, "mean": [0.5] * 3, "std": [0.5] * 3}
    engines["crop_scan"] = potato_only
    engines["tomato_scan"] = se.ScanEngine(models_dir=tmp_path, name="tomato_scan", only_crop="tomato")   # missing
    assert se.scan_status() == {"ready": False, "reason": "no_supported_crop", "crops": []}
