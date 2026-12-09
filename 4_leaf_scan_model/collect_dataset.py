"""Step 1 of training: gather the downloaded datasets into ONE folder with classes named  crop__condition.

Run on Google Colab (or your computer). UNTESTED against the real downloads: it prints everything it skips, so check that list.

Examples (paths are where you unzipped each dataset):
  python collect_dataset.py --out data \
      --source plantvillage=/content/PlantVillage \
      --source crop-condition=/content/vegetable_leaf_disease \
      --source condition-only:brinjal=/content/brinjal_leaf \
      --source condition-only:chilli=/content/chilli_leaf \
      --source beans=/content/beans_train
Layouts:
  plantvillage            folders named  Tomato___Late_blight  (crop___condition)
  crop-condition          PATH/<Crop>/<Condition>/*.jpg
  condition-only:<crop>   PATH/<Condition>/*.jpg   (the whole dataset is one crop)
  beans                   PATH/<angular_leaf_spot|bean_rust|healthy>/*.jpg  (iBean, becomes green_beans)
"""
import argparse
import random
import re
import shutil
from pathlib import Path

CROPS = {"tomato", "potato", "cauliflower", "cabbage", "green_beans", "brinjal", "chilli", "maize", "broccoli", "turnip", "capsicum", "tea", "coffee"}
ALIASES = {"pepper_bell": "capsicum", "pepper": "capsicum", "bell_pepper": "capsicum", "corn": "maize", "corn_maize": "maize",
           "eggplant": "brinjal", "bean": "green_beans", "beans": "green_beans", "chili": "chilli", "chilly": "chilli"}
IMAGES = {".jpg", ".jpeg", ".png"}
MAX_PER_CLASS = 1500
MIN_PER_CLASS = 100


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def crop_code(text: str) -> str | None:
    s = slug(text)
    s = ALIASES.get(s, s)
    return s if s in CROPS else None


def condition_code(text: str) -> str:
    s = slug(text)
    s = s.removeprefix("tea_")                                   # "Tea Brown Blight" -> brown_blight
    s = {"clr": "leaf_rust", "healthy_leaves": "healthy", "algal_spot": "algal_leaf_spot", "red_spot": "red_leaf_spot",
         "gray_blight": "grey_blight", "diseased_leaves": "diseased"}.get(s, s)
    return "healthy" if s.startswith("health") or s in ("normal", "fresh") else s


def images_in(folder: Path) -> list[Path]:
    return [p for p in folder.rglob("*") if p.suffix.lower() in IMAGES]


def squeeze(root: Path) -> Path:
    """Zips often hold one wrapper folder; step inside it until real folders (or pictures) appear."""
    while True:
        subs = [p for p in root.iterdir() if p.is_dir() and not p.name.startswith(("__MACOSX", "."))]
        has_images = any(p.suffix.lower() in IMAGES for p in root.iterdir() if p.is_file())
        inner = any(q.is_dir() for q in subs[0].iterdir()) if len(subs) == 1 else False
        if len(subs) == 1 and not has_images and inner and crop_code(subs[0].name) is None:
            root = subs[0]
        else:
            return root


def walk(kind: str, arg: str | None, root: Path):
    """Yield (crop, condition, folder) for every class folder found."""
    if kind != "plantvillage":
        root = squeeze(root)
    if kind == "plantvillage":
        for d in sorted(p for p in root.rglob("*") if p.is_dir() and "___" in p.name):
            crop, cond = d.name.split("___", 1)
            yield crop, cond, d
    elif kind == "crop-condition":
        for crop_dir in sorted(p for p in root.iterdir() if p.is_dir()):
            subdirs = sorted(p for p in crop_dir.iterdir() if p.is_dir())
            if subdirs:
                for cond_dir in subdirs:
                    yield crop_dir.name, cond_dir.name, cond_dir
            else:   # one folder holds both, like "Cabbage Grey mould disease": first word = crop, the rest = condition
                first, _, rest = crop_dir.name.partition(" ")
                yield first, rest.strip() or "unknown", crop_dir
    elif kind == "condition-only":
        # every folder that directly holds pictures is one class; folders may be nested (Diseased leaves/Blister Blight)
        skip = ("__macosx", "compressed", "custom residual")      # copies of the same pictures: would leak between training and test
        for cond_dir in sorted(p for p in [root, *root.rglob("*")] if p.is_dir() and not any(w in str(p.relative_to(root)).lower() for w in skip)):
            if any(f.suffix.lower() in IMAGES for f in cond_dir.iterdir() if f.is_file()):
                yield arg, cond_dir.name, cond_dir
    elif kind == "beans":
        for cond_dir in sorted(p for p in root.iterdir() if p.is_dir()):
            yield "green_beans", cond_dir.name, cond_dir
    else:
        raise SystemExit(f"unknown layout: {kind}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--source", action="append", required=True, help="layout=path")
    args = ap.parse_args()
    out = Path(args.out)
    random.seed(1)
    counts: dict[str, int] = {}
    for spec in args.source:
        layout, _, path = spec.partition("=")
        kind, _, arg = layout.partition(":")
        root = Path(path)
        if not root.is_dir():
            print(f"SKIP  {spec}: folder not found")
            continue
        for crop, cond, folder in walk(kind, arg or None, root):
            code = crop_code(crop)
            if code is None:
                print(f"skip  {crop} / {cond}: crop not in our list")
                continue
            name = f"{code}__{condition_code(cond)}"
            files = [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in IMAGES] if kind == "condition-only" else images_in(folder)
            random.shuffle(files)
            target = out / name
            target.mkdir(parents=True, exist_ok=True)
            have = counts.get(name, 0)
            for f in files[: max(0, MAX_PER_CLASS - have)]:
                shutil.copy(f, target / f"{kind}_{have}{f.suffix.lower()}")
                have += 1
            counts[name] = have
    print("\nclass                              images")
    for name, n in sorted(counts.items()):
        print(f"{name:34} {n:6}" + ("   <-- very few, expect weak results" if n < MIN_PER_CLASS else ""))
    print(f"\n{len(counts)} classes in {out}")


if __name__ == "__main__":
    main()
