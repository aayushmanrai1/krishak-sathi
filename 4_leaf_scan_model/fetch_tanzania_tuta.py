"""Fetch the Tuta absoluta photos of the Tanzania net-house set (9 Dec 2026; leaf scan is a PROPOSED feature).

Rubanga, D. P., Mkonyi, L., Richard, M., Zekeya, N., Loyani, L. K., Shimada, S., Machuve, D., & Maiseli, B. (2020).
A Deep Learning Dataset for Tomato Pest Leafminer TUTA ABSOLUTA [Data set]. Zenodo. https://doi.org/10.5281/zenodo.4305416
Licence CC BY 4.0. Net-house plots in Arusha, Tanzania (Aug 2018 - May 2019); larvae put on young plants two days
after transplanting, photos taken daily for two weeks.

The photos labelled 2 ("affected by T. absoluta") in file_labels.csv are fetched into tuta/, out of the zips with HTTP
range requests (remote_zip.py), so the 2.3 GB of zips are not downloaded whole. With the second argument "healthy" the
photos labelled 1 go into healthy/ (manifest_healthy.csv). First thought (9 Dec): leave "healthy" out because one
sample had dry leaf tips; a sample of 24 then looked clean, and the same net-house background under two labels keeps
the model from learning "this soil and drip line = leaf miner", so they are used.
A label is per plant, not per photo: the first days after the larvae were put on show no mines yet. The date each
photo was taken (EXIF) is saved in manifest.csv so that the early days can be left out (see the dataset README).

    cd 4_leaf_scan_model
    python3 -I fetch_tanzania_tuta.py ../5_data_and_sources/tomato/scan_datasets/tanzania_tuta_zenodo4305416
"""
import csv
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from remote_zip import RemoteFile  # noqa: E402

UA = "leaf-scan-test/0.1 (educational test)"
RECORD = "https://zenodo.org/api/records/4305416"


def exif_date(raw: bytes) -> str:
    try:
        from PIL import Image
        ex = Image.open(io.BytesIO(raw)).getexif()
        v = ex.get_ifd(0x8769).get(36867) or ex.get(306) or ""   # DateTimeOriginal, else DateTime
        return str(v)
    except Exception:  # noqa: BLE001
        return ""


def main() -> int:
    out = Path(sys.argv[1])
    healthy = len(sys.argv) > 2 and sys.argv[2] == "healthy"
    want, sub, man = ("1", "healthy", "manifest_healthy.csv") if healthy else ("2", "tuta", "manifest.csv")
    (out / sub).mkdir(parents=True, exist_ok=True)
    rec = json.loads(urllib.request.urlopen(urllib.request.Request(RECORD, headers={"User-Agent": UA}), timeout=60).read())
    files = {f["key"]: f for f in rec["files"]}
    lab_url = files["file_labels.csv"]["links"]["self"]
    lab_raw = urllib.request.urlopen(urllib.request.Request(lab_url, headers={"User-Agent": UA}), timeout=60).read()
    (out / "file_labels.csv").write_bytes(lab_raw)
    labels = {r["FileName"].strip(): r["Label"].strip()
              for r in csv.DictReader(io.StringIO(lab_raw.decode("utf-8-sig")))}
    manifest = []
    for key in ("dataset_1_NH.zip", "dataset_2.zip", "dataset_1_H.zip"):
        f = files[key]
        z = zipfile.ZipFile(RemoteFile(f["links"]["self"], f["size"]))
        nth = 0
        for name in z.namelist():
            base = name.rsplit("/", 1)[-1]
            if "__MACOSX" in name or labels.get(base) != want:
                continue
            target = out / sub / f"{key[:-4]}__{base}"
            nth += 1
            # healthy: every 3rd photo only (Zenodo sent about 20 photos a minute on 9 Dec 2026; a third of the 2,336
            # healthy photos is plenty as the "same background, no Tuta" counterpart). Photos already fetched are kept.
            if healthy and nth % 3 != 1 and not target.exists():
                continue
            if not target.exists():
                target.write_bytes(z.read(name))
            manifest.append({"file": target.name, "zip": key, "name_in_zip": name, "label_in_csv": want,
                             "taken": exif_date(target.read_bytes())})
        print(key, "done,", len(manifest), "photos so far", flush=True)
    with (out / man).open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(manifest[0]))
        w.writeheader()
        w.writerows(manifest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
