# Tomato scan: leave-one-set-out (a whole photo set left out of training, then tested)

Temperature that fits each left-out set best: {'bangladesh_hossain_field': 1.65, 'bangladesh_pirojpur_field': 1.8, 'bangladesh_rachin_field': 1.55, 'ghana_ccmt_field': 2.35, 'netrokona_field': 1.25, 'pakistan_field': 1.2, 'plantdoc_web': 1.7}. Final model uses the middle value: **1.65**.

| Left-out set | photos | model | right | "likely" | right when "likely" | "cannot tell" | wrong book link when "likely" |
|---|---|---|---|---|---|---|---|
| bangladesh_hossain_field | 2044 | new (temperature 1.62) | 36 % | 5 % | 46 % | 63 % | 2 % |
| bangladesh_hossain_field | 1555 | old all-crops model | 6 % | 13 % | 4 % | | |
| bangladesh_pirojpur_field | 666 | new (temperature 1.6) | 42 % | 15 % | 68 % | 49 % | 0 % |
| bangladesh_pirojpur_field | 666 | old all-crops model | 7 % | 6 % | 5 % | | |
| bangladesh_rachin_field | 2083 | new (temperature 1.67) | 43 % | 12 % | 64 % | 56 % | 4 % |
| bangladesh_rachin_field | 1276 | old all-crops model | 9 % | 8 % | 11 % | | |
| ghana_ccmt_field | 3237 | new (temperature 1.6) | 27 % | 13 % | 68 % | 55 % | 3 % |
| ghana_ccmt_field | 3237 | old all-crops model | 31 % | 15 % | 37 % | | |
| netrokona_field | 1938 | new (temperature 1.67) | 60 % | 36 % | 89 % | 35 % | 1 % |
| netrokona_field | 1938 | old all-crops model | 20 % | 17 % | 33 % | | |
| pakistan_field | 511 | new (temperature 1.67) | 53 % | 12 % | 88 % | 59 % | 0 % |
| pakistan_field | 511 | old all-crops model | 22 % | 14 % | 36 % | | |
| plantdoc_web | 679 | new (temperature 1.6) | 46 % | 17 % | 72 % | 49 % | 1 % |
| plantdoc_web | 679 | old all-crops model | 24 % | 25 % | 37 % | | |

**New-place accuracy (average over the left-out sets): 44 %.** This is the number the app shows for the tomato model.

Bangladesh healthy-or-not (never trained on, in every run): bangladesh_hossain_field: new 0.842, old 0.613; bangladesh_pirojpur_field: new 0.942, old 0.613; bangladesh_rachin_field: new 0.786, old 0.613; ghana_ccmt_field: new 0.82, old 0.613; netrokona_field: new 0.874, old 0.613; pakistan_field: new 0.78, old 0.613; plantdoc_web: new 0.762, old 0.613
