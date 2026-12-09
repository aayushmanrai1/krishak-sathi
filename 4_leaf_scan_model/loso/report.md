# Tomato scan: leave-one-set-out (a whole photo set left out of training, then tested)

Temperature that fits each left-out set best: {'netrokona_field': 2.0, 'pakistan_field': 1.35, 'plantdoc_web': 1.7}. Final model uses the middle value: **1.7**.

| Left-out set | photos | model | right | "likely" | right when "likely" | "cannot tell" | wrong book link when "likely" |
|---|---|---|---|---|---|---|---|
| netrokona_field | 1945 | new (temperature 1.52) | 39 % | 14 % | 54 % | 52 % | 0 % |
| netrokona_field | 1945 | old all-crops model | 20 % | 17 % | 33 % | | |
| pakistan_field | 550 | new (temperature 1.85) | 45 % | 8 % | 85 % | 63 % | 0 % |
| pakistan_field | 550 | old all-crops model | 22 % | 15 % | 36 % | | |
| plantdoc_web | 686 | new (temperature 1.68) | 45 % | 18 % | 71 % | 47 % | 1 % |
| plantdoc_web | 686 | old all-crops model | 24 % | 25 % | 36 % | | |

**New-place accuracy (average over the left-out sets): 43 %.** This is the number the app shows for the tomato model.

Bangladesh healthy-or-not (never trained on, in every run): netrokona_field: new 0.928, old 0.613; pakistan_field: new 0.915, old 0.613; plantdoc_web: new 0.866, old 0.613
