# Tomato first: diseases, pests, medicines and storage (from the book), plus leaf-scan photos

Started 2 Dec 2026, when the student decided to finish **tomato** properly before the other four approved crops.
Status: **Implemented** (data files written). **Not yet checked** by the admin against the book, **not yet in the app**, and
**not yet approved** by the supervisor. Disease and pest advice is **Proposed** (supervisor list item 15).

## Rule used

Every line comes from a printed page, and the page number is on the row. Nepali text is copied as printed, including the
book's own spellings (मेन्कोजेव, प्रोपिनेव, शांकाणु). English text is a translation made by Claude and needs checking.
**If the book says nothing, the cell is empty.** Nothing was guessed.

## Files

| File | Rows | What |
|---|---|---|
| `tomato_problems_koshi_diary_2083.csv` | 8 | Tomato diseases and pests: symptoms, cause (only what the book says), damage, care without chemicals, bio-control options |
| `tomato_medicines_koshi_diary_2083.csv` | 11 | Every medicine option with the dose exactly as printed, the same dose in numbers, and a check against Nepal's registered and banned lists |
| `tomato_other_facts_koshi_diary_2083.csv` | 5 | Soil pH, storage temperature and time, "chemicals only as a last resort", and "choose blue or green label" |
| `check_pages/` | 9 pictures | The book pages used (named by printed page and PDF page) and the government banned-pesticides poster, for checking |
| `make_tomato_csv.py` | | The script that writes the three CSVs. Edit the text there, then run `python3 make_tomato_csv.py .` in this folder |
| `sources/nepal_pesticide_lists/` | 3 files | Government pesticide lists (below) |
| `scan_datasets/` | | Tomato leaf photos for training the leaf scan (see `scan_datasets/README.md`) |

## Source 1: the book

प्रदेश कृषि डायरी २०८३, कृषि विकास निर्देशनालय, कोशी प्रदेश, विराटनगर (Koshi Province Agriculture Diary 2083), the same PDF
as the crop guide: `../sources/koshi_krishi_diary_2083/pradesh_krishi_diary_2083.pdf`. **Printed page = PDF page − 11.**

| Printed page | What was copied |
|---|---|
| 154 | Suitable soil pH for tomato (the book cites the Central Agricultural Laboratory, Hariharbhawan, 2082) |
| 164–165 | Tomato varieties, planting time, compost and fertilizer per ropani, spacing, seed: **already loaded** as the 10 tomato rows in `../guidance/` |
| 179 | Storage of ripe and mature-green tomato (temperature, humidity, freezing point, how long) |
| 221–224 | Table "गोलभेंडा, भण्टा र खुर्सानी वर्गका बालीमा लाग्ने रोग र कीराहरू" (diseases and pests of tomato, brinjal and chilli) |
| 251 | "Use chemicals only when other methods fail"; trap types (yellow sticky trap for whitefly, aphids, leaf miner; funnel trap for lures) |
| 252 | Pheromone lures (Heli lure for tomato fruit borer, TLM lure for Tuta, Spodo lure) and bio-pesticides (NPV, Verticillium, Trichoderma, Pseudomonas for tomato wilt) |

**Rows used from the table on pages 221–224:** 1 blight, 2 tomato mosaic virus, 3 leaf curl virus, 5 wilt, 6 root knot
nematode, 8 tomato leaf miner (Tuta absoluta). **Left out:** row 4 Phomopsis blight (a brinjal disease) and row 7
anthracnose (described for chilli fruit). Fruit borer and Spodoptera come from the lure and bio-pesticide lists only, so
they have no symptoms and no doses.

## Source 2: Nepal's official pesticide lists

From the Plant Quarantine and Pesticide Management Centre (PQPMC), Hariharbhawan, Lalitpur, https://npponepal.gov.np
(downloaded 2 Dec 2026; the links on the site point to `/newprogressfiles/`, the files are really under `/progressfiles/`).

| File | What | Size | SHA-256 |
|---|---|---|---|
| `registered_pesticides_2081.pdf` | पञ्जीकृत जीवनाशक विषादीको सूची तथा विषादी पैठारी तथ्याङ्क २०८१ (registered pesticides and import data 2081, 114 pages; PDF page 9 is the banned list) | 1.2 MB | `1860e635a5bcf54c54d561ee0c6f1966df5bf73a08c10124ac8354f7f94e5e7a` |
| `banned_pesticides_nepal.jpg` | Poster "नेपालमा प्रतिबन्धित भएका विषादीहरू" with the WHO hazard classes and colour labels | 0.1 MB | `9697cdf8630b18682544302ad5c84b6d9a94e77c54bcb805674516e08973d648` |
| `methods_of_pesticide_use.pdf` | विषादीको प्रयोग विधि पुस्तिका (handbook on how to use pesticides). Downloaded with the other two; **not used yet** | 3.1 MB | `9e063617ca6c3c0eb451329ecfb9ef3b2578033f26bb2f8ec863d7fa736a3495` |

**Result of the check (2 Dec 2026):** all 12 active ingredients in the book's tomato pages are on the 2081 registered list,
and **none is banned**. Banned in Nepal, for comparison: aldrin, BHC, chlordane, DDT, dieldrin, endrin, heptachlor,
lindane, mirex, toxaphene, monocrotophos, methyl parathion, endosulfan, phosphamidon, organo-mercury fungicides, phorate,
benomyl, carbofuran, triazophos, dichlorvos, carbaryl, carbosulfan, dicofol, aluminium phosphide 56% tablets, chlorpyrifos.

Two things the admin must look at before publishing:
1. **Bt (Bacillus thuringiensis kurstaki):** the book says **1% WP**, but the registered list only has **0.5% WP**. Confirm
   the strength (and so the dose) with the Plant Protection office before publishing that row.
2. **Hazard class II (moderately hazardous):** copper oxychloride, cymoxanil + mancozeb, metalaxyl + mancozeb and dimethoate.
   The class comes from the registered list; the app should show it next to the medicine.

## What the book does not give (left empty on purpose)

- **Why a disease starts**, beyond what is printed (damp and favourable weather for blight, whitefly for leaf curl,
  bacteria for wilt, nematodes for root knot).
- **Fertilizer to fight a disease.** The book gives fertilizer only for growing the crop (pages 164–165).
- **Separate advice for Ilam and Jhapa.** The disease table is the same for the whole province. The planting time is
  different for hills (Ilam) and terai (Jhapa), and that is already in the crop-guide rows.
- **Waiting time between spraying and harvest**, and how often to spray for most options (only the first blight option
  says every 7–10 days, 3–4 times).
- **Other common tomato problems** such as Septoria leaf spot, leaf mould and bacterial spot: the leaf-scan photo sets
  have them, but the book has no advice for them.

Filling these needs a second verified source with page numbers (for example a Nepal government IPM book on tomato).
Until then the app must say "the book gives no advice for this".

## In the app (2 Dec 2026)

The two book CSVs are loaded as **unpublished drafts** by the admin's "Load the book rows" button (Flutter: More → Crop
guidance → Diseases (book)) or by `cd 1_backend_server && .venv/bin/python -m app.scripts.load_crop_problems`. The admin
compares each item with its page picture in `check_pages/`, switches on Checked, then Published. Farmers and buyers see
only published items, and never the held Bt dose. Status: **Proposed** (supervisor list item 15), **Implemented**;
tested by backend unit tests and Flutter widget tests only, not yet with the real database.
