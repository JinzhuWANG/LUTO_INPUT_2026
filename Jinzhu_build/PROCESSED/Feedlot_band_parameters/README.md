# Feedlot performance per days-on-feed band

`process_Feedlot_band_parameters.py` writes `feedlot_band_parameters.csv`: one row per band and parameter, with the
source (paper, table, page).

| Band | Days | ADG kg/head/day | Mortality | Source |
|---|---|---|---|---|
| <100 | 69 | 1.754 = (468 - 347) / 69 | 0.008 | Wiedemann et al. 2017 Table 1 p.1151, domestic short-fed (n = 5) |
| 100-199 | 125 | 1.848 = (652 - 421) / 125 | 0.007 | same, export mid-fed (n = 4) |
| 200-299 | 265 (**assumed**) | 1.079 = (709.4 - 438.5) / 251 | 0.014 (**placeholder**) | Herd et al. 2011 Table 1 p.75, Angus 251 d, n-weighted over 68 / 72 / 68 head; days and mortality not from a source |
| 300+ | 346 | 0.991 = (784 - 441) / 346 | 0.021 | Wiedemann et al. 2017 Table 1, export long-fed (n = 1) |

ADG is computed from each table's own weights. Wiedemann's Table 1 prints 1.75 / 1.84 / 0.99.

Wiedemann et al. 2017 is closed access: its values are transcribed here from a copy the user obtained. Herd et al.
2011 is open: `RAW/Feedlot_performance_papers/Herd_08.pdf`.
