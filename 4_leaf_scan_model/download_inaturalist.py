"""Download free-licence plant photos from iNaturalist for the crop check (Proposed feature, 3 Dec 2026).

    python3 -I download_inaturalist.py ../5_data_and_sources/crop_check/inaturalist --per-crop 300

What it does, in plain words:
- For each crop below, asks the iNaturalist API (https://api.inaturalist.org/v1/observations) for observations of that
  plant that have photos, newest first, at most one request per second (iNaturalist asks for that).
- Takes at most ONE photo per observation (so the same plant is not counted twice), and only if that photo's own
  licence is CC0, CC BY or CC BY-SA. Photos under "no rights" or non-commercial licences are skipped.
- Saves the 500-pixel "medium" size as OUT/<crop>/<photo id>.jpg and writes OUT/credits.csv with the photographer's
  attribution, licence, observation link and place text for every photo (CC BY needs credit in the report).
Uses a plain, generic User-Agent; no account or key. Safe to run again: photos already saved are skipped.
Since 3 Dec 2026 it keeps only observations whose plant is the searched plant or a variety of it. The first download
(3 Dec) was made before that fix; check_inaturalist_taxa.py marks its wrong photos in credits.csv instead.
"""
import argparse
import csv
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from check_inaturalist_taxa import is_plant

UA = {"User-Agent": "leaf-scan-test/0.1 (educational test)"}
FREE = {"cc0", "cc-by", "cc-by-sa"}
CROPS = {
    "tomato": "Solanum lycopersicum", "chilli": "Capsicum annuum", "potato": "Solanum tuberosum",
    "beans": "Phaseolus vulgaris", "brinjal": "Solanum melongena", "maize": "Zea mays",
    "cabbage_family": "Brassica oleracea", "mustard": "Brassica juncea", "turnip_rapa": "Brassica rapa",
    "tea": "Camellia sinensis", "coffee": "Coffea arabica", "cucumber": "Cucumis sativus", "pumpkin": "Cucurbita",
    "okra": "Abelmoschus esculentus", "rice": "Oryza sativa", "radish": "Raphanus sativus", "pea": "Pisum sativum",
    "ginger": "Zingiber officinale", "large_cardamom": "Amomum subulatum", "iskus_chayote": "Sechium edule",
    "taro": "Colocasia esculenta", "citrus_mandarin": "Citrus reticulata", "bitter_gourd": "Momordica charantia",
    "bottle_gourd": "Lagenaria siceraria", "kiwi": "Actinidia deliciosa", "broom_grass": "Thysanolaena latifolia",
}


def api(params: dict) -> dict:
    url = "https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.loads(r.read())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--per-crop", type=int, default=300)
    args = ap.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    credits_file = out / "credits.csv"
    rows = []
    for crop, taxon in CROPS.items():
        picked, page = [], 1
        while len(picked) < args.per_crop:
            d = api({"taxon_name": taxon, "photo_license": ",".join(sorted(FREE)), "photos": "true",
                     "per_page": 200, "page": page, "order_by": "id", "order": "desc"})
            time.sleep(1.1)
            for o in d["results"]:
                # the name search also returns related plants (Brassica napus under both B. oleracea and B. rapa,
                # found 3 Dec 2026): keep only the plant itself or a variety of it
                name = (o.get("taxon") or {}).get("name") or ""
                if not is_plant(name, taxon):
                    continue
                ph = next((p for p in o.get("photos", []) if (p.get("license_code") or "") in FREE), None)
                if ph and len(picked) < args.per_crop:
                    picked.append({"crop": crop, "taxon": taxon, "photo_id": ph["id"], "licence": ph["license_code"],
                                   "attribution": ph.get("attribution", ""), "observation": f"https://www.inaturalist.org/observations/{o['id']}",
                                   "place": o.get("place_guess") or "", "observed_on": o.get("observed_on") or "",
                                   "url": ph["url"].replace("/square.", "/medium."), "file": f"{crop}/{ph['id']}.jpg"})
            if page * 200 >= d["total_results"] or not d["results"]:
                break
            page += 1
        print(f"{crop:16} {taxon:24} {len(picked)} photos", flush=True)
        rows += picked

    def fetch(r):
        f = out / r["file"]
        if f.is_file() and f.stat().st_size > 0:
            return "already there"
        f.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(r["url"], headers=UA), timeout=60) as resp:
                    data = resp.read()
                if data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n":
                    f.write_bytes(data)
                    return "ok"
                return "not a picture"
            except OSError:
                time.sleep(2 * (attempt + 1))
        return "FAILED"

    results = {}
    with ThreadPoolExecutor(4) as ex:
        for r, res in zip(rows, ex.map(fetch, rows)):
            r["download"] = res
            results[res] = results.get(res, 0) + 1
    with credits_file.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["crop", "taxon", "file", "licence", "attribution", "observation", "place", "observed_on", "photo_id", "url", "download"])
        w.writeheader()
        w.writerows(rows)
    print("done:", results, f"{sum(p.stat().st_size for p in out.rglob('*.jpg')) / 1e6:.0f} MB", flush=True)


if __name__ == "__main__":
    main()
