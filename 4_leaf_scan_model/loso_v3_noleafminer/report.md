# Tomato scan: leave-one-set-out (a whole photo set left out of training, then tested)

Temperature that fits each left-out set best: {'bangladesh_hossain_field': 1.5, 'bangladesh_rachin_field': 1.05, 'netrokona_field': 1.15, 'pakistan_field': 1.25, 'plantdoc_web': 1.75}. Final model uses the middle value: **1.25**.

| Left-out set | photos | model | right | "likely" | right when "likely" | "cannot tell" | wrong book link when "likely" |
|---|---|---|---|---|---|---|---|
| bangladesh_hossain_field | 1555 | new (temperature 1.2) | 36 % | 39 % | 47 % | 25 % | 9 % |
| bangladesh_hossain_field | 1555 | old all-crops model | 6 % | 13 % | 4 % | | |
| bangladesh_rachin_field | 1276 | new (temperature 1.38) | 62 % | 33 % | 78 % | 30 % | 3 % |
| bangladesh_rachin_field | 1276 | old all-crops model | 9 % | 8 % | 11 % | | |
| netrokona_field | 1938 | new (temperature 1.38) | 66 % | 57 % | 78 % | 11 % | 0 % |
| netrokona_field | 1938 | old all-crops model | 20 % | 17 % | 33 % | | |
| pakistan_field | 550 | new (temperature 1.32) | 54 % | 30 % | 69 % | 40 % | 1 % |
| pakistan_field | 550 | old all-crops model | 22 % | 15 % | 36 % | | |
| plantdoc_web | 686 | new (temperature 1.2) | 43 % | 43 % | 57 % | 27 % | 3 % |
| plantdoc_web | 686 | old all-crops model | 24 % | 25 % | 36 % | | |

**New-place accuracy (average over the left-out sets): 52 %.** This is the number the app shows for the tomato model.

Bangladesh healthy-or-not (never trained on, in every run): bangladesh_hossain_field: new 0.92, old 0.613; bangladesh_rachin_field: new 0.894, old 0.613; netrokona_field: new 0.935, old 0.613; pakistan_field: new 0.885, old 0.613; plantdoc_web: new 0.875, old 0.613
