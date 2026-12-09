# Tomato scan: leave-one-set-out (a whole photo set left out of training, then tested)

Temperature that fits each left-out set best: {'bangladesh_hossain_field': 1.3, 'bangladesh_pirojpur_field': 1.4, 'bangladesh_rachin_field': 1.15, 'ghana_ccmt_field': 1.6, 'netrokona_field': 1.0, 'pakistan_field': 0.95, 'pakistan_plantcity_field': 1.1, 'plantdoc_web': 1.4}. Final model uses the middle value: **1.23**.

| Left-out set | photos | model | right | "likely" | right when "likely" | "cannot tell" | wrong book link when "likely" |
|---|---|---|---|---|---|---|---|
| bangladesh_hossain_field | 2044 | new (temperature 1.15) | 36 % | 26 % | 67 % | 39 % | 5 % |
| bangladesh_hossain_field | – | old all-crops model | – | – | – | | |
| bangladesh_pirojpur_field | 666 | new (temperature 1.15) | 55 % | 45 % | 72 % | 28 % | 2 % |
| bangladesh_pirojpur_field | – | old all-crops model | – | – | – | | |
| bangladesh_rachin_field | 2083 | new (temperature 1.3) | 51 % | 22 % | 74 % | 44 % | 5 % |
| bangladesh_rachin_field | – | old all-crops model | – | – | – | | |
| ghana_ccmt_field | 3237 | new (temperature 1.15) | 33 % | 25 % | 64 % | 45 % | 5 % |
| ghana_ccmt_field | – | old all-crops model | – | – | – | | |
| netrokona_field | 1935 | new (temperature 1.3) | 63 % | 45 % | 92 % | 29 % | 1 % |
| netrokona_field | – | old all-crops model | – | – | – | | |
| pakistan_field | 511 | new (temperature 1.3) | 63 % | 30 % | 94 % | 37 % | 1 % |
| pakistan_field | – | old all-crops model | – | – | – | | |
| pakistan_plantcity_field | 1148 | new (temperature 1.3) | 54 % | 24 % | 79 % | 43 % | 2 % |
| pakistan_plantcity_field | – | old all-crops model | – | – | – | | |
| plantdoc_web | 679 | new (temperature 1.15) | 51 % | 41 % | 73 % | 32 % | 4 % |
| plantdoc_web | – | old all-crops model | – | – | – | | |

**New-place accuracy (average over the left-out sets): 51 %.** This is the number the app shows for the tomato model.

Bangladesh healthy-or-not (never trained on, in every run): bangladesh_hossain_field: new 0.893, old None; bangladesh_pirojpur_field: new 0.965, old None; bangladesh_rachin_field: new 0.914, old None; ghana_ccmt_field: new 0.879, old None; netrokona_field: new 0.925, old None; pakistan_field: new 0.842, old None; pakistan_plantcity_field: new 0.824, old None; plantdoc_web: new 0.812, old None
