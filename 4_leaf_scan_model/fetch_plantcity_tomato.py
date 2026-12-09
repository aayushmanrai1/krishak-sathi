"""Download only the tomato photos of PlantCity's test.zip (8 Dec 2026; leaf scan is a PROPOSED feature).

PlantCity (Khan et al. 2025, Mendeley w8kh2xkspx, CC BY 4.0) has two zips: test.zip holds 10,667 photos, exactly the
number of ORIGINAL photos given in the paper, and train.zip 41,606 more (the paper's "after augmentation" total
minus the originals), so train.zip is treated as artificial copies and never used. Only tomato folders of test.zip are
fetched, with HTTP range requests (remote_zip.py); zipfile checks each photo's CRC while reading. The whole zip's
SHA-256 cannot be checked this way, so the manifest stores each photo's own SHA-256 and CRC instead.

    cd 4_leaf_scan_model
    python3 -I fetch_plantcity_tomato.py ../5_data_and_sources/tomato/scan_datasets/pakistan_plantcity_w8kh2xkspx
"""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from download_mendeley_set import list_files  # noqa: E402
from remote_zip import RemoteFile  # noqa: E402


def safe(part: str) -> str:
    return re.sub(r"[^A-Za-z0-9 ._()+-]", "_", part).strip(" .") or "_"


def main() -> int:
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows = [r for r in list_files("w8kh2xkspx", "4") if r["name"] == "test.zip"]
    r = rows[0]
    remote = RemoteFile(r["url"], r["size"], block=8 << 20)
    z = zipfile.ZipFile(remote)
    tom = sorted((i for i in z.infolist() if not i.is_dir() and "omato" in i.filename), key=lambda i: i.header_offset)
    print(f"tomato photos in test.zip: {len(tom)}, {sum(i.compress_size for i in tom) / 1e6:.1f} MB", flush=True)
    manifest = []
    for n, info in enumerate(tom):
        parts = [safe(p) for p in info.filename.split("/") if p]
        target = (out / Path(*parts)).resolve()
        if not str(target).startswith(str(out) + "/"):
            raise SystemExit(f"refusing a path outside the output folder: {info.filename}")
        if not target.exists() or target.stat().st_size != info.file_size:
            data = z.read(info)  # raises if the CRC does not match
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        else:
            data = target.read_bytes()
        manifest.append({"name": info.filename, "size": info.file_size, "crc32": f"{info.CRC:08x}",
                         "sha256": hashlib.sha256(data).hexdigest(), "saved_as": str(target.relative_to(out))})
        if n % 300 == 0:
            print(f"{n}/{len(tom)} (requests so far: {remote.requests})", flush=True)
    (out / "manifest.json").write_text(json.dumps({"source": "https://doi.org/10.17632/w8kh2xkspx (version 4), test.zip",
                                                   "zip_size": r["size"], "zip_sha256_listed": r.get("sha256"),
                                                   "files": manifest}, indent=1), encoding="utf-8")
    print(f"done: {len(manifest)} photos, requests: {remote.requests}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
