# Input shops (agrovets) for Ilam and Jhapa

**Status: Proposed (25 Nov 2026).** Nothing here is in the app until an admin imports it.

## `osm_candidates.csv`

Made by `cd 1_backend_server && .venv/bin/python -m app.scripts.osm_input_shops` on 25 Nov 2026. It searches OpenStreetMap
(data © OpenStreetMap contributors, ODbL) for agrovets, seed, fertilizer and garden shops in the Ilam–Jhapa box.

Result: **only 1 usable shop** (Gopal Nursery, Jhapa, no phone). One more match, a meat shop, was left out.
OpenStreetMap has almost no agrovets mapped in this area, so it cannot fill the directory on its own.

## `candidates_ilam_jhapa.csv` (26 Nov 2026): 41 named shops to confirm

Taken from a public merchant list published by eSewa for Koshi Province (PDF, February 2026, about 26,000 businesses;
https://blog.esewa.com.np/storage/uploads/HZlU8Ls9rE2ZCdOfOFdYOkTvnnWqJ9rzJBFsTTBM.pdf). Kept: businesses in Ilam or
Jhapa whose **name** shows they sell farm inputs (agrovet, krishi bhandar, seed, agro centre or supplier, seedling
nursery): **4 in Ilam, 37 in Jhapa**. Left out: animal-medicine shops, animal feed and a flower nursery.

What is **not** known from that list, so it is empty or marked "confirm by phone": phone numbers, exact place on the
map, and what each shop really sells. The `source` column gives the number in the eSewa list; `confirmed` is "no".

Before importing:
1. Phone each shop (number from the shop's sign, the Agriculture Knowledge Centre, or someone in the town).
2. Fill in `phone`, correct `products`, and add `latitude`/`longitude` if you know the place (Google Maps: long-press the shop).
3. Delete the rows you could not confirm, and the `source` and `confirmed` columns may stay (the import ignores them).
4. In the app: More → Input shop directory → Import shops from a CSV, paste the file's text.

Who can help confirm: Agriculture Knowledge Centre Ilam (027-520046, 027-520047, akcillam@gmail.com) and Jhapa
(Bhadrapur; 023-452056, 023-452546, akcjhapa@gmail.com), from their websites ilam.akc.gov.np and jhapa.akc.gov.np
(read 26 Nov 2026). Neither site publishes a dealer list.

## Imported on 26 Nov 2026 (at the student's request, before phone checks)

The 41 candidates plus Gopal Nursery (OpenStreetMap, with a map place) were imported through the admin import, logged
under the admin account: **41 shops** in the app (two "Prem Krishi Bhandar" entries in Jhapa merged into one). They have
no phone numbers yet and "what it sells" says "confirm by phone". As shops are confirmed, add phones and places in
More → Input shop directory; switch off (hide) any shop that turns out to be wrong or closed.

## How to fill the directory properly

1. Get the list of registered agrovets from the Agriculture Knowledge Centre (कृषि ज्ञान केन्द्र) in Ilam and in Jhapa,
   or from the municipality agriculture section. They keep a register of input dealers.
2. Phone each shop to confirm the name, what it sells and that it is happy to be listed.
3. For each shop, find the place on a map (open Google Maps, long-press the shop, copy the two numbers).
4. Put them in a CSV with these columns (first line exactly like this):

   ```
   name,district,municipality,products,phone,latitude,longitude
   ```

5. In the app: **More → Input shop directory → Import shops from a CSV**, paste the text, import.
   Or add shops one at a time on the same screen.

Shops with a location then show on the farmers' **Map** with their phone number and a "Request inputs" button.
