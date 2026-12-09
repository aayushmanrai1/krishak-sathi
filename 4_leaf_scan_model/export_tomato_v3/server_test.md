# Tomato scan, tested through the server's code (crop = tomato)

| Test photos | n | model | right | "likely" | right when "likely" | wrong book link when "likely" |
|---|---|---|---|---|---|---|
| bangladesh_hossain_field | 212 | new | 100 % | 98 % | 100 % | 0 (0 %) |
| bangladesh_hossain_field | 164 | old (same photos) | 4 % | 16 % | 0 % | 5 (3 %) |
| bangladesh_hossain_field | 164 | new (same photos) | 100 % | 98 % | 100 % | 0 (0 %) |
| bangladesh_rachin_field | 220 | new | 71 % | 31 % | 91 % | 3 (1 %) |
| bangladesh_rachin_field | 134 | old (same photos) | 11 % | 10 % | 8 % | 1 (1 %) |
| bangladesh_rachin_field | 134 | new (same photos) | 63 % | 24 % | 81 % | 3 (2 %) |
| netrokona_field | 181 | new | 100 % | 97 % | 100 % | 0 (0 %) |
| netrokona_field | 181 | old (same photos) | 22 % | 16 % | 41 % | 2 (1 %) |
| pakistan_field | 76 | new | 84 % | 67 % | 94 % | 0 (0 %) |
| pakistan_field | 76 | old (same photos) | 28 % | 16 % | 50 % | 5 (7 %) |
| plantdoc_web | 67 | new | 60 % | 30 % | 90 % | 0 (0 %) |
| plantdoc_web | 67 | old (same photos) | 25 % | 28 % | 26 % | 10 (15 %) |
| tuta_nigeria_field | 103 | new | 76 % | 63 % | 86 % | 1 (1 %) |
| tuta_nigeria_field | 50 | old (same photos) | 44 % | 16 % | 75 % | 0 (0 %) |
| tuta_nigeria_field | 50 | new (same photos) | 96 % | 84 % | 100 % | 0 (0 %) |
| wikimedia_web | 3 | new | 33 % | 33 % | 100 % | 0 (0 %) |
| wikimedia_web | 3 | old (same photos) | 33 % | 0 % | – | 0 (0 %) |
| plantvillage_lab | 1071 | new | 99 % | 97 % | 100 % | 2 (0 %) |
| plantvillage_lab | 1071 | old (same photos) | 99 % | 98 % | 100 % | 0 (0 %) |
| ALL FIELD PHOTOS | 862 | new | 85 % | 68 % | 97 % | 4 (0 %) |
| ALL FIELD PHOTOS | 675 | old (same photos) | 18 % | 16 % | 28 % | 23 (3 %) |
| ALL FIELD PHOTOS | 675 | new (same photos) | 86 % | 71 % | 98 % | 3 (0 %) |
| bangladesh_field_heldout (healthy or not only) | 941 | new | 96 % | | | |
| bangladesh_field_heldout (healthy or not only) | 941 | old | 61 % | | | |

"old (same photos)" leaves out leaf-miner photos, because the old model has no such class.
New model file SHA-256: `f614d6cedac06cb2d69e76ff2270e29abc9f0eb639a8d3f735314e052124db96`; old: `d4f69212ed3abf58d6ec6eece55afe600e08a7f4f013ac4821d100bccbbb809f`.
