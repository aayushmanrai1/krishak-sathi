"""Collect the tomato leaf photos into one folder of small JPEGs plus an index, ready for train_tomato_scan.py.

Run from 4_leaf_scan_model/ with the training environment (see README.md, "Tomato-only model"):

    .venv-train/bin/python -I prepare_tomato_data.py --data ../5_data_and_sources/tomato/scan_datasets --out tomato_work

Status: Implemented (2 Dec 2026). Leaf scan is a PROPOSED feature.

What it does:
- Reads each downloaded set where it lies (zip files are read, not unpacked; Hugging Face sets are .parquet files).
- Gives every photo one of our labels (tomato__early_blight, ...). Folder names it does not know are skipped and printed.
- Shrinks each photo so its longer side is at most 384 px (training uses 224 px) and saves it as tomato_work/img/<hash>.jpg.
- Removes exact copies (same bytes), and photos with conflicting labels.
- Splits into train / val / test. Some photos are never trained on, so the test shows how the model does on photos
  from a place it has never seen:
      bangladesh (healthy / diseased only)          -> all test, used only for "healthy or not"
      tuta: one farm (Kukareta)                     -> test; the other two farms -> train / val
      the 3 Wikimedia photos (scan_test_web)        -> test
  The other sets are split by a hash of the photo: about 80 % train, 10 % val, 10 % test (PlantDoc keeps its own test).
  For "a whole new place", train_tomato_scan.py --holdout leaves one whole set out (leave-one-set-out).
  Changed 2 Dec 2026: Netrokona was first kept entirely for testing; the first model then did badly on it (27 %), so it
  is now split like the others and tested by leaving it out in turn.
  Added 9 Dec 2026: the Tanzania net-house Tuta absoluta set (leaf miner and healthy young plants), split by plant.
  Added 3 Dec 2026: two more Bangladesh sets from Mendeley (Rachin & Likhon jttrv2w27r, Hossain et al. 93h9p62kg4),
  split like the others. They bring leaf-miner photos from two more places. Their magnesium deficiency, insect damage
  and Cercospora leaf mould folders are skipped (no class here and no book row).
- Removes near-copies: a training photo that looks almost the same as a test photo (difference hash within 4 bits)
  is dropped from training, so the test is not a memory test.
"""
import argparse
import csv
import hashlib
import io
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = 60_000_000  # refuse absurdly large pictures
MAX_SIDE = 384
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
TUTA_TEST_FARM = "Kukareta"

CLASSES = [
    "tomato__bacterial_spot", "tomato__early_blight", "tomato__healthy", "tomato__late_blight", "tomato__leaf_miner",
    "tomato__leaf_mold", "tomato__septoria_leaf_spot", "tomato__spider_mites_two_spotted_spider_mite",
    "tomato__target_spot", "tomato__tomato_mosaic_virus", "tomato__tomato_yellow_leaf_curl_virus",
]

# Folder or label name -> our class. Checked in this order; the first match wins. None = skip on purpose.
NAME_RULES = [
    (r"fruit|augment|stunt|bushy", None),           # fruit photos and artificial copies are not used
    # added 3 Dec 2026 for the two Bangladesh Mendeley sets: labels with no class here (and no book row) are skipped;
    # "Cercospora leaf mold" is a different disease from leaf mould, so it must be caught before the "mould" rule
    (r"cercospora|insect damage|magnesium|deficien|uncategor", None),
    # added 8 Dec 2026 for the Pirojpur set: "yellow leaf" alone (not "yellow leaf curl") may be a nutrient problem,
    # and "blight leaf" does not say early or late; wilts and shot hole have no class here
    (r"yellow leaf(?! curl)|^(?!.*\b(early|late)\b).*blight leaf|fusarium|verticil|wilt|shot hole", None),
    # added 8 Dec 2026 (night) for the Maharashtra set: "A+B" folders hold two problems at once; insect attack and
    # physiological disorder have no class. Alternaria (alone) is the early blight fungus (Alternaria solani)
    (r"\+|insect|physiolog|powdery|whitefly", None),
    (r"^alternaria$", "tomato__early_blight"),
    (r"bact", "tomato__bacterial_spot"),           # one set spells it "Bacteiral"
    (r"early", "tomato__early_blight"),
    (r"late", "tomato__late_blight"),
    (r"septor", "tomato__septoria_leaf_spot"),   # the Pakistan set spells it "septora"
    (r"mou?ld", "tomato__leaf_mold"),
    (r"spider|mite", "tomato__spider_mites_two_spotted_spider_mite"),
    (r"target", "tomato__target_spot"),
    (r"mosaic", "tomato__tomato_mosaic_virus"),
    (r"curl|yellow", "tomato__tomato_yellow_leaf_curl_virus"),
    (r"miner|tuta", "tomato__leaf_miner"),
    (r"healthy|^tomato leaf$|^disease free$", "tomato__healthy"),   # Pirojpur set: "Disease_Free"
]


