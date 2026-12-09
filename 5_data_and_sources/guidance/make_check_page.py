"""Builds check_book_rows.html: each book page next to the rows copied from it, so the admin can compare quickly.

    python3 5_data_and_sources/guidance/make_check_page.py

Reads koshi_krishi_diary_2083_vegetables.csv (the same file the 39 guide drafts were loaded from) and the page pictures in
../sources/koshi_krishi_diary_2083/check_pages/ (printed pages 160-175). Ticks are kept in this browser only.
Added 26 Nov 2026.
"""
import base64
import csv
import html
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "koshi_krishi_diary_2083_vegetables.csv"
OUT = HERE / "check_book_rows.html"
PAGES = HERE.parent / "sources" / "koshi_krishi_diary_2083" / "check_pages"
CROPS = {"cauliflower": "Cauliflower काउली", "tomato": "Tomato गोलभेंडा", "cabbage": "Cabbage बन्दा",
         "green_beans": "Green beans घिउ सिमी", "potato": "Potato आलु"}


def e(v) -> str:
    return html.escape((v or "").strip()) or '<span class="empty">–</span>'


rows = list(csv.DictReader(ROWS.open(encoding="utf-8")))
by_page = defaultdict(list)
for i, r in enumerate(rows, 1):
    by_page[int(r["page"])].append((i, r))

sections = []
for page in sorted(by_page):
    trs = []
    for i, r in by_page[page]:
        note = f'<div class="note">Check note: {e(r["check_note"])}</div>' if r["check_note"].strip() else ""
        key = f'{r["crop"]}|{r["varieties"]}'
        trs.append(f"""<tr>
<td class="tick"><label><input type="checkbox" data-key="{html.escape(key)}"> <b>{i}</b></label></td>
<td><b>{e(r["group_ne"])}</b><br>{e(r["varieties"])}{note}</td>
<td>{e(r["timing_high_hills"])}</td><td>{e(r["timing_mid_hills"])}</td><td>{e(r["timing_terai"])}</td>
<td>{e(r["compost"])}</td><td>{e(r["urea"])}</td><td>{e(r["dap"])}</td><td>{e(r["mop"])}</td>
<td>{e(r["row_cm"])} × {e(r["plant_cm"])}</td><td>{e(r["seed_text"])}</td><td>{e(r["days_to_harvest"])}</td>
</tr>""")
    # the page picture goes inside the HTML file, so the file works on its own (double-click, phone, e-mail)
    img = "data:image/jpeg;base64," + base64.b64encode((PAGES / f"p{page}.jpg").read_bytes()).decode()
    crop = by_page[page][0][1]["crop"]
    potato = '<p class="warn">Potato table: the book prints the columns as compost, <b>DAP, urea</b>, MoP. Here they are in the usual order (urea, DAP), so compare urea with the book\'s 3rd number column and DAP with its 2nd.</p>' if crop == "potato" else ""
    sections.append(f"""<section id="p{page}">
<h2>Book page {page} <small>({CROPS.get(crop, crop)})</small></h2>
<img src="{img}" alt="Krishi diary 2083, printed page {page}" onclick="this.classList.toggle('big')">
<p class="hint">Tap the picture to make it bigger; scroll sideways to read it. On a phone you can also zoom with two fingers.</p>
{potato}
<div class="scroll"><table>
<thead><tr><th>✓ #</th><th>Group / varieties</th><th>Planting: high hills</th><th>mid-hills</th><th>Terai / besi</th>
<th>Compost kg/ropani</th><th>Urea</th><th>DAP</th><th>MoP</th><th>Spacing cm (row × plant)</th><th>Seed per ropani</th><th>Days to harvest</th></tr></thead>
<tbody>{''.join(trs)}</tbody></table></div>
</section>""")

