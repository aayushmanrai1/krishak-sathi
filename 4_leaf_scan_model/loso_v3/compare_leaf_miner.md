# Leaf miner in or out? Both models tested on every photo of each left-out set

| Left-out set | photos | model | right | "likely" | right when "likely" | wrong book link when "likely" | answer was "leaf miner" | leaf-miner photos found |
|---|---|---|---|---|---|---|---|---|
| bangladesh_hossain_field | 2044 | with leaf miner | 29 % | 21 % | 54 % | 5 % | 50 % | 56 % |
| bangladesh_hossain_field | 2044 | without leaf miner | 27 % | 38 % | 37 % | 11 % | 0 % | 0 % |
| bangladesh_rachin_field | 2083 | with leaf miner | 42 % | 13 % | 54 % | 5 % | 19 % | 26 % |
| bangladesh_rachin_field | 2083 | without leaf miner | 38 % | 33 % | 48 % | 13 % | 0 % | 0 % |
| netrokona_field | 1938 | with leaf miner | 54 % | 37 % | 94 % | 1 % | 15 % | – |
| netrokona_field | 1938 | without leaf miner | 65 % | 57 % | 78 % | 1 % | 0 % | – |
| pakistan_field | 550 | with leaf miner | 50 % | 7 % | 87 % | 0 % | 1 % | – |
| pakistan_field | 550 | without leaf miner | 54 % | 30 % | 69 % | 1 % | 0 % | – |
| plantdoc_web | 686 | with leaf miner | 39 % | 32 % | 59 % | 2 % | 3 % | – |
| plantdoc_web | 686 | without leaf miner | 43 % | 43 % | 57 % | 3 % | 0 % | – |

- **with leaf miner**: new-place accuracy over all 5 left-out sets **43 %**; over the first three sets (Netrokona, Pakistan, PlantDoc) 48 %; wrong book link when "likely", average 2.5 %.
- **without leaf miner**: new-place accuracy over all 5 left-out sets **46 %**; over the first three sets (Netrokona, Pakistan, PlantDoc) 54 %; wrong book link when "likely", average 5.7 %.