def label_for(name: str) -> str | None:
    n = name.strip().lower().replace("_", " ")
    for pattern, label in NAME_RULES:
        if re.search(pattern, n):
            return label
    return None


def shrink(raw: bytes) -> tuple[bytes, int] | None:
    """Small JPEG and its 64-bit difference hash, or None if the picture cannot be read."""
    try:
        im = Image.open(io.BytesIO(raw))
        im = ImageOps.exif_transpose(im).convert("RGB")
    except Exception:  # noqa: BLE001
        return None
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    im.save(out, "JPEG", quality=90)
    g = np.asarray(im.convert("L").resize((9, 8)), dtype=np.int16)
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    return out.getvalue(), int("".join("1" if b else "0" for b in bits), 2)


def turned_hashes(raw: bytes) -> list[int]:
    """64-bit difference hashes of a photo as is and turned / mirrored 7 ways (8 Dec 2026), to find artificial
    copies that are only turned or mirrored. Empty if the picture cannot be read."""
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("L")
    except Exception:  # noqa: BLE001
        return []
    im.thumbnail((256, 256))
    out = []
    for t in (None, Image.FLIP_LEFT_RIGHT, Image.FLIP_TOP_BOTTOM, Image.ROTATE_90, Image.ROTATE_180, Image.ROTATE_270,
              Image.TRANSPOSE, Image.TRANSVERSE):
        g = np.asarray((im if t is None else im.transpose(t)).resize((9, 8)), dtype=np.int16)
        out.append(int("".join("1" if b else "0" for b in (g[:, 1:] > g[:, :-1]).flatten()), 2))
    return out


def hash_split(sha: str, test=True) -> str:
    k = int(sha[:8], 16) % 10
    return "test" if (test and k == 0) else "val" if k == 1 else "train"


def from_parquet(path: Path):
    import json
    import pyarrow.parquet as pq
    t = pq.read_table(path)
    meta = json.loads((t.schema.metadata or {}).get(b"huggingface", b"{}"))
    names = meta.get("info", {}).get("features", {}).get("label", {}).get("names")
    farms = t.column("farm").to_pylist() if "farm" in t.column_names else [None] * t.num_rows
    for img, lab, farm in zip(t.column("image").to_pylist(), t.column("label").to_pylist(), farms):
        yield img["bytes"], names[lab], farm


def from_folders(root: Path):
    """(bytes, folder name, file path) for every picture under root, inside zip files too."""
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix.lower() in IMAGE_EXT:
            if "augment" in str(p.relative_to(root)).lower():
                yield None, "augmented copy", str(p.relative_to(root))
                continue
            yield p.read_bytes(), p.parent.name, str(p.relative_to(root))
        elif p.is_file() and p.suffix.lower() == ".zip":
            with zipfile.ZipFile(p) as z:
                for info in z.infolist():
                    name = info.filename
                    if info.is_dir() or not name.lower().endswith(IMAGE_EXT) or "__MACOSX" in name:
                        continue
                    parts = name.split("/")
                    if "augment" in name.lower():  # artificial copies (flipped, rotated, ...) are never used
                        yield None, "augmented copy", f"{p.name}:{name}"
                        continue
                    yield z.read(info), (parts[-2] if len(parts) > 1 else ""), f"{p.name}:{name}"