nav = " ".join(f'<a href="#p{p}">{p}</a>' for p in sorted(by_page))
OUT.write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Check guide rows</title>
<style>
:root {{ --ink:#17251C; --muted:#66756B; --green:#216B45; --bg:#F4F7F2; --line:#DCE5DD; --amber:#FFF3E2; }}
body {{ font-family: system-ui, -apple-system, "Noto Sans Devanagari", sans-serif; margin: 0; background: var(--bg); color: var(--ink); line-height: 1.45; }}
header {{ position: sticky; top: 0; background: var(--green); color: #fff; padding: 12px 16px; z-index: 2; }}
header h1 {{ margin: 0; font-size: 18px; }} header p {{ margin: 4px 0 0; font-size: 14px; }}
header nav a {{ color: #fff; margin-right: 8px; font-size: 13px; }}
main {{ max-width: 1100px; margin: 0 auto; padding: 16px; }}
.intro {{ background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 14px 16px; }}
section {{ background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 14px 16px; margin: 16px 0; }}
h2 small {{ color: var(--muted); font-weight: 500; }}
img {{ width: 100%; border: 1px solid var(--line); border-radius: 8px; cursor: zoom-in; }}
img.big {{ width: 200%; max-width: none; cursor: zoom-out; }}
section {{ overflow-x: auto; }}
.hint {{ color: var(--muted); font-size: 13px; margin: 4px 0 10px; }}
.warn {{ background: var(--amber); border-radius: 10px; padding: 8px 12px; }}
.scroll {{ overflow-x: auto; }}
table {{ border-collapse: collapse; min-width: 900px; font-size: 14px; }}
th, td {{ border: 1px solid var(--line); padding: 6px 8px; vertical-align: top; text-align: left; }}
th {{ background: #E5F2E8; font-size: 13px; }}
tr.done td {{ background: #EEF8F0; }}
.tick input {{ width: 20px; height: 20px; }}
.note {{ margin-top: 4px; background: var(--amber); border-radius: 6px; padding: 2px 6px; font-size: 13px; }}
.empty {{ color: #aaa; }}
footer {{ text-align: center; color: var(--muted); padding: 24px; font-size: 13px; }}
</style></head>
<body>
<header><h1>Check the crop guide rows against the book</h1>
<p><span id="count">0</span> of {len(rows)} rows ticked · pages: <nav style="display:inline">{nav}</nav></p></header>
<main>
<div class="intro">
<p><b>How to check:</b> for each book page, compare every row below the picture with the same row in the book:
planting time for each zone, compost, urea, DAP, MoP, spacing and seed. Tick ✓ when a row matches. An empty cell
(–) means the book cell is empty too. Rows with a yellow <i>check note</i> were hard to read; look at them closely.</p>
<p><b>When all {len(rows)} rows are ticked:</b> in the app, log in as admin → More → Crop guidance → Book table →
<b>Check and publish all</b>. If a row is wrong, tell Claude which row and what the book says, or fix it in
<code>koshi_krishi_diary_2083_vegetables.csv</code> and import it again.</p>
<p lang="ne">जाँच्ने तरिका: हरेक पानाको तस्बिरमुनिका हरफलाई पुस्तकको उही हरफसँग मिलाउनुहोस्। मिलेमा ✓ लगाउनुहोस्। सबै मिलेपछि
एपमा प्रशासक भएर <b>Check and publish all</b> थिच्नुहोस्।</p>
<p class="hint">Source: Koshi Province Agriculture Diary 2083 (प्रदेश कृषि डायरी २०८३), Agriculture Development Directorate, Biratnagar.
Ticks are saved in this browser only.</p>
</div>
{''.join(sections)}
</main>
<footer>Made by 5_data_and_sources/guidance/make_check_page.py from the same file the guide drafts were loaded from.</footer>
<script>
const KEY = "ks-guide-check";
let ticked = {{}};
try {{ ticked = JSON.parse(localStorage.getItem(KEY) || "{{}}"); }} catch (e) {{}}
const boxes = document.querySelectorAll("input[data-key]");
function show() {{
  let n = 0;
  boxes.forEach(b => {{ b.checked = !!ticked[b.dataset.key]; b.closest("tr").classList.toggle("done", b.checked); if (b.checked) n++; }});
  document.getElementById("count").textContent = n;
}}
boxes.forEach(b => b.addEventListener("change", () => {{
  ticked[b.dataset.key] = b.checked;
  try {{ localStorage.setItem(KEY, JSON.stringify(ticked)); }} catch (e) {{}}
  show();
}}));
show();
</script>
</body></html>
""", encoding="utf-8")
print(f"Wrote {OUT.name}: {len(rows)} rows on {len(by_page)} pages")
