"""Top up the "20 problems" test from Wikimedia Commons (9 Dec 2026; leaf scan is a PROPOSED feature).

For problems with too few usable iNaturalist photos. Rules (fixed before scoring): Commons file search with the
queries below; the file title must say tomato (or lycopersicum) and must not be a file already used in the 85-photo
test; the licence comes from Commons' own metadata (all Commons files are free; it is recorded); up to NEED files per
problem; a 640 px copy is downloaded. The leaf check by eye and the copy check come afterwards, as for iNaturalist.

    cd 4_leaf_scan_model
    python3 -I web_test_collect_ilam20_commons.py ../5_data_and_sources/tomato/scan_test_web/test_ilam_jhapa_20_problems_2026-12-09
"""
import csv
import hashlib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from web_test_collect_ilam20 import OLD_TEST, PROBLEMS, UA  # noqa: E402

NEED = 8
QUERIES = {
    "bacterial_wilt": ["tomato bacterial wilt", "Ralstonia solanacearum tomato"],
    "fusarium_wilt": ["Fusarium wilt tomato", "Fusarium oxysporum lycopersici"],
    "rhizoctonia_stem_rot": ["Rhizoctonia tomato"],
    "early_blight": ["Alternaria solani tomato", "tomato early blight"],
    "mosaic_virus": ["tomato mosaic virus", "Tomato mosaic"],
    "bacterial_spot": ["Xanthomonas tomato", "tomato bacterial spot"],
    "bacterial_speck": ["Pseudomonas syringae tomato", "tomato bacterial speck"],
    "whitefly": ["whitefly tomato", "Bemisia tabaci tomato"],
    "root_knot_nematode": ["root knot nematode tomato", "Meloidogyne tomato"],
    "leaf_curl_virus": ["tomato yellow leaf curl", "tomato leaf curl virus"],   # added 9 Dec: no new iNaturalist photo
}
TOMATO = re.compile(r"tomat|lycopersic", re.I)
API = "https://commons.wikimedia.org/w/api.php?"


def api(params):
    params = {**params, "format": "json"}
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + urllib.parse.urlencode(params),
                                                               headers={"User-Agent": UA}), timeout=60) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            time.sleep(5 * (attempt + 1))
    raise SystemExit("Commons did not answer")


def main() -> int:
    out = Path(sys.argv[1])
    src = out / "sources.csv"
    rows = list(csv.DictReader(open(src, encoding="utf-8")))
    fields = list(rows[0])
    old_titles = {r["title"] for r in csv.DictReader(open(OLD_TEST, encoding="utf-8")) if r.get("title")}
    used = {r["page"] for r in rows}
    for key, queries in QUERIES.items():
        what, label, _, source = PROBLEMS[key]
        titles = []
        for q in queries:
            d = api({"action": "query", "list": "search", "srnamespace": 6, "srsearch": q, "srlimit": 30})
            time.sleep(1)
            titles += [h["title"] for h in d.get("query", {}).get("search", [])]
        titles = [t for t in dict.fromkeys(titles) if TOMATO.search(t) and t not in old_titles
                  and t.lower().rsplit(".", 1)[-1] in ("jpg", "jpeg", "png")]
        added = 0
        for t in titles:
            if added >= NEED:
                break
            page = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_"))
            if page in used:
                continue
            info = api({"action": "query", "titles": t, "prop": "imageinfo", "iiprop": "url|extmetadata",
                        "iiurlwidth": 640})
            time.sleep(1)
            ii = next(iter(info["query"]["pages"].values())).get("imageinfo", [{}])[0]
            meta = ii.get("extmetadata", {})
            lic = meta.get("LicenseShortName", {}).get("value", "")
            author = re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", ""))[:120]
            url = ii.get("thumburl") or ii.get("url")
            if not url or not lic:
                continue
            target = out / "photos" / f"{key}__commons_{hashlib.sha1(t.encode()).hexdigest()[:10]}.jpg"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                    target.write_bytes(r.read())
            except Exception:  # noqa: BLE001
                continue
            time.sleep(1)
            used.add(page)
            rows.append({"problem": key, "what": what, "right_label": label, "file": target.name, "page": page,
                         "licence": lic, "author": author, "label_source": "commons title", "why_listed": source})
            added += 1
        print(f"{key}: {added} from Commons ({len(titles)} titles matched)", flush=True)
        with src.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
