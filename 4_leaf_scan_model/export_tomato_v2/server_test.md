# Tomato scan, tested through the server's code (crop = tomato)

| Test photos | n | model | right | "likely" | right when "likely" | wrong book link when "likely" |
|---|---|---|---|---|---|---|
| netrokona_field | 181 | new | 100 % | 88 % | 100 % | 0 (0 %) |
| netrokona_field | 181 | old (same photos) | 22 % | 16 % | 41 % | 2 (1 %) |
| pakistan_field | 76 | new | 83 % | 55 % | 95 % | 1 (1 %) |
| pakistan_field | 76 | old (same photos) | 28 % | 16 % | 50 % | 5 (7 %) |
| plantdoc_web | 67 | new | 61 % | 21 % | 100 % | 0 (0 %) |
| plantdoc_web | 67 | old (same photos) | 25 % | 28 % | 26 % | 10 (15 %) |
| tuta_nigeria_field | 103 | new | 49 % | 63 % | 66 % | 3 (3 %) |
| tuta_nigeria_field | 50 | old (same photos) | 44 % | 16 % | 75 % | 0 (0 %) |
| tuta_nigeria_field | 50 | new (same photos) | 100 % | 86 % | 100 % | 0 (0 %) |
| wikimedia_web | 3 | new | 33 % | 33 % | 100 % | 0 (0 %) |
| wikimedia_web | 3 | old (same photos) | 33 % | 0 % | – | 0 (0 %) |
| plantvillage_lab | 1071 | new | 99 % | 75 % | 100 % | 0 (0 %) |
| plantvillage_lab | 1071 | old (same photos) | 99 % | 98 % | 100 % | 0 (0 %) |
| ALL FIELD PHOTOS | 430 | new | 78 % | 66 % | 91 % | 4 (1 %) |
| ALL FIELD PHOTOS | 377 | old (same photos) | 27 % | 18 % | 43 % | 17 (5 %) |
| ALL FIELD PHOTOS | 377 | new (same photos) | 89 % | 69 % | 99 % | 1 (0 %) |
| bangladesh_field_heldout (healthy or not only) | 941 | new | 93 % | | | |
| bangladesh_field_heldout (healthy or not only) | 941 | old | 61 % | | | |

"old (same photos)" leaves out leaf-miner photos, because the old model has no such class.
New model file SHA-256: `8db8d127dd97319054863cefeccfffa898b9d95133b4fe7fd318fbe3992f5347`; old: `d4f69212ed3abf58d6ec6eece55afe600e08a7f4f013ac4821d100bccbbb809f`.
