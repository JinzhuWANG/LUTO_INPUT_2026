# Xinhao_build

Feedlot coefficients for LUTO2, built for the feedlot module of luto-2.0 (pull request 255). The weight that cattle
gain in feedlots grows on grain and hay bought off the farm, not on the beef land uses of LUTO2. The module therefore
supplies the beef meat that this weight gain adds off the land, as LUTO2 does for pork, chicken, eggs and aquaculture,
adds the crop feed it eats to the crop demand, and adds the enteric and manure emissions of the feedlot stage to the
off-land emissions.

## LUTO layer supplied

| Dataset | Goes under | LUTO input |
|---|---|---|
| `PROCESSED/Feedlot_coefficients/feedlot_coefficients.csv` | **Layer 5. Tables that are not spatial** | copy to `input/feedlot_coefficients.csv` of luto-2.0, read when `FEEDLOT_LEVEL` is not `'off'` |

## Quick start

```bash
conda activate luto_input_2026   # statsmodels 0.14.4 (0.15 fails on the ETS forecast)

# 1. Fill RAW (each script writes next to itself)
python Xinhao_build/RAW/Feedlot_cattle_share/write_Feedlot_cattle_share.py
python Xinhao_build/RAW/Feedlot_rations/write_Feedlot_rations.py
python Xinhao_build/RAW/Cattle_system_coefficients/write_Cattle_system_coefficients.py
python Xinhao_build/RAW/FoodDemand_feed_rations/copy_FoodDemand_feed_rations.py /path/to/au.food.demand
python Xinhao_build/RAW/LUTO_2010_livestock_inputs/copy_LUTO_2010_livestock_inputs.py /path/to/LUTO2/input

# 2. Build the table (needs more memory than a login node gives, for the livestock layers)
python Xinhao_build/PROCESSED/Feedlot_coefficients/process_Feedlot_coefficients.py
```

## RAW datasets

| Folder | What | How it is obtained | Public |
|---|---|---|---|
| `Feedlot_cattle_share/` | cattle on feed (head), 1996 to 2025, and their share of the national beef cattle herd, 2005 to 2024 | compiled by hand from the feedlot survey and ABS herd estimates, typed into the script | yes |
| `Feedlot_rations/` | daily feedlot ration of 13 ingredients for short-, mid- and long-fed cattle | compiled by hand, typed into the script | yes |
| `Cattle_system_coefficients/` | liveweights, days on feed, mortality and feedlot-stage emissions per system | values from published sources, typed into the script with the source of each row | yes |
| `FoodDemand_feed_rations/` | `Feed_rations_AUS.xlsx` of the food demand model | copied from the au.food.demand repository | no, the repository is private |
| `LUTO_2010_livestock_inputs/` | livestock layers of the LUTO2 2010-base input data | copied from the LUTO2 input folder | no |

## What the processing does

`process_Feedlot_coefficients.py` runs six steps, written out at the top of the script. All tonnes of beef are
dressed (carcass) weight, the basis of the food demand model, and liveweight is converted with the ratio of dressed
weight to liveweight for beef in the demand model (`LW_DW` = 0.5 in `Feed_rations_AUS.xlsx`).

1. **Feedlot share.** The share of the national beef cattle herd on feed at one time (2005 to 2024) is projected to
   2100 with an exponential smoothing model with additive damped trend, ETS(A,Ad,N). The four levels are the lower
   bound of the 95 % prediction interval (Low), the mean forecast (Medium), the upper bound of the 80 % interval
   (High) and the upper bound of the 95 % interval (Very_High).
2. **Annual turnoff.** Cattle on feed are a standing stock. Each feedlot place turns off 365 / days on feed head a
   year (5.3, 2.9 and 1.1 for short-, mid- and long-fed cattle), less mortality. The grazing herd turns off `F1` head
   per head a year (LUTO2 livestock layers, weighted by herd, 0.406), and the feeder cattle that enter feedlots are
   taken out of this turnoff.
