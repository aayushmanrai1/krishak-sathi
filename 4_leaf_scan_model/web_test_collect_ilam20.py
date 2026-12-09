"""Online test of 20 tomato problems listed for Koshi Province / Nepal (9 Dec 2026; leaf scan is a PROPOSED feature).

Why: the student asked how the scan does on 20 problems "mainly seen in Ilam and Jhapa". No survey for Ilam or Jhapa
alone was found, so the list comes from the Koshi Province agriculture diary 2083 (Ilam and Jhapa are in Koshi
Province; printed pages 210-217) plus Nepal studies for the rest (the source of each row is in PROBLEMS below and in
the folder's README). The model knows only 11 labels; for the other problems it cannot be right, so what is measured
there is what it says instead and how often it wrongly sounds "fairly sure".

Rules (fixed before looking at any answer of the model):
  - iNaturalist observations of the germ or pest with a Creative Commons photo licence (test use only, never trained
    on; licence and observer recorded in sources.csv); one photo per observation; research grade first, then needs ID;
    newest first, PER_PAGE per request (iNaturalist was very slow with 200 per page on 9 Dec 2026);
  - the observation's own text (description, tags, observation fields, place) must say tomato, except germs that
    live only on tomato (TOMATO_ONLY_TAXA);
  - observations already used in the 85-photo test (test_100_photos_2026-12-08) are skipped;
  - up to CANDIDATES photos per problem are downloaded; a leaf check by eye then keeps the first KEEP of them that
    show what a farmer would photograph (a leaf, plant, stem or fruit of tomato with the problem visible).

    cd 4_leaf_scan_model
    python3 -I web_test_collect_ilam20.py ../5_data_and_sources/tomato/scan_test_web/test_ilam_jhapa_20_problems_2026-12-09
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
CANDIDATES = 10
PER_PAGE = 30
LICENCES = "cc0,cc-by,cc-by-nc,cc-by-sa,cc-by-nc-sa,cc-by-nd,cc-by-nc-nd"
TOMATO = re.compile(r"tomato|lycopersic|tomate|pomodoro|помидор|томат|गोलभेंडा|टमाटर", re.I)
OLD_TEST = Path(__file__).resolve().parent.parent / "5_data_and_sources/tomato/scan_test_web/test_100_photos_2026-12-08/sources.csv"

# key: (what it is, model label that would be right or "" if the model does not know it, iNaturalist taxon ids, source)
DIARY = "Koshi Province agriculture diary 2083, printed p."
PROBLEMS = {
    "late_blight": ("Late blight (Phytophthora infestans)", "tomato__late_blight", [53860], DIARY + "215-216"),
    "mosaic_virus": ("Tomato mosaic virus", "tomato__tomato_mosaic_virus", [1554970], DIARY + "216"),
    "leaf_curl_virus": ("Leaf curl virus (begomoviruses)", "tomato__tomato_yellow_leaf_curl_virus", [1555030, 914165], DIARY + "216"),
    "bacterial_wilt": ("Bacterial wilt (Ralstonia solanacearum)", "", [384042], DIARY + "217"),
    "root_knot_nematode": ("Root-knot nematode (Meloidogyne)", "", [460866], DIARY + "217"),
    "anthracnose": ("Anthracnose (Colletotrichum)", "", [323958], DIARY + "217"),
    "tuta_leaf_miner": ("Tomato leaf miner Tuta absoluta", "tomato__leaf_miner", [332007], DIARY + "211, 217"),
    "fruit_borer": ("Tomato fruit borer (Helicoverpa armigera)", "", [83806], DIARY + "210"),
    "tobacco_caterpillar": ("Tobacco caterpillar (Spodoptera litura)", "", [124875], DIARY + "211"),
    "whitefly": ("Whitefly (Bemisia tabaci)", "", [199414], DIARY + "211"),
    "aphids": ("Aphids (Aphis gossypii, Myzus persicae, Macrosiphum euphorbiae)", "", [309466, 243745, 53859], DIARY + "211"),
    "serpentine_leaf_miner": ("Leaf miner flies (Liriomyza)", "tomato__leaf_miner", [125889], DIARY + "211"),
    "early_blight": ("Early blight (Alternaria solani)", "tomato__early_blight", [360210, 1578544],
                     "Lamjung plastic-house study, Agriculture and Environment Journal (nepjol AEJ 46814)"),
    "septoria_leaf_spot": ("Septoria leaf spot (Septoria lycopersici)", "tomato__septoria_leaf_spot", [360230],
                           "Lamjung study (AEJ 46814); Kathmandu Valley study (nepjol jnba 53449)"),
    "powdery_mildew": ("Powdery mildew (Leveillula taurica, Erysiphe neolycopersici)", "", [1619771, 1509854],
                       "Lamjung study (AEJ 46814)"),
    "bacterial_spot": ("Bacterial spot (Xanthomonas)", "tomato__bacterial_spot", [1025191, 132056],
                       "overview of bacterial diseases of crops in Nepal (agris.fao.org 65df185f0f3e94b9e5d4fd53)"),
    "bacterial_speck": ("Bacterial speck (Pseudomonas syringae)", "", [337405],
                        "overview of bacterial diseases of crops in Nepal (agris.fao.org 65df185f0f3e94b9e5d4fd53)"),
    "fusarium_wilt": ("Fusarium wilt (Fusarium oxysporum)", "", [350811],
                      "Nepal isolate fungicide study, NPI Journal of Science and Technology 2024 (nepjol npijst 68938)"),
    "rhizoctonia_stem_rot": ("Stem rot (Rhizoctonia solani)", "", [1024122], "Kathmandu Valley study (nepjol jnba 53449)"),
    "leaf_mold": ("Leaf mold (Fulvia fulva)", "tomato__leaf_mold", [1587947],
                  "found on tomatoes at Balkhu market, Kathmandu (post-harvest study; weakest source in this list)"),
}
# taxa that live only on tomato: no tomato mention needed (the Begomovirus genus is NOT one: its first download on
# 9 Dec 2026 was wood sorrel and beans, so it needs the mention like the others)
TOMATO_ONLY_TAXA = {1554970, 1555030, 332007, 360230, 1587947}
# leaf miners: observations annotated "Evidence of Presence: Leafmine" first (the first Tuta download on 9 Dec 2026
# was all moths and larvae on walls, no tomato leaf)
LEAFMINE_FIRST = {"tuta_leaf_miner"}


def get(params):
    url = "https://api.inaturalist.org/v1/observations?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=180) as r:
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
    (out / "photos").mkdir(parents=True, exist_ok=True)
    old_ids = set()
    for r in csv.DictReader(open(OLD_TEST, encoding="utf-8")):
        m = re.search(r"observations/(\d+)", r["page"])
        if m:
            old_ids.add(m.group(1))
    src = out / "sources.csv"
    fields = ["problem", "what", "right_label", "file", "page", "licence", "author", "label_source", "why_listed"]
    rows = list(csv.DictReader(open(src, encoding="utf-8"))) if src.exists() else []   # resumable
    done = {r["problem"] for r in rows}
    seen = {r["page"].rsplit("/", 1)[1] for r in rows}
    for key, (what, label, taxa, source) in PROBLEMS.items():
        if key in done:
            continue
        cands = []
        if key in LEAFMINE_FIRST:
            d = get({"taxon_id": taxa[0], "photos": "true", "per_page": PER_PAGE, "order_by": "id", "order": "desc",
                     "photo_license": LICENCES, "term_id": 22, "term_value_id": 32})
            time.sleep(1.5)
            cands += [(o, f"inat {o.get('quality_grade')} leafmine") for o in d.get("results", [])]
        for tid in taxa:
            for grade in ("research", "needs_id"):
                params = {"taxon_id": tid, "photos": "true", "per_page": PER_PAGE, "order_by": "id", "order": "desc",
                          "quality_grade": grade, "photo_license": LICENCES}
                if tid not in TOMATO_ONLY_TAXA:
                    params["q"] = "tomato"
                d = get(params)
                time.sleep(1.5)
                cands += [(o, f"inat {grade}") for o in d.get("results", [])
                          if tid in TOMATO_ONLY_TAXA or says_tomato(o)]
        added = 0
        for o, grade in cands:
            if added >= CANDIDATES:
                break
            oid = str(o["id"])
            if oid in old_ids or oid in seen:
                continue
            ph = next((p for p in o.get("photos", []) if p.get("license_code")), None)
            if ph is None:
                continue
            target = out / "photos" / f"{key}__inat_{oid}.jpg"
            if not target.exists():
                try:
                    url = ph["url"].replace("square", "medium")
                    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                        target.write_bytes(r.read())
                except Exception:  # noqa: BLE001
                    continue
                time.sleep(1)
            seen.add(oid)
            rows.append({"problem": key, "what": what, "right_label": label, "file": target.name,
                         "page": f"https://www.inaturalist.org/observations/{oid}", "licence": ph["license_code"],
                         "author": ph.get("attribution", "")[:120], "label_source": grade, "why_listed": source})
            added += 1
        if added == 0:   # recorded, so a rerun does not ask again
            rows.append({"problem": key, "what": what, "right_label": label, "file": "", "page": "none/0",
                         "licence": "", "author": "", "label_source": "no photo found", "why_listed": source})
        print(f"{key}: {added} candidates (from {len(cands)} matching observations)", flush=True)
        with src.open("w", newline="", encoding="utf-8") as f:   # saved after every problem
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    print("total", sum(1 for r in rows if r["file"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
