# Coefficients of the four beef finishing systems

`write_Cattle_system_coefficients.py` writes `cattle_system_coefficients.csv`, one row per parameter and system, with
the source of each row in the `source` column. The systems are grass-finished (`grass`) and short-, mid- and
long-fed feedlot cattle (`short`, `mid`, `long`).

## Sources

| Parameters | Source |
|---|---|
| final and entry liveweight, mortality, days on feed, GHG and water of the feedlot systems | Wiedemann, S. G., Davis, R. J., McGahan, E. J., Murphy, C. M. & Redding, M. R. (2017). Resource use and greenhouse gas emissions from grain-finishing beef cattle in seven Australian feedlots: a life cycle assessment. *Animal Production Science* 57, 1149-1162. Entry and exit liveweight, days on feed and mortality are the means of Table 1 (also Table 2), and GHG (9.9, 9.4 and 10.6 kg CO2-e per kg LW) and water (296, 308 and 206 L per kg LW) are the cradle-to-gate results in the text, excluding land use and direct land use change |
| GHG and water of grass-finished cattle | back-calculated from the grass-finished comparison in the Discussion of Wiedemann et al. (2017) |
| share of head on feed by system | Condon, J. (2025), Beef Central, segmented days-on-feed data |
| cost per kg carcass weight | Beef Central trading budgets of 5 June 2024 and 19 June 2025 |
| revenue per kg carcass weight | Beef Central reports of 10 February 2022, 16 November 2022 and 13 March 2025 |
| boneless meat per kg carcass weight | MLA final report B.CCH.2072 |
| retail meat per kg liveweight | Supplementary Section 2.3 of the Ag2050 study (Pan et al.) |
| meat yield per head of grass-finished cattle | mean of `Q1` for beef in the LUTO2 2010-base `agec_lvstk.h5` |
| DSE per head, grass-fed factor | LUTO2, `luto/economics/agricultural/quantity.py`, `get_yield_pot` |

The values were used in the same form in the Ag2050 study (xinhaopan/luto-2.0, branch `paper3`, commit `e437ad2`,
`myCode/Ag2050/1_Scripts/12` to `16`). They are short factual values from published sources, typed into the script.