3. **Feedlot weight-gain share.** The dressed weight that cattle gain in feedlots, divided by all beef finished in the
   year, is the share of beef meat grown on feedlot feed (8.8 % in 2010, 13.0 % in 2021 and 19.2 % in 2050 at
   Medium). Grass-finished beef uses `Q1` of the LUTO2 livestock layers (239.2 kg dressed weight per head, weighted
   by turnoff).
4. **Off-land share.** The base-year beef yields of LUTO2 are observed and already contain the feedlot gain of that
   year, so only the change after the base year is supplied off the land. The off-land share of beef meat demand is
   (g - g_base) / (1 - g_base), where g is the share of step 3. It is 0 in and before the base year, and a level that
   falls below its base-year share is held at that share, so the off-land share is never negative.
5. **Feed.** Off-land beef eats the feedlot ration in place of the beef feed that the demand model counts for it. The
   extra feed per tonne of off-land beef is the ration per tonne of dressed weight gain minus the beef feed per tonne
   of the demand model (`FCR` x `Crop_fraction` / `LW_DW`, split by its feed composition). Under `FEED_EFFICIENCY`
   High the demand model value falls linearly from BAU in 2010 to High in the convergence year, as in the demand
   model. Cotton (cottonseed) and winter legumes get negative values because the beef feed of the demand model holds
   more of them than the feedlot rations do.
6. **Emissions.** The feedlot stage emits 4.6, 5.2 and 9.5 kg CO2-e per kg of liveweight gain (short-, mid-, long-fed),
   of which 48 % is enteric methane and 23 % manure. Weighted by weight gain and converted to dressed weight, this is
   5.20 kg CO2-e of enteric methane and 2.49 kg CO2-e of manure emissions per kg of off-land beef.

## Output

`feedlot_coefficients.csv`, long format, 2010 to 2100.

| Column | Values |
|---|---|
| `BASE_YEAR` | 2010, 2021 (the module reads the rows of `YR_CAL_BASE`) |
| `LEVEL` | Low, Medium, High, Very_High |
| `FEED_EFFICIENCY` | BAU, High (the food demand setting) |
| `CONVERGENCE` | 2050, 2100 (the food demand setting) |
| `YEAR` | 2010 to 2100 |
| `TYPE` | `beef_offland`, `feed` or `ghg` |
| `ITEM` | `beef meat` for `beef_offland`, the LUTO commodity for `feed`, the emission type and gas for `ghg` |
| `VALUE` | fraction of beef meat demand, t of feed per t of off-land beef, or t CO2-e per t of off-land beef |
| `UNIT` | unit of `VALUE` |

`beef_offland` and `ghg` do not depend on `FEED_EFFICIENCY` or `CONVERGENCE` and are repeated across them, so one
filter selects a full set. `feedlot_coefficients.png` plots the share on feed, the share of beef finished in
feedlots, the off-land share and the extra summer cereals per tonne of beef.

The script asserts that no `VALUE` is missing, that no key is repeated, that the off-land share is 0 in and before
each base year and that it is never negative.

## Levels and the Ag2050 scenarios

The Ag2050 Scenarios Report gives no feedlot share. It mentions feedlots only in the Regional Ag capitals scenario
(livestock are cycled between extensive systems and feedlots) and the System decline scenario (more livestock are
brought into feedlots). The levels are therefore prediction intervals of the observed trend, and a study chooses the
level that fits its scenario narrative.

## Checks and open items

- **Turnoff against the feedlot survey.** With the cattle on feed of the head column, step 2 gives 2.30 million head
  turned off in 2012 and 3.86 million in 2023. MLA reports 2,567,461 head for 2011-12 and 2,782,276 for 2022-23
  (Lot feeding brief, August 2024, Table 4), so the turnoff is 10 % low in 2012 and 39 % high in 2023. The share of
  head by system (Condon 2025) and the days on feed (Wiedemann et al. 2017) are fixed over time, so the turnover per
  place cannot follow the survey. The turnoff is not calibrated to the survey.
- **Share on feed before 2023.** The shares of 2005 to 2022 cannot be traced to the quarterly survey counts (see
  `RAW/Feedlot_cattle_share/README.md`).
- **Grazing turnoff and yield.** `F1` and `Q1` come from the 2010-base livestock layers. They will move to the
  2020-21 layers once the livestock economics of this repository are built.
