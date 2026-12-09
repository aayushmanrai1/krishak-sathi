# Crop guidance from the Koshi Province Agriculture Diary 2083

**Source:** प्रदेश कृषि डायरी २०८३, कृषि विकास निर्देशनालय, कोशी प्रदेश, विराटनगर (Agriculture Development Directorate, Koshi Province, Biratnagar).
Downloaded on 25 Nov 2026 from the directorate's official publications page (https://doad.koshi.gov.np/book) and kept in
`../sources/koshi_krishi_diary_2083/pradesh_krishi_diary_2083.pdf` (22.9 MB, SHA-256 `b96a840aae8fd276fa0f960977a723ddde47f8e2828a50471974137f6e6e68be`).
Ilam and Jhapa are both in Koshi Province. (The federal Krishi Diary site, aitc.gov.np / nadil.gov.np, was not reachable that day.)

## What is in `koshi_krishi_diary_2083_vegetables.csv`

39 rows copied by hand from the vegetable tables, one row per variety group, with the **printed page number** on every row:

| Crop | Book table | Printed pages | Rows |
|---|---|---|---|
| Cauliflower (काउली) | 14.1 तरकारी खेती प्रविधि तालिका | 160–161 | 6 |
| Tomato (गोलभेंडा) | 14.1 | 164–165 | 10 |
| Cabbage (बन्दा) | 14.1 | 167–168 | 4 |
| Green beans (घिउ सिमी) | 14.1 | 172 | 5 |
| Potato (आलु) | 14.2 आलु खेती प्रविधि तालिका | 174–175 | 14 |

Columns: planting time for उच्च पहाड / मध्य पहाड / तराई-बेसी **exactly as printed**, compost, urea, DAP and potash (MoP) in kg per ropani,
spacing (row × plant, cm), seed per ropani as printed plus the same in numbers (`seed_min`, `seed_max`, `seed_unit`, `seedlings_per_ropani`),
days to harvest (potato only), and `check_note` where a cell was unclear.

Nothing was added or guessed. An empty cell in the book is empty here. 11 rows have a `check_note`, for example a cell that is merged across
rows, a range printed without its end ("1500-"), or a font error ("eद्र-असोज", read as भाद्र-असोज).
Note: in the potato table the book's column order is compost, **DAP, urea**, MoP; the CSV keeps the usual order (urea, dap) with the right values.

## How it gets to farmers

1. `cd 1_backend_server && .venv/bin/python -m app.scripts.load_guidance` loads the rows as **unpublished drafts** (done on 25 Nov 2026: 39 drafts).
2. An admin opens **More → Crop guidance → Book table**, checks each row against the PDF page shown on the row, switches **Checked** on,
   then **Published** (or "Publish all checked rows").
3. Farmers then see the rows for their zone in the Guide, the planting calendar and the calculator.

## Checking the rows quickly

Open `check_book_rows.html` (double-click it; it works on its own, also on a phone). Each book page is shown as a picture
with the rows copied from it underneath, with a ✓ box per row. Remake it after changing the CSV:
`python3 5_data_and_sources/guidance/make_check_page.py` (pictures in `../sources/koshi_krishi_diary_2083/check_pages/`).

## Zones

The diary gives planting times for three zones but no single height limit. The app uses Terai/besi below 800 m, mid-hills 800–1800 m and
high hills above, following the diary's wording on printed page 101 (a maize row: "तराई, भित्री मधेशको ... ८०० मि. सम्म ... मध्य पहाडको ८००–१८०० मि.").
Confirm this with the local agriculture office; the limits are settings (`ZONE_TERAI_MAX_M`, `ZONE_MID_MAX_M`), and a farmer can always choose the zone.
