"""Which diseases may the app call "fairly sure"? (leaf scan: PROPOSED; 8 Dec 2026)

Reads the saved scores of the leave-one-set-out runs (each photo set left out of training, then tested), so every
photo used here is one the model never trained on. Prints:
  1. how often each disease was named, and how often that was right (the "Septoria too often" problem),
  2. per disease: "fairly sure" answers (>= 60 %) and how many were right,
  3. the "sure_labels" rule, measured honestly: each left-out set is judged by a list chosen on the other sets,
  4. the list chosen on all the sets: this goes into the model's labels file as "sure_labels".

    cd 4_leaf_scan_model
    .venv-train/bin/python -I sure_labels_check.py loso_v3 1.4

Arguments: the leave-one-set-out folder and the model's temperature (in its labels file). Optional third argument
(8 Dec 2026): the left-out sets to use, comma separated (default: every run in the folder), e.g. the five old places
to compare loso_v4 with loso_v5.
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np

SURE, MIN_ANSWERS, MIN_RIGHT = 0.60, 30, 0.75

folder, temperature = Path(sys.argv[1]), float(sys.argv[2])
HELD = (sys.argv[3].split(",") if len(sys.argv) > 3
        else sorted(d.name for d in folder.iterdir() if (d / "test_scores.npz").is_file()))
print("left-out sets:", ", ".join(HELD))
data = {}
for h in HELD:
    d = np.load(folder / h / "test_scores.npz", allow_pickle=False)
    m = d["source"] == h
    z = d["logits"][m] / temperature
    p = np.exp(z - z.max(1, keepdims=True))
    data[h] = (p / p.sum(1, keepdims=True), d["y"][m])
    classes = [str(c) for c in d["classes"]]
short = [c.split("__", 1)[1] for c in classes]


def pick(p, y):
    """Diseases whose "fairly sure" answers were right often enough, on these photos."""
    top, conf = p.argmax(1), p.max(1)
    ok = []
    for i in range(len(classes)):
        k = (top == i) & (conf >= SURE)
        if k.sum() >= MIN_ANSWERS and (y[k] == i).mean() >= MIN_RIGHT:
            ok.append(i)
    return ok


P = np.concatenate([data[h][0] for h in HELD])
Y = np.concatenate([data[h][1] for h in HELD])
top, conf = P.argmax(1), P.max(1)
print(f"held-out field photos: {len(Y)}   right top guess: {(top == Y).mean():.1%}\n")
print(f"{'disease':38} {'really':>6} {'named':>6} {'right':>6} {'sure':>5} {'right':>6}")
for i, c in enumerate(short):
    named = top == i
    sure = named & (conf >= SURE)
    r1 = f"{(Y[named] == i).mean():.0%}" if named.sum() else "-"
    r2 = f"{(Y[sure] == i).mean():.0%}" if sure.sum() else "-"
    print(f"{c:38} {(Y == i).sum():6d} {named.sum():6d} {r1:>6} {sure.sum():5d} {r2:>6}")

sep = short.index("septoria_leaf_spot")
wrong = Counter(short[y] for y in Y[(top == sep) & (Y != sep)])
print("\nwhen it wrongly said Septoria, the photo really showed:", dict(wrong.most_common()))

now_n = now_r = rule_n = rule_r = 0
for h in HELD:
    Po = np.concatenate([data[o][0] for o in HELD if o != h])
    Yo = np.concatenate([data[o][1] for o in HELD if o != h])
    ok = pick(Po, Yo)
    p, y = data[h]
    t, c = p.argmax(1), p.max(1)
    lk = c >= SURE
    now_n += lk.sum(); now_r += (t[lk] == y[lk]).sum()
    lk2 = lk & np.isin(t, ok)
    rule_n += lk2.sum(); rule_r += (t[lk2] == y[lk2]).sum()
    print(f"  list chosen without {h}: {[short[i] for i in ok]}")
print(f"\n'fairly sure' now:       {now_n} answers, right {now_r / now_n:.1%}")
print(f"'fairly sure' with rule: {rule_n} answers, right {rule_r / rule_n:.1%}  (each set judged by a list from the other sets)")
print("\nsure_labels (chosen on all these sets):", [classes[i] for i in pick(P, Y)])
