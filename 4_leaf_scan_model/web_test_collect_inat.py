"""Top up the online test set from iNaturalist (8 Dec 2026; leaf scan is a PROPOSED feature). Run after web_test_collect.py.

Rules (no looking at the model's answers):
  - observations of the disease's germ (or pest) with a Creative Commons photo licence (test use only, never trained on;
    the licence and observer are recorded in sources.csv);
  - the observation's own text (description, tags, observation fields, place) must say tomato (or Solanum
    lycopersicum); for "healthy", observations of Solanum lycopersicum marked "no evidence of flowering";
  - research-grade observations first, then "needs ID"; oldest first; one photo per observation;
  - each disease is topped up to PER_CLASS photos in total (Commons + iNaturalist), not counting photos listed in
    excluded.txt (photos that failed the leaf check by eye; the reasons are in excluded_reasons.csv);
  - germs that live only on tomato (TOMATO_ONLY) need no tomato mention; for the leaf miner, observations
    annotated "Evidence of Presence: Leafmine" come first (third pass, 8 Dec 2026).
The label source is written to sources.csv ("inat research", "inat needs_id"), so results can be split by how sure
the label is.

    cd 4_leaf_scan_model
    python3 -I web_test_collect_inat.py ../5_data_and_sources/tomato/scan_test_web/test_100_photos_2026-12-08 [PER_CLASS]
"""
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

UA = "leaf-scan-test/0.1 (educational test)"
PER_CLASS = int(sys.argv[2]) if len(sys.argv) > 2 else 12   # photos that pass the leaf check, per disease
# germs that live only on tomato: the observation need not say "tomato" (second pass, 8 Dec 2026)
TOMATO_ONLY = {"tomato__septoria_leaf_spot", "tomato__leaf_mold", "tomato__tomato_yellow_leaf_curl_virus",
               "tomato__tomato_mosaic_virus"}
TAXA = {  # iNaturalist taxon ids, looked up 8 Dec 2026
    "tomato__septoria_leaf_spot": [360230],
    "tomato__early_blight": [360210],
    "tomato__late_blight": [53860],
    "tomato__leaf_mold": [1587947],
    "tomato__target_spot": [350500],
    "tomato__tomato_yellow_leaf_curl_virus": [1555030],
    "tomato__tomato_mosaic_virus": [1554970],
    "tomato__bacterial_spot": [1025191, 132056],
    "tomato__spider_mites_two_spotted_spider_mite": [203333],
    "tomato__leaf_miner": [332007],
}
TOMATO = re.compile(r"tomato|lycopersic|tomate|pomodoro|помидор|томат", re.I)
LICENCES = "cc0,cc-by,cc-by-nc,cc-by-sa,cc-by-nc-sa,cc-by-nd,cc-by-nc-nd"


def get(params):
    url = "https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode(params)
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            time.sleep(5 * (attempt + 1))
    raise SystemExit(f"iNaturalist did not answer: {url}")


def says_tomato(o) -> bool:
    txt = " ".join([o.get("description") or "", " ".join(o.get("tags") or []), o.get("place_guess") or "",
                    " ".join(str(v.get("value", "")) for v in o.get("ofvs", []))])
    return bool(TOMATO.search(txt))


def main() -> int:
    out = Path(sys.argv[1])
    src = out / "sources.csv"
    rows = list(csv.DictReader(open(src, encoding="utf-8")))
    excluded = set()
    if (out / "excluded.txt").exists():   # photos that failed the leaf check (excluded_reasons.csv)
        excluded = {x.strip() for x in (out / "excluded.txt").read_text().splitlines() if x.strip()}
    have = Counter(r["label"] for r in rows if r["file"] not in excluded)
    known = {r["file"] for r in rows}
    for r in rows:
        r.setdefault("label_source", "commons title")
    for label in list(TAXA) + ["tomato__healthy"]:
        need = PER_CLASS - have[label]
        if need <= 0:
            continue
        cands = []
        if label == "tomato__healthy":
            for grade in ("research", "needs_id"):
                d = get({"taxon_id": 51737, "photos": "true", "per_page": 200, "order_by": "id", "order": "asc",
                         "quality_grade": grade, "photo_license": LICENCES, "term_id": 12, "term_value_id": 21})
                time.sleep(1.5)
                cands += [(o, f"inat {grade}") for o in d.get("results", [])]
        else:
            if label == "tomato__leaf_miner":   # leaf mines, not moths
                d = get({"taxon_id": TAXA[label][0], "photos": "true", "per_page": 200, "order_by": "id", "order": "asc",
                         "photo_license": LICENCES, "term_id": 22, "term_value_id": 32})
                time.sleep(1.5)
                cands += [(o, f"inat {o.get('quality_grade')} leafmine") for o in d.get("results", [])]
            for tid in TAXA[label]:
                for grade in ("research", "needs_id"):
                    d = get({"taxon_id": tid, "photos": "true", "per_page": 200, "order_by": "id", "order": "asc",
                             "quality_grade": grade, "photo_license": LICENCES})
                    time.sleep(1.5)
                    cands += [(o, f"inat {grade}") for o in d.get("results", [])
                              if label in TOMATO_ONLY or says_tomato(o)]
        added = 0
        for o, grade in cands:
            if added >= need:
                break
            ph = next((p for p in o.get("photos", []) if p.get("license_code")), None)
            if ph is None:
                continue
            url = ph["url"].replace("square", "medium")
            target = out / "photos" / f"{label.split('__')[1]}__inat_{o['id']}.jpg"
            if target.name in known:
                continue
            if not target.exists():
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                        target.write_bytes(r.read())
                except Exception:  # noqa: BLE001
                    continue
                time.sleep(1)
            rows.append({"label": label, "file": target.name, "title": f"iNaturalist observation {o['id']}",
                         "page": f"https://www.inaturalist.org/observations/{o['id']}", "licence": ph["license_code"],
                         "author": ph.get("attribution", "")[:120], "credit": "", "label_source": grade})
            added += 1
        print(f"{label}: had {have[label]} + iNaturalist {added}", flush=True)
    with src.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["label", "file", "title", "page", "licence", "author", "credit", "label_source"])
        w.writeheader()
        w.writerows(rows)
    print("total", len(rows), dict(Counter(r["label"] for r in rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
