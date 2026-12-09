"""A larger Tuta absoluta TEST set from iNaturalist (9 Dec 2026; leaf scan is a PROPOSED feature).

To measure a model retrained with more Tuta photos on Tuta leaf mines it never trained on. Rules (fixed before any
scoring): iNaturalist observations of Tuta absoluta (taxon 332007) annotated "Evidence of Presence: Leafmine", with a
Creative Commons photo licence, newest first, one photo per observation; observations already used in the 85-photo
test or the 20-problem test are skipped; up to CANDIDATES photos. A leaf check by eye follows (a tomato leaf with the
mine visible); none of these photos is ever used for training.

    cd 4_leaf_scan_model
    python3 -I web_test_collect_tuta.py ../5_data_and_sources/tomato/scan_test_web/test_tuta_2026-12-09
"""
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "leaf-scan-test/0.1 (educational test)"
CANDIDATES = 45
LICENCES = "cc0,cc-by,cc-by-nc,cc-by-sa,cc-by-nc-sa,cc-by-nd,cc-by-nc-nd"
WEB = Path(__file__).resolve().parent.parent / "5_data_and_sources/tomato/scan_test_web"


def get(params):
    url = "https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=180) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            time.sleep(5 * (attempt + 1))
    raise SystemExit("iNaturalist did not answer")


def main() -> int:
    out = Path(sys.argv[1])
    (out / "photos").mkdir(parents=True, exist_ok=True)
    used = set()
    for f in (WEB / "test_100_photos_2026-12-08/sources.csv", WEB / "test_ilam_jhapa_20_problems_2026-12-09/sources.csv",
              WEB / "test_ilam_jhapa_20_problems_2026-12-09/sources_first_try_leafcurl_tuta.csv"):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            m = re.search(r"observations/(\d+)", r.get("page", ""))
            if m:
                used.add(m.group(1))
    rows, page = [], 1
    while len(rows) < CANDIDATES and page <= 6:
        d = get({"taxon_id": 332007, "photos": "true", "per_page": 30, "page": page, "order_by": "id", "order": "desc",
                 "photo_license": LICENCES, "term_id": 22, "term_value_id": 32})
        time.sleep(1.5)
        res = d.get("results", [])
        if not res:
            break
        for o in res:
            oid = str(o["id"])
            ph = next((p for p in o.get("photos", []) if p.get("license_code")), None)
            if oid in used or ph is None or len(rows) >= CANDIDATES:
                continue
            target = out / "photos" / f"leaf_miner__inat_{oid}.jpg"
            if not target.exists():
                try:
                    with urllib.request.urlopen(urllib.request.Request(ph["url"].replace("square", "medium"),
                                                                       headers={"User-Agent": UA}), timeout=60) as r:
                        target.write_bytes(r.read())
                except Exception:  # noqa: BLE001
                    continue
                time.sleep(1)
            used.add(oid)
            rows.append({"label": "tomato__leaf_miner", "file": target.name, "title": f"iNaturalist observation {oid}",
                         "page": f"https://www.inaturalist.org/observations/{oid}", "licence": ph["license_code"],
                         "author": ph.get("attribution", "")[:120], "credit": "",
                         "label_source": f"inat {o.get('quality_grade')} leafmine", "place": (o.get("place_guess") or "")[:60]})
        page += 1
    with (out / "sources.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("candidates", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
