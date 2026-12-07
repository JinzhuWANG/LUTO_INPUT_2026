# CSIRO livestock map (PROFIT MAP update), delivered 10 September 2021

CSIRO's map of beef, dairy and sheep heads on every ~1 km pasture pixel of Australia. It is the source of the livestock
land uses of LUTO's 2010 base map (which cells are livestock, and of which type), and through that map it still sets
where livestock sit on natural land in Nick's 2020-21 map (natural grazing keeps its 2010 footprint).

## How it was obtained (not public; copied by hand)

- **Made by** Dr Javier Navarro and Dr Raymundo (Ray) Marcos Martinez, CSIRO Agriculture & Food, in a project funded by
  Deakin University and ClimateWorks Australia (Prof. Brett Bryan's LUTO team at Deakin), extending the national
  agricultural profit map method of Marinoni and Navarro.
- **Delivered to** Brett Bryan's team by CSIRO directly. The team filed CSIRO's deliveries by date under
  `N:\Data-Master\Profit_map\From_CSIRO\<yyyymmdd>\`; this one is `20210910` (the CSV is dated 10 Sep 2021, the 7z and the
  variable notes 13 Sep 2021). The user guide sits in `N:\Data-Master\Profit_map\Documentation\` (dated 2 Dec 2021).
- **Not publicly available.** It is a project deliverable, not a CSIRO data collection: Research Data Australia lists
  CSIRO's earlier published profit maps (2005-06, 2010-11 rasters, Marinoni and Navarro Garcia), not this livestock map
  or its user guide (checked 2026-12-01). No licence is recorded with the delivery: treat it as provided to the project,
  and ask CSIRO before sharing it outside the team.
- **Copied here by hand** on 2026-12-01 from `N:\Data-Master\Profit_map\` (read only), byte for byte (sha256 below, equal
  to the source). Not copied: `lmap.h5` in the same folder, a trimmed copy the old `script_2_assemble_agricultural_data.py`
  made from the CSV (not CSIRO's file).
- **A later delivery was not used:** CSIRO sent a new livestock map in December 2024 (`From_CSIRO\20241114`). The old
  script 2 kept the 2021 map: the new one maps livestock "too extensive[ly]" and "overestimated livestock numbers" with
  the pasture utilisation method.

## Files

| File | What | Bytes | sha256 |
|---|---|---|---|
| `lmap_10092021.7z` | the map as delivered (7z archive) | 154,923,554 | `e5e57fc7bf441465060a52ce4e5eb517cf80f779c4ff9a996851b0b25dd0e47c` |
| `lmap.csv` | the map as a CSV table, one row per pasture pixel (X, Y in degrees; read by the old script 2) | 4,708,689,073 | `ea3b31cc83504f90b3f2e0c9f333478d47c1352f9285e8a63f591027c6f73c3f` |
| `lmap_variable_names_description.docx` | CSIRO's description of every column | 29,763 | `9d97077c792510dc7575f812328eb79a4255cd85726643aa0fcb9e6e69693a99` |
| `Userguide_LUF_Ag_datasets.docx` | the user guide: Navarro, J., Marcos Martinez, R. (2021) *Estimating long-term profits, fertiliser and pesticide use baselines in Australian agricultural regions. User Guide.* CSIRO, Australia (November 2021); section 4 is the livestock mapping | 4,147,067 | `e3c17b0d74ce3c767ba5f3849d3e25887439b197521a78b27d5d704fce462d06` |

## How CSIRO placed the livestock (user guide, section 4)

- **Head:** ABS AgStats, the mean of 2005, 2010 and 2015, by SA2 (the PFE table).
- **Pixels:** the pasture pixels of ABARES' national land use map (native pasture, open grazing, sown pasture), ~1.1 km.
- **Capacity of a pixel:** heads = pur x `kgDMhayr` x `ha_pixel` x irrigation factor / (DSE per head x 365 x grass-fed
  factor); `kgDMhayr` = AussieGRASS mean pasture growth 2005-2015; pur = safe pasture utilisation rate x the SA4 feed
  requirement factor (total DSE to place / feed available in the SA4).
- **Allocation:** mainly by SA4 (SA2s are small and ABS over-reports head in towns), zooming into SA2s in the large inland
  SA4s. Dairy first, then beef, then sheep; within each unit, pixels ranked from the highest QDAF stocking rate (dairy:
  first by the dairy pasture area from CLUM); every pixel filled to capacity until the head run out; the rest stay
  unstocked. Where the head do not fit, a head adjustment factor (< 2) raises the density.

## Who reads it

- The old `script_2_assemble_agricultural_data.py` (github.com/JinzhuWANG/LUTO_2.0_input_data_Scripts): `SPREAD_id_mapped`
  (31 dairy, 32 beef, 33 sheep) per cell, joined on X / Y rounded to 0.01 degree; `feed_req_factor` averaged per SA2 as
  `FEED_REQ`; costs and water per head.
- The 2010 LUTO map stocks 156.9 Mha of the 415 Mha NLUM 2010-11 grazing; the rest is Unallocated land.
- Record of the method and of its use: `doc/L2_2010_livestock_method.md` in `jinzhu_inspect_code/Move_base_to_2020`.
