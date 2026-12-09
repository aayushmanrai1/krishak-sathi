# Kalimati wholesale prices (history)

Source: the public price page of Kalimati Fruits and Vegetables Market Development Board, Kathmandu
(https://kalimatimarket.gov.np/price). Kalimati has no API; these files were made by
`1_backend_server/app/kalimati/backfill.py`, which asks for one day at a time with at least 20 seconds between requests.

These are **wholesale reference prices in Kathmandu**, not farm-gate prices in Ilam or Jhapa.

| File | What is in it |
|---|---|
| `kalimati_prices.csv` | One row per item per day: `date_ad` (the date asked for), `date_bs` (the date printed on Kalimati's list, Nepali calendar), `item_name_ne`, `unit`, `price_min`, `price_max`, `price_avg` (rupees), `crop_group` (one of the 5 project crops, or empty) |
| `fetch_log.csv` | One row per day asked for: `saved`, `no_bulletin` (no list published) or `same_day` (the site showed an earlier list again) |
| `item_names_en.csv` | Kalimati's own English name for each item (`item_key`, `item_name_ne`, `item_name_en`, `unit`, `price_date_bs` of the list used, `checked_at`), from its English price page (https://kalimatimarket.gov.np/lang/en). Rows of the Nepali and English pages are paired by position and kept only when both show identical prices. Made by `1_backend_server/app/kalimati/english_names.py` (3 Dec 2026, 112 items); the price agent adds new items at most once a day. Not our translation, so Kalimati's spelling is kept (e.g. "Cauli Local") |

`crop_group` uses the project's rules (`crop_group_for` in `1_backend_server/app/kalimati/parsing.py`): tomato = गोलभेडा…,
potato = …आलु…, cauliflower = काउली स्थानिय / स्थानीय काउली(ज्यापु) / काउली तराई, cabbage = बन्दा…,
green beans = घिउ सिमी (लोकल / हाइब्रीड).

Fetched: 25 Nov 2026, covering about the previous 12 months.
