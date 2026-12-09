"""Download a Mendeley Data set that is stored as one file per photo in folders (the folder name is the label).

Status: Implemented (3 Dec 2026), used for the two Bangladesh tomato sets. Leaf scan is a PROPOSED feature.

    python3 -I download_mendeley_set.py jttrv2w27r 2 ../5_data_and_sources/tomato/scan_datasets/bangladesh_jttrv2w27r
    python3 -I download_mendeley_set.py 93h9p62kg4 1 ../5_data_and_sources/tomato/scan_datasets/bangladesh_93h9p62kg4

What it does, in plain words:
- Asks Mendeley's public API for the folders of that version, then for the files in each folder.
- Prints how many files and MB each folder has. With --list-only it stops there (use this to tell the student the size
  before downloading anything).
- Saves each photo as OUT/<folder>/<Mendeley file id>.jpg (the file id, because some original names repeat), 32 at a
  time, and keeps a file ONLY if its SHA-256 matches the one Mendeley lists. Safe to run again: good files are skipped.
- Writes OUT/manifest.json: original file name, folder, size, SHA-256 and saved name for every file.
- Added 3 Dec 2026 (crop check): --only TEXT keeps files whose folder or name contains TEXT (e.g. one zip of a set);
  --sample N keeps N photos picked at random (fixed seed, spread evenly over the folders), so a large set that is stored
  one file per photo can be sampled without downloading all of it.
Uses a plain, generic User-Agent; no account or key is needed.
"""
import argparse
import hashlib
import json
import random
import re
import time
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

UA = "leaf-scan-test/0.1 (educational test)"


def get_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def list_files(dataset: str, version: str) -> list[dict]:
    base = f"https://data.mendeley.com/public-api/datasets/{dataset}"
    folders = get_json(f"{base}/folders/{version}")
    by_id = {f["id"]: f for f in folders}

    def path(fid):
        parts = []
        while fid in by_id:
            parts.append(by_id[fid]["name"])
            fid = by_id[fid].get("parent_id")
        return "/".join(reversed(parts))

    rows = []
    for fid in ["root"] + list(by_id):
        start = 0
        while True:
            q = urllib.parse.urlencode({"folder_id": fid, "version": version, "$start": start, "$limit": 1000})
            files = get_json(f"{base}/files?{q}")
            for f in files:
                cd = f.get("content_details") or {}
                rows.append({"folder": "" if fid == "root" else path(fid), "name": f["filename"], "size": cd.get("size"),
                             "sha256": cd.get("sha256_hash"), "url": cd.get("download_url"), "id": f["id"]})
            if len(files) < 1000:
                break
            start += 1000
    return rows


def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9 _.-]", "_", s).strip(" .") or "_"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("version")
    ap.add_argument("out")
    ap.add_argument("--list-only", action="store_true")
    ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--only", default=None, help="keep files whose folder or name contains this text")
    ap.add_argument("--sample", type=int, default=None, help="keep only this many photos, spread over the folders")
    args = ap.parse_args()
    out = Path(args.out).resolve()

    rows = list_files(args.dataset, args.version)
    if args.only:
        rows = [r for r in rows if args.only.lower() in (r["folder"] + "/" + r["name"]).lower()]
    if args.sample is not None:
        by_folder: dict[str, list] = {}
        for r in sorted(rows, key=lambda r: r["id"]):
            by_folder.setdefault(r["folder"], []).append(r)
        rng = random.Random(0)
        for v in by_folder.values():
            rng.shuffle(v)
        picked, i = [], 0
        while len(picked) < args.sample and any(i < len(v) for v in by_folder.values()):
            picked += [v[i] for v in by_folder.values() if i < len(v)][: args.sample - len(picked)]
            i += 1
        rows = picked
    count, size = Counter(), Counter()
    for r in rows:
        count[r["folder"]] += 1
        size[r["folder"]] += r["size"] or 0
    for k in sorted(count):
        print(f"{count[k]:5d} files {size[k] / 1e6:8.1f} MB  {k or '(top)'}")
    print(f"TOTAL {len(rows)} files {sum(size.values()) / 1e6:.1f} MB")
    if args.list_only:
        return

    def target(r):
        folder = "/".join(safe(p) for p in r["folder"].split("/") if p)
        # 8 Dec 2026: a zip keeps .zip (prepare_tomato_data.py reads zips by their name); other kinds stay .bin
        name = r["name"].lower()
        ext = ".jpg" if name.endswith((".jpg", ".jpeg")) else ".zip" if name.endswith(".zip") else ".bin"
        t = (out / folder / (safe(r["id"]) + ext)).resolve()
        if not str(t).startswith(str(out) + "/"):
            raise SystemExit(f"refusing a path outside the output folder: {t}")
        return t

    def one(r):
        t = target(r)
        if t.is_file() and hashlib.sha256(t.read_bytes()).hexdigest() == r["sha256"]:
            return "already there"
        t.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(6):
            try:
                req = urllib.request.Request(r["url"], headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=180) as resp:
                    data = resp.read()
                if hashlib.sha256(data).hexdigest() == r["sha256"]:
                    tmp = t.with_suffix(".part")
                    tmp.write_bytes(data)
                    tmp.rename(t)
                    return "ok"
            except OSError:
                pass
            time.sleep(3 * (attempt + 1))
        return "FAILED"

    result, t0 = Counter(), time.time()
    with ThreadPoolExecutor(args.workers) as ex:
        futures = [ex.submit(one, r) for r in rows]
        for i, f in enumerate(as_completed(futures), 1):
            result[f.result()] += 1
            if i % 200 == 0 or i == len(rows):
                print(f"{i}/{len(rows)} {dict(result)} {time.time() - t0:.0f} s", flush=True)
    manifest = [{**{k: r[k] for k in ("folder", "name", "size", "sha256", "id")}, "saved_as": str(target(r).relative_to(out))}
                for r in rows]
    (out / "manifest.json").write_text(json.dumps(manifest, indent=0), encoding="utf-8")
    print("done:", dict(result))


if __name__ == "__main__":
    main()
