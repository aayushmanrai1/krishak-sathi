"""Test the old and the new tomato scan through the SERVER'S OWN CODE, on the test photos only.

Run from 1_backend_server/ with the backend's Python (it has onnxruntime), after train_tomato_scan.py:

    .venv/bin/python -I ../4_leaf_scan_model/evaluate_tomato_scan.py --work ../4_leaf_scan_model/tomato_work \
        --new ../4_leaf_scan_model/export_tomato --old models

Each test photo goes through app.scan_engine.ScanEngine.predict(jpeg, "tomato"), exactly what POST /api/scan does when
the farmer picks Tomato: the old all-crops model (crop_scan.onnx) and the new tomato-only model (tomato_scan.onnx).
Writes <new>/server_test.md. Status: Implemented (2 Dec 2026). Leaf scan is a PROPOSED feature.

Columns, in plain words:
- right: the top guess is the true label.
- "likely": how often the app would say "likely" (60 % or more).
- right when "likely": of those, how often the guess was right.
- wrong book link when "likely": the app was "likely" and its top guess opens a DIFFERENT book page than the truth
  (or a book page when the truth has none). This is the mistake that matters most for a farmer.
"""
import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "1_backend_server"
sys.path.insert(0, str(BACKEND))

from app.problem_rules import book_key_for_scan  # noqa: E402
from app.scan_engine import ScanEngine  # noqa: E402


def stats(results: list[tuple[str, dict]]) -> dict:
    n = len(results)
    right = sure = sure_right = wrong_link = 0
    for truth, out in results:
        top = out["predictions"][0]
        label = f"{top['crop']}__{top['condition']}"
        ok = label == truth
        right += ok
        if out["verdict"] == "likely":
            sure += 1
            sure_right += ok
            t_crop, _, t_cond = truth.partition("__")
            if book_key_for_scan(top["crop"], top["condition"]) not in (None, book_key_for_scan(t_crop, t_cond)):
                wrong_link += 1
    pct = lambda a, b: f"{100 * a / b:.0f} %" if b else "–"  # noqa: E731
    return {"n": n, "right": pct(right, n), "likely": pct(sure, n), "right_when_likely": pct(sure_right, sure),
            "wrong_link_when_likely": f"{wrong_link} ({pct(wrong_link, n)})"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--old", required=True)
    args = ap.parse_args()
    work = Path(args.work)
    new = ScanEngine(models_dir=Path(args.new), name="tomato_scan", only_crop="tomato")
    old = ScanEngine(models_dir=Path(args.old))
    for e in (new, old):
        if not e.status()["ready"]:
            raise SystemExit(f"{e.dir}/{e.name}: not ready ({e.reason})")
    old_classes = set(old.meta["classes"])
    rows = [r for r in csv.DictReader((work / "index.csv").open(encoding="utf-8")) if r["split"] == "test"]

    by = defaultdict(lambda: {"new": [], "old": [], "new_same": []})
    healthy = defaultdict(lambda: {"new": [0, 0], "old": [0, 0]})
    for r in rows:
        jpeg = (work / r["file"]).read_bytes()
        out_new, out_old = new.predict(jpeg, "tomato"), old.predict(jpeg, "tomato")
        src = r["source"]
        if r["label"] == "diseased" or src == "bangladesh_field_heldout":  # only healthy / diseased is known
            truth_h = r["label"] == "tomato__healthy"
            for k, out in (("new", out_new), ("old", out_old)):
                healthy[src][k][0] += (out["predictions"][0]["condition"] == "healthy") == truth_h
                healthy[src][k][1] += 1
            continue
        groups = [src] + ([] if src == "plantvillage_lab" else ["ALL FIELD PHOTOS"])
        for g in groups:
            by[g]["new"].append((r["label"], out_new))
            if r["label"] in old_classes:  # the old model has no leaf-miner class
                by[g]["old"].append((r["label"], out_old))
                by[g]["new_same"].append((r["label"], out_new))

    lines = ["# Tomato scan, tested through the server's code (crop = tomato)", "",
             "| Test photos | n | model | right | \"likely\" | right when \"likely\" | wrong book link when \"likely\" |",
             "|---|---|---|---|---|---|---|"]
    order = sorted(by, key=lambda g: (g == "ALL FIELD PHOTOS", g == "plantvillage_lab", g))
    for g in order:
        d = by[g]
        for name, res in (("new", d["new"]), ("old (same photos)", d["old"]), ("new (same photos)", d["new_same"])):
            if not res or (name == "new (same photos)" and len(d["new_same"]) == len(d["new"])):
                continue
            s = stats(res)
            lines.append(f"| {g} | {s['n']} | {name} | {s['right']} | {s['likely']} | {s['right_when_likely']} | {s['wrong_link_when_likely']} |")
    for src, d in healthy.items():
        for k in ("new", "old"):
            ok, n = d[k]
            lines.append(f"| {src} (healthy or not only) | {n} | {k} | {100 * ok / n:.0f} % | | | |")
    lines += ["", "\"old (same photos)\" leaves out leaf-miner photos, because the old model has no such class.",
              f"New model file SHA-256: `{new.meta['model_sha256']}`; old: `{old.meta['model_sha256']}`."]
    text = "\n".join(lines) + "\n"
    (Path(args.new) / "server_test.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