def from_bangladesh(folder: Path):
    """Oni & Prama (2024): detection format. A photo counts only when its name (H = healthy, D = diseased) and its
    label file (0 = healthy, 1 = diseased) agree; 87 of 1,028 disagree and are skipped."""
    for zp in sorted(folder.glob("*.zip")):
        with zipfile.ZipFile(zp) as z:
            names = set(z.namelist())
            for name in sorted(names):
                if "/Images/" not in name or not name.lower().endswith(IMAGE_EXT):
                    continue
                stem = name.rsplit("/", 1)[-1].rsplit(".", 1)[0]
                label_file = name.replace("/Images/", "/labels/").rsplit(".", 1)[0] + ".txt"
                ids = {line.split()[0] for line in z.read(label_file).decode("utf-8", "replace").splitlines()
                       if line.strip()} if label_file in names else set()
                letter = stem.split(" ")[0].upper()
                if letter == "H" and ids == {"0"}:
                    yield z.read(name), "tomato__healthy", "H, label 0"
                elif letter == "D" and ids == {"1"}:
                    yield z.read(name), "diseased", "D, label 1"
                else:
                    yield None, None, f"name {letter} and label {sorted(ids)} disagree"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="5_data_and_sources/tomato/scan_datasets")
    ap.add_argument("--web", default=None, help="folder with the Wikimedia test photos (default: ../scan_test_web)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--exclude", default=None,
                    help="CSV with a sha1 column: photos to leave out (3 Dec 2026: excluded_copies.csv, Pakistan/PlantDoc copies)")
    args = ap.parse_args()
    data, out = Path(args.data), Path(args.out)
    web = Path(args.web) if args.web else data.parent / "scan_test_web"
    (out / "img").mkdir(parents=True, exist_ok=True)
    exclude = set()
    if args.exclude:
        exclude = {r["sha1"] for r in csv.DictReader(open(args.exclude, encoding="utf-8"))}

    rows, skipped, unreadable, excluded = [], Counter(), Counter(), Counter()

    def add(raw, label, source, split, note=""):
        if raw is None or label is None:
            skipped[(source, note)] += 1
            return
        if exclude and hashlib.sha1(raw).hexdigest() in exclude:
            excluded[source] += 1
            return
        small = shrink(raw)
        if small is None:
            unreadable[source] += 1
            return
        jpeg, dh = small
        sha = hashlib.sha1(raw).hexdigest()
        f = out / "img" / f"{sha}.jpg"
        if not f.exists():
            f.write_bytes(jpeg)
        rows.append({"sha1": sha, "file": f"img/{sha}.jpg", "label": label, "source": source,
                     "split": split if split else hash_split(sha), "dhash": dh})

    def present(folder):
        p = data / folder
        return p.is_dir() and any(p.iterdir())

    if present("plantvillage_tomato_hf"):
        for f in sorted((data / "plantvillage_tomato_hf").glob("*.parquet")):
            for raw, name, _ in from_parquet(f):
                add(raw, label_for(name), "plantvillage_lab", None, name)
    if present("plantdoc_tomato"):
        for split_dir in ("train", "test"):
            for raw, folder, _ in from_folders(data / "plantdoc_tomato" / split_dir):
                sha = hashlib.sha1(raw).hexdigest()
                add(raw, label_for(folder), "plantdoc_web", "test" if split_dir == "test" else hash_split(sha, test=False), folder)
    if present("tuta_nigeria_hf"):
        for f in sorted((data / "tuta_nigeria_hf").glob("*.parquet")):
            for raw, name, farm in from_parquet(f):
                lab = "tomato__healthy" if name == "healthy" else "tomato__leaf_miner"
                sha = hashlib.sha1(raw).hexdigest()
                add(raw, lab, "tuta_nigeria_field", "test" if farm == TUTA_TEST_FARM else hash_split(sha, test=False), name)
    if present("pakistan_3mbnb82mxd") and any((data / "pakistan_3mbnb82mxd").glob("*.zip")) and not any((data / "pakistan_3mbnb82mxd").glob("*.parts")):
        for raw, folder, _ in from_folders(data / "pakistan_3mbnb82mxd"):
            add(raw, label_for(folder), "pakistan_field", None, folder)
    if present("netrokona_9jxvtgh325") and not any((data / "netrokona_9jxvtgh325").glob("*.parts")):
        for raw, folder, _ in from_folders(data / "netrokona_9jxvtgh325"):
            add(raw, label_for(folder), "netrokona_field", None, folder)
    # added 3 Dec 2026: two Bangladesh field sets from Mendeley, one file per photo, folder name = label
    for folder, source in (("bangladesh_jttrv2w27r", "bangladesh_rachin_field"), ("bangladesh_93h9p62kg4", "bangladesh_hossain_field")):
        if present(folder):
            for raw, name, _ in from_folders(data / folder):
                add(raw, label_for(name), source, None, name)
    # added 8 Dec 2026 (more Septoria from new places): Ghana CCMT, only the three raw tomato folders that were
    # downloaded (Septoria leaf spot, healthy, leaf curl); its "leaf blight" does not say early or late, so not used
    if present("ghana_ccmt_bwh3zbpkpv"):
        for raw, name, _ in from_folders(data / "ghana_ccmt_bwh3zbpkpv"):
            add(raw, label_for(name), "ghana_ccmt_field", None, name)
    # added 8 Dec 2026: Pirojpur (Bangladesh) tomato leaves. Mendeley gives one RAR file (saved as <id>.bin), which
    # Python cannot read, so it was unpacked once with macOS tar into unpacked/; folders the rules above do not trust
    # (blight leaf, fusarium wilt, shot hole, yellow leaf) are skipped. 62 pictures are filed by the authors under two
    # disease folders (22 both leaf curl and shot hole); such a picture is left out even when one folder is skipped
    pj = data / "bangladesh_pirojpur_74zvtzx9pr"
    if present(pj.name) and not any(pj.rglob("*.part")):
        folders_of = defaultdict(set)
        for raw, name, _ in from_folders(pj):
            if raw is not None:
                folders_of[hashlib.sha1(raw).hexdigest()].add(name)
        for raw, name, _ in from_folders(pj):
            if raw is not None and len(folders_of[hashlib.sha1(raw).hexdigest()]) > 1:
                skipped[("bangladesh_pirojpur_field", "filed under two diseases")] += 1
                continue
            add(raw, label_for(name), "bangladesh_pirojpur_field", None, name)
    # added 8 Dec 2026 (night): PlantCity, Charsadda (Pakistan) fields: only the original photos of test.zip
    # (fetch_plantcity_tomato.py); train.zip holds the artificial copies and is never used
    # Checked 8 Dec 2026: test.zip ALSO holds turned and mirrored copies (99 of 100 sampled Septoria photos had one),
    # so only the first photo of each group of turned/mirrored copies is kept (about 1,150 of 3,000)
    pc = data / "pakistan_plantcity_w8kh2xkspx"
    if present(pc.name) and (pc / "manifest.json").exists():
        kept_hashes = defaultdict(list)
        for raw, name, _ in from_folders(pc):
            if raw is not None and label_for(name) is not None:
                hs = turned_hashes(raw)
                if hs and any(bin(h ^ k).count("1") <= 3 for h in hs for k in kept_hashes[name]):
                    skipped[("pakistan_plantcity_field", "turned or mirrored copy")] += 1
                    continue
                if hs:
                    kept_hashes[name].append(hs[0])
            add(raw, label_for(name), "pakistan_plantcity_field", None, name)
    # added 8 Dec 2026 (night): TLID, Brazil greenhouse (Pellenz et al. 2025): single leaves cut out onto a grey
    # background, one zip per class; only healthy, leaf miner and bacterial spot were downloaded
    if present("brazil_tlid_kt64b2kh89"):
        for raw, name, _ in from_folders(data / "brazil_tlid_kt64b2kh89"):
            add(raw, label_for(name), "brazil_tlid_greenhouse", None, name)
    # added 8 Dec 2026 (night): Maharashtra farms, India (2020), 7-Zip unpacked once into unpacked/ with macOS tar;
    # a photo whose own file name has "+" (e.g. "ALT+Leafeating") shows two problems and is skipped
    if present("india_maharashtra_rv3kxfv47y"):
        for raw, name, path in from_folders(data / "india_maharashtra_rv3kxfv47y"):
            two = "+" in Path(path).name
            add(raw, None if two else label_for(name), "india_maharashtra_field", None,
                f"{name} (file name shows two problems)" if two else name)
    # added 9 Dec 2026: Tanzania net-house Tuta absoluta set (Rubanga et al. 2020, Zenodo 4305416, CC BY 4.0), fetched
    # by fetch_tanzania_tuta.py: tuta/ (label 2) -> leaf miner, healthy/ (label 1) -> healthy. The same plant was
    # photographed every day (and with two cameras, "PENT_"), so the split goes by plant, not by photo: all photos of
    # one plant land in the same part (train, val or test). IMG_ files carry no plant number and are split by photo.
    tz = data / "tanzania_tuta_zenodo4305416"
    if present(tz.name):
        for sub, lab in (("tuta", "tomato__leaf_miner"), ("healthy", "tomato__healthy")):
            for p in sorted((tz / sub).glob("*")) if (tz / sub).is_dir() else []:
                if p.suffix.lower() not in IMAGE_EXT:
                    continue
                m = re.search(r"BLK_(\d+)_\d+_PL(\d+)", p.name)
                group = f"{sub}_blk{m.group(1)}_pl{m.group(2)}" if m else p.name
                add(p.read_bytes(), lab, "tanzania_tuta_nethouse", hash_split(hashlib.sha1(group.encode()).hexdigest()), sub)
    if present("bangladesh_rnbsw72zb5") and not any((data / "bangladesh_rnbsw72zb5").glob("*.parts")):
        for raw, lab, note in from_bangladesh(data / "bangladesh_rnbsw72zb5"):
            add(raw, lab, "bangladesh_field_heldout", "test", note)
    web_labels = {"early_blight": "tomato__early_blight", "late_blight": "tomato__late_blight", "mosaic": "tomato__tomato_mosaic_virus"}
    for p in sorted(web.glob("*.jpg")):
        lab = next((v for k, v in web_labels.items() if k in p.name), None)
        add(p.read_bytes(), lab, "wikimedia_web", "test", p.name)

    # exact copies: one row per photo; conflicting labels -> drop; a photo in test is never also trained on
    by_sha = defaultdict(list)
    for r in rows:
        by_sha[r["sha1"]].append(r)
    order = {"test": 0, "val": 1, "train": 2}
    kept, conflicts, copies = [], 0, 0
    for sha, rs in by_sha.items():
        if len({r["label"] for r in rs}) > 1:
            conflicts += 1
            continue
        copies += len(rs) - 1
        kept.append(min(rs, key=lambda r: order[r["split"]]))

    # near copies: drop training/val photos that look almost the same as a test photo
    test_h = np.array([r["dhash"] for r in kept if r["split"] == "test"], dtype=np.uint64)
    near = 0
    final = []
    for r in kept:
        if r["split"] != "test" and len(test_h):
            x = np.bitwise_xor(test_h, np.uint64(r["dhash"]))
            bits = np.unpackbits(x.view(np.uint8).reshape(-1, 8), axis=1).sum(axis=1)
            if bits.min() <= 4:
                near += 1
                continue
        final.append(r)

    with (out / "index.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["sha1", "file", "label", "source", "split", "dhash"])
        w.writeheader()
        for r in sorted(final, key=lambda r: (r["source"], r["split"], r["label"], r["sha1"])):
            w.writerow({k: r[k] for k in w.fieldnames})

    print(f"photos read: {len(rows)}; exact copies removed: {copies}; conflicting labels dropped: {conflicts}; "
          f"near copies of test photos removed from training: {near}; kept: {len(final)}")
    for (source, note), n in sorted(skipped.items()):
        print(f"  skipped on purpose or unknown folder: {source} / {note!r}: {n}")
    for source, n in unreadable.items():
        print(f"  unreadable pictures: {source}: {n}")
    for source, n in sorted(excluded.items()):
        print(f"  left out by --exclude: {source}: {n}")
    table = Counter((r["source"], r["split"], r["label"]) for r in final)
    for source in sorted({r["source"] for r in final}):
        print(source)
        for split in ("train", "val", "test"):
            parts = {lab.replace("tomato__", ""): n for (s, sp, lab), n in table.items() if s == source and sp == split}
            if parts:
                print(f"  {split:5} {sum(parts.values()):5}  {dict(sorted(parts.items()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
