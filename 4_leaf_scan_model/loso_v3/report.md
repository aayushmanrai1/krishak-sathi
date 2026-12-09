# Tomato scan: leave-one-set-out (a whole photo set left out of training, then tested)

Temperature that fits each left-out set best: {'bangladesh_hossain_field': 1.8, 'bangladesh_rachin_field': 1.4, 'netrokona_field': 1.35, 'pakistan_field': 1.15, 'plantdoc_web': 1.9}. Final model uses the middle value: **1.4**.

| Left-out set | photos | model | right | "likely" | right when "likely" | "cannot tell" | wrong book link when "likely" |
|---|---|---|---|---|---|---|---|
| bangladesh_hossain_field | 2044 | new (temperature 1.38) | 29 % | 21 % | 54 % | 41 % | 4 % |
| bangladesh_hossain_field | 1555 | old all-crops model | 6 % | 13 % | 4 % | | |
| bangladesh_rachin_field | 2083 | new (temperature 1.58) | 42 % | 13 % | 54 % | 55 % | 5 % |
| bangladesh_rachin_field | 1276 | old all-crops model | 9 % | 8 % | 11 % | | |
| netrokona_field | 1938 | new (temperature 1.6) | 54 % | 37 % | 94 % | 37 % | 1 % |
| netrokona_field | 1938 | old all-crops model | 20 % | 17 % | 33 % | | |
| pakistan_field | 550 | new (temperature 1.6) | 50 % | 7 % | 87 % | 68 % | 0 % |
| pakistan_field | 550 | old all-crops model | 22 % | 15 % | 36 % | | |
| plantdoc_web | 686 | new (temperature 1.38) | 39 % | 32 % | 59 % | 39 % | 2 % |
| plantdoc_web | 686 | old all-crops model | 24 % | 25 % | 36 % | | |

**New-place accuracy (average over the left-out sets): 43 %.** This is the number the app shows for the tomato model.

Bangladesh healthy-or-not (never trained on, in every run): bangladesh_hossain_field: new 0.927, old 0.613; bangladesh_rachin_field: new 0.927, old 0.613; netrokona_field: new 0.925, old 0.613; pakistan_field: new 0.879, old 0.613; plantdoc_web: new 0.917, old 0.613
