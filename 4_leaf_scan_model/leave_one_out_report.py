"""Combine the leave-one-set-out runs: how good is the tomato model on a place it has never seen, and how sure may it be?

Run from 4_leaf_scan_model/ after the train_tomato_scan.py --holdout runs (see README.md "Tomato-only model"):

    .venv-train/bin/python -I leave_one_out_report.py --loso loso

Writes loso/report.md and loso/summary.json (the temperature and the new-place accuracy for the final model).
Status: Implemented (2 Dec 2026). Leaf scan is a PROPOSED feature.

In plain words:
- Each run left one whole photo set out of training; its result on that set is the "new place" result.
- The temperature (how sure the scores are) is chosen so that the confidence matches reality on LEFT-OUT sets. To keep
  it fair, each run is scored with a temperature picked from the OTHER runs only. The final model gets the middle value.
- "wrong book link when likely": the app said "likely" and the guess opens a different book page than the truth
  (or a book page when the truth has none).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "1_backend_server"))
from app.problem_rules import book_key_for_scan  # noqa: E402  (plain Python, no server needed)

SURE, UNSURE = 0.60, 0.40


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def best_temperature(logits, y):
    ts = np.arange(0.3, 6.01, 0.05)
    nll = [-np.log(np.clip(softmax(logits / t)[np.arange(len(y)), y], 1e-12, 1)).mean() for t in ts]
    return round(float(ts[int(np.argmin(nll))]), 2)


def book(label: str):
    crop, _, cond = label.partition("__")
    return book_key_for_scan(crop, cond)


def stats(logits, y, classes, t):
    p = softmax(logits / t)
    pred, conf = p.argmax(1), p.max(1)
    sure = conf >= SURE
    wrong_link = sum(1 for i in np.where(sure)[0]
                     if book(classes[pred[i]]) is not None and book(classes[pred[i]]) != book(classes[y[i]]))
    return {"n": int(len(y)), "accuracy": round(float((pred == y).mean()), 3),
            "likely_share": round(float(sure.mean()), 3),
            "accuracy_when_likely": round(float((pred[sure] == y[sure]).mean()), 3) if sure.any() else None,
            "cannot_tell_share": round(float((conf < UNSURE).mean()), 3),
            "wrong_book_link_when_likely": round(wrong_link / len(y), 3)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--loso", required=True)
    args = ap.parse_args()
    root = Path(args.loso)
    runs = {}
    for d in sorted(p for p in root.iterdir() if (p / "test_scores.npz").is_file()):
        z = np.load(d / "test_scores.npz", allow_pickle=False)
        m = z["source"] == d.name
        runs[d.name] = {"logits": z["logits"][m], "y": z["y"][m], "classes": [str(c) for c in z["classes"]],
                        "report": json.loads((d / "test_report.json").read_text())}
    if len(runs) < 2:
        raise SystemExit("need at least two leave-one-set-out runs")
    best_t = {s: best_temperature(r["logits"], r["y"]) for s, r in runs.items()}
    final_t = round(float(np.median(list(best_t.values()))), 2)

    lines = ["# Tomato scan: leave-one-set-out (a whole photo set left out of training, then tested)", "",
             f"Temperature that fits each left-out set best: {best_t}. Final model uses the middle value: **{final_t}**.", "",
             "| Left-out set | photos | model | right | \"likely\" | right when \"likely\" | \"cannot tell\" | wrong book link when \"likely\" |",
             "|---|---|---|---|---|---|---|---|"]
    accs, out = [], {}
    for s, r in runs.items():
        others = [t for k, t in best_t.items() if k != s]
        t_fair = round(float(np.median(others)), 2)
        new = stats(r["logits"], r["y"], r["classes"], t_fair)
        accs.append(new["accuracy"])
        old = r["report"].get(s, {}).get("old_model") or {}
        out[s] = {"new": new, "temperature_used": t_fair, "old": {k: old.get(k) for k in ("n", "accuracy", "likely_share", "accuracy_when_likely")}}
        pct = lambda v: "–" if v is None else f"{100 * v:.0f} %"  # noqa: E731
        lines.append(f"| {s} | {new['n']} | new (temperature {t_fair}) | {pct(new['accuracy'])} | {pct(new['likely_share'])} | "
                     f"{pct(new['accuracy_when_likely'])} | {pct(new['cannot_tell_share'])} | {pct(new['wrong_book_link_when_likely'])} |")
        lines.append(f"| {s} | {old.get('n', '–')} | old all-crops model | {pct(old.get('accuracy'))} | {pct(old.get('likely_share'))} | "
                     f"{pct(old.get('accuracy_when_likely'))} | | |")
        bd = r["report"].get("bangladesh_field_heldout")
        if bd:
            out[s]["bangladesh_healthy_or_not"] = {"new": bd.get("healthy_or_not_accuracy"), "old": bd.get("old_model_healthy_or_not_accuracy")}
    new_place = round(float(np.mean(accs)), 3)
    lines += ["", f"**New-place accuracy (average over the left-out sets): {100 * new_place:.0f} %.** This is the number the "
              "app shows for the tomato model.", "",
              "Bangladesh healthy-or-not (never trained on, in every run): " +
              "; ".join(f"{s}: new {v['bangladesh_healthy_or_not']['new']}, old {v['bangladesh_healthy_or_not']['old']}"
                        for s, v in out.items() if "bangladesh_healthy_or_not" in v)]
    text = "\n".join(lines) + "\n"
    (root / "report.md").write_text(text, encoding="utf-8")
    (root / "summary.json").write_text(json.dumps({"final_temperature": final_t, "new_place_accuracy": new_place,
                                                   "best_temperature_per_set": best_t, "runs": out}, indent=1), encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
