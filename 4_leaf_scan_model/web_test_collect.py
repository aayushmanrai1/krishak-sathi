"""Collect a fixed, rule-based set of about 100 online tomato leaf photos for testing (8 Dec 2026; leaf scan PROPOSED).

Source: Wikimedia Commons (free licences; many photos come from plant pathologists' collections, e.g. Bugwood.org or
Scot Nelson's public-domain Flickr set). The photos are chosen by RULES, not by looking at the model's answers:
  1. the same search phrases for every disease, results taken in Commons' own order;
  2. a file is kept only if its TITLE names the disease (or its germ) and tomato (or a tomato-only germ), is a photo
     (jpg/png/webp) and does not name fruit, stem, potato or a microscope view;
  3. at most PER_CLASS photos per disease; the label is what the title says (no relabelling by us).
Then web_test_copycheck (find_cross_set_copies-style BioCLIP + dHash) removes photos that are copies of training photos.

    cd 4_leaf_scan_model
    python3 -I web_test_collect.py ../5_data_and_sources/tomato/scan_test_web/test_100_photos_2026-12-08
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
API = "https://commons.wikimedia.org/w/api.php"
PER_CLASS = 12

# disease -> (search phrases, title must match this, title must ALSO match tomato unless the germ is tomato-only)
CLASSES = {
    "tomato__septoria_leaf_spot": (["septoria tomato leaf", "Septoria lycopersici"], r"septoria", True),
    "tomato__early_blight": (["early blight tomato leaf", "Alternaria solani tomato"], r"early blight|alternaria", False),
    "tomato__late_blight": (["late blight tomato leaf", "Phytophthora infestans tomato leaf"], r"late blight|phytophthora", False),
    "tomato__bacterial_spot": (["bacterial spot tomato leaf", "Xanthomonas tomato leaf"], r"bacterial (leaf )?spot|xanthomonas", False),
    "tomato__leaf_mold": (["tomato leaf mold", "Fulvia fulva", "Passalora fulva", "Cladosporium fulvum"], r"leaf mou?ld|fulvia|passalora|cladosporium fulvum", True),
    "tomato__target_spot": (["target spot tomato", "Corynespora cassiicola tomato"], r"target spot|corynespora", False),
    "tomato__tomato_yellow_leaf_curl_virus": (["tomato yellow leaf curl virus", "TYLCV tomato"], r"yellow leaf curl|tylcv", True),
    "tomato__tomato_mosaic_virus": (["tomato mosaic virus leaf", "ToMV tomato"], r"tomato mosaic|tomv\b", True),
    "tomato__spider_mites_two_spotted_spider_mite": (["spider mite tomato leaf", "Tetranychus tomato"], r"spider mite|tetranychus", False),
    "tomato__leaf_miner": (["Tuta absoluta tomato", "tomato leaf miner"], r"tuta absoluta|leaf ?miner|leafminer", False),
    "tomato__healthy": (["healthy tomato leaf", "Solanum lycopersicum leaf"], r"healthy|leaf|leaves", False),
}
TOMATO = r"tomato|lycopersic"
BAD = (r"fruit|stem|potato|tuber|micro|spore|conidi|culture|petri|\.pdf|\.djvu|\.svg|\.tif|diagram|chart|map|\bia\b|"
       r"epiderm|stomat|section|infrared|\d+x\b|skin|cell|histolog")
PHOTO = r"\.(jpe?g|png|webp)$"


def get(params):
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001 - rate limit or hiccup: wait longer each time
            time.sleep(5 * (attempt + 1))
    raise SystemExit(f"Commons did not answer: {url}")


def main() -> int:
    out = Path(sys.argv[1])
    (out / "photos").mkdir(parents=True, exist_ok=True)
    taken, rows = set(), []
    for label, (queries, must, tomato_only_germ) in CLASSES.items():
        chosen = []
        for q in queries:
            res = get({"action": "query", "list": "search", "srnamespace": 6, "srlimit": 100, "srsearch": q})
            time.sleep(2)
            for hit in res.get("query", {}).get("search", []):
                t = hit["title"]
                low = t.lower()
                if t in taken or len(chosen) >= PER_CLASS:
                    continue
                if not re.search(PHOTO, low) or re.search(BAD, low) or not re.search(must, low):
                    continue
                if not tomato_only_germ and not re.search(TOMATO, low):
                    continue
                if label == "tomato__healthy" and re.search(r"blight|spot|mou?ld|virus|mite|miner|disease|wilt|rot|curl|mosaic", low):
                    continue
                chosen.append(t)
                taken.add(t)
        for t in chosen:
            info = get({"action": "query", "titles": t, "prop": "imageinfo", "iiprop": "url|extmetadata|size",
                        "iiurlwidth": 640})
            time.sleep(1.5)
            page = next(iter(info["query"]["pages"].values()))
            ii = page["imageinfo"][0]
            meta = ii.get("extmetadata", {})
            def m(k):
                return re.sub(r"<[^>]+>", "", (meta.get(k) or {}).get("value", "")).strip()
            name = re.sub(r"[^A-Za-z0-9._-]", "_", t[5:])[:90]
            target = out / "photos" / f"{label.split('__')[1]}__{name}"
            target = target.with_suffix(".jpg") if target.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp") else target
            if not target.exists():
                with urllib.request.urlopen(urllib.request.Request(ii["thumburl"], headers={"User-Agent": UA}), timeout=60) as r:
                    target.write_bytes(r.read())
                time.sleep(1)
            rows.append({"label": label, "file": target.name, "title": t, "page": ii.get("descriptionurl"),
                         "licence": m("LicenseShortName"), "author": m("Artist")[:120], "credit": m("Credit")[:160]})
        print(f"{label}: {len(chosen)}", flush=True)
    with (out / "sources.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("total", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
