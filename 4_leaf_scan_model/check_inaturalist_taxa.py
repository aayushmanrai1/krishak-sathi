"""Check that every downloaded iNaturalist photo really shows the crop of its folder (3 Dec 2026, Proposed feature).

    python3 -I check_inaturalist_taxa.py ../5_data_and_sources/crop_check/inaturalist/credits.csv [--refresh]

Why: searching iNaturalist by plant name also returns related plants. "Brassica oleracea" and "Brassica rapa" both
returned the same 148 observations of Brassica napus (rapeseed), and "Cucurbita" returned 7 bottle gourds.

What it does, in plain words:
- Asks the iNaturalist API (200 observations per request, at most one request per second) for the plant name each
  observation has today.
- Writes two columns into credits.csv: `observation_taxon` (that name) and `excluded` (empty if the photo is used, else
  the reason). A photo is kept only if its plant is the searched plant itself or a variety of it (for example
  "Brassica oleracea var. capitata" under "Brassica oleracea", any "Cucurbita ..." under "Cucurbita"), and its photo
  is not also listed under another crop. Excluded photos stay on disk; crop_check_all_crops.py skips them.
- Newer names for the same plant count as that plant (SAME_PLANT below: radish, chayote, kiwi).
- If credits.csv already has the names, they are reused without asking iNaturalist again; add --refresh to ask.
"""
import csv
import json
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

UA = {"User-Agent": "leaf-scan-test/0.1 (educational test)"}
# newer names iNaturalist uses for the SAME plant (checked 3 Dec 2026): these are not wrong plants
SAME_PLANT = {
    "Raphanus sativus": ["Raphanus raphanistrum sativus"],
    "Sechium edule": ["Sicyos edulis"],
    "Actinidia deliciosa": ["Actinidia chinensis deliciosa"],
}


def is_plant(name: str, taxon: str) -> bool:
    """True if `name` is the searched plant, a newer name for it, or a variety of either."""
    return any(name == n or name.startswith(n + " ") for n in [taxon] + SAME_PLANT.get(taxon, []))


def main() -> None:
    path = Path(sys.argv[1])
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    ids = sorted({r["observation"].rsplit("/", 1)[1] for r in rows})
    taxon = {}
    if "--refresh" not in sys.argv and all(r.get("observation_taxon") for r in rows):
        # names already fetched: only recompute which photos to exclude (no requests)
        taxon = {r["observation"].rsplit("/", 1)[1]: r["observation_taxon"] for r in rows}
        ids = []
    for i in range(0, len(ids), 200):
        url = "https://api.inaturalist.org/v1/observations?per_page=200&id=" + ",".join(ids[i:i + 200])
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            for o in json.loads(r.read())["results"]:
                taxon[str(o["id"])] = (o.get("taxon") or {}).get("name") or ""
        time.sleep(1.1)
    crops_of_photo = defaultdict(set)  # only among photos of the right plant
    for r in rows:
        if is_plant(taxon.get(r["observation"].rsplit("/", 1)[1], ""), r["taxon"]):
            crops_of_photo[r["photo_id"]].add(r["crop"])
    count = defaultdict(int)
    for r in rows:
        t = taxon.get(r["observation"].rsplit("/", 1)[1], "")
        r["observation_taxon"] = t
        if not t:
            r["excluded"] = "observation not found any more"
        elif not is_plant(t, r["taxon"]):
            r["excluded"] = f"plant is {t}, not {r['taxon']}"
        elif len(crops_of_photo[r["photo_id"]]) > 1:
            r["excluded"] = "same photo also listed under " + ", ".join(sorted(crops_of_photo[r["photo_id"]] - {r["crop"]}))
        else:
            r["excluded"] = ""
        if r["excluded"]:
            count[(r["crop"], r["excluded"])] += 1
    fields = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    for (crop, why), n in sorted(count.items(), key=lambda kv: -kv[1]):
        print(f"{n:5}  {crop:16} {why}")
    print(f"kept {sum(1 for r in rows if not r['excluded'])} of {len(rows)}")


if __name__ == "__main__":
    main()
