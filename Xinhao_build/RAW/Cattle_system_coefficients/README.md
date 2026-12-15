# Coefficients of the three feedlot systems

`write_Cattle_system_coefficients.py` writes `cattle_system_coefficients.csv`, one row per parameter and system, with
the source of each row in the `source` column. The systems are short-, mid- and long-fed feedlot cattle (`short`,
`mid`, `long`). A row marked `feedlot` holds a value shared by the three, and a row marked `grass` a constant of LUTO2.

## Sources

| Parameters | Source |
|---|---|
| final and entry liveweight, mortality, days on feed | Wiedemann, S. G., Davis, R. J., McGahan, E. J., Murphy, C. M. & Redding, M. R. (2017). Resource use and greenhouse gas emissions from grain-finishing beef cattle in seven Australian feedlots: a life cycle assessment. *Animal Production Science* 57, 1149-1162. Means of Table 1 |
| GHG of the feedlot stage | the same paper, Table 9, feedlot gate-to-gate emissions per kg of liveweight gain, excluding land use (4.6, 5.2 and 9.5 kg CO2-e for short-, mid- and long-fed cattle) |
| enteric and manure shares of the feedlot-stage GHG | the same paper, Results, emissions by subsystem (enteric methane 48 %, manure 23 %, ration production 26 %, feedlot operations 3 %) |
| share of head on feed by system | Condon, J. (2025), Beef Central, segmented days-on-feed data. Read as shares of the cattle on feed at one time |
| DSE per head, grass-fed factor | LUTO2, `luto/economics/agricultural/quantity.py`, `get_yield_pot` |

The paper gives the subsystem shares for all feedlots together, so they are applied to each system. Ration production
is left out of the feedlot emissions because LUTO2 counts the emissions of the crop land that grows the extra feed.
Feedlot operations (energy) are also left out, and would add 3 / 71 = 4.2 % to the feedlot emissions.

Earlier versions of this table also held cradle-to-gate GHG and water, cost and revenue per kg carcass weight and
meat yields. The feedlot module no longer scales the beef land uses, so these rows were removed.
