# Tomato scan: leave-one-set-out (a whole photo set left out of training, then tested)

Temperature that fits each left-out set best: {'bangladesh_hossain_field': 1.5, 'bangladesh_rachin_field': 1.6, 'netrokona_field': 1.25, 'pakistan_field': 1.1, 'plantdoc_web': 1.75}. Final model uses the middle value: **1.5**.

| Left-out set | photos | model | right | "likely" | right when "likely" | "cannot tell" | wrong book link when "likely" |
|---|---|---|---|---|---|---|---|
| bangladesh_hossain_field | 2044 | new (temperature 1.43) | 39 % | 13 % | 57 % | 50 % | 3 % |
| bangladesh_hossain_field | 1555 | old all-crops model | 6 % | 13 % | 4 % | | |
| bangladesh_rachin_field | 2083 | new (temperature 1.38) | 39 % | 24 % | 50 % | 39 % | 10 % |
| bangladesh_rachin_field | 1276 | old all-crops model | 9 % | 8 % | 11 % | | |
| netrokona_field | 1938 | new (temperature 1.55) | 52 % | 30 % | 96 % | 35 % | 0 % |
| netrokona_field | 1938 | old all-crops model | 20 % | 17 % | 33 % | | |
| pakistan_field | 511 | new (temperature 1.55) | 49 % | 9 % | 89 % | 66 % | 1 % |
| pakistan_field | 511 | old all-crops model | 22 % | 14 % | 36 % | | |
| plantdoc_web | 679 | new (temperature 1.38) | 39 % | 24 % | 60 % | 46 % | 1 % |
| plantdoc_web | 679 | old all-crops model | 24 % | 25 % | 37 % | | |

**New-place accuracy (average over the left-out sets): 44 %.** This is the number the app shows for the tomato model.

Bangladesh healthy-or-not (never trained on, in every run): bangladesh_hossain_field: new 0.93, old 0.613; bangladesh_rachin_field: new 0.929, old 0.613; netrokona_field: new 0.937, old 0.613; pakistan_field: new 0.878, old 0.613; plantdoc_web: new 0.915, old 0.613
