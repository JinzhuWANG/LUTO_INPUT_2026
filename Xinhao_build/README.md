# Xinhao_build

Feedlot coefficients for the beef land uses of LUTO2, built for the feedlot module of luto-2.0 (pull request 255).
Feedlot finishing raises the beef produced per head and changes its emissions, water use, cost and price, so the module
scales the beef matrices of LUTO2 by the share of cattle finished on feed and adds the feed grain those cattle eat to
the crop demand.

## LUTO layer supplied

| Dataset | Goes under | LUTO input |
|---|---|---|
| `PROCESSED/Feedlot_coefficients/feedlot_coefficients.csv` | **Layer 5. Tables that are not spatial** | new file, read by the feedlot module of luto-2.0 |

## Quick start

```bash
conda activate luto_input_2026   # also needs statsmodels 0.14 (0.15 fails on the ETS forecast)

# 1. Fill RAW (run each script from its own folder)
cd Xinhao_build/RAW/Feedlot_cattle_share        && python write_Feedlot_cattle_share.py
cd ../Feedlot_rations                           && python write_Feedlot_rations.py
cd ../Cattle_system_coefficients                && python write_Cattle_system_coefficients.py
cd ../FoodDemand_feed_rations                   && python copy_FoodDemand_feed_rations.py /path/to/au.food.demand
cd ../LUTO_2010_livestock_inputs                && python copy_LUTO_2010_livestock_inputs.py /path/to/LUTO2/input
cd ../../..

# 2. Build the table (from the repository root)
python Xinhao_build/PROCESSED/Feedlot_coefficients/process_Feedlot_coefficients.py
```

## RAW datasets

| Folder | What | How it is obtained |
|---|---|---|
| `Feedlot_cattle_share/` | cattle on feed (head), 1996 to 2025, and their share of the national herd, 2005 to 2024 | compiled by hand from industry surveys, typed into the script |
| `Feedlot_rations/` | daily feedlot ration of 13 ingredients for short-, mid- and long-fed cattle | compiled by hand, typed into the script |
| `Cattle_system_coefficients/` | liveweights, days on feed, mortality, emissions, water, cost and price per system | values from published sources, typed into the script with the source of each row |
| `FoodDemand_feed_rations/` | `Feed_rations_AUS.xlsx` of the food demand model | copied from the private au.food.demand repository |
| `LUTO_2010_livestock_inputs/` | six livestock layers of the LUTO2 2010-base input data | copied from the LUTO2 input folder (not public) |

## What the processing does

`process_Feedlot_coefficients.py` runs five steps, written out at the top of the script.

1. The share of the national herd on feed (2005 to 2024) is projected to 2100 with an exponential smoothing model with
   additive damped trend, ETS(A,Ad,N). The four levels are the lower bound of the 95% prediction interval (Low), the
   mean forecast (Medium), the upper bound of the 80% interval (High) and the upper bound of the 95% interval
   (Very_High). No projected share falls below the observed 2010 share of 2.83%, and only Low reaches this floor,
   from 2039.
2. Head on feed is split into short-, mid- and long-fed cattle, and each system's share of beef is its share of head
   times its meat yield per head.
3. For emissions, water, cost and revenue, the beef-weighted mean intensity of the grass-finished and three feedlot
   systems is divided by the grass-finished intensity. The grass-finished cost and revenue per kg of meat come from
   the LUTO2 2010-base livestock layers, averaged over every natural and modified pasture cell.
4. The crop feed per tonne of beef of each system (backgrounding on pasture plus the feedlot ration) is weighted by
   meat share. The food demand model already counts a beef feed per tonne, so the extra feed is the weighted feed
   minus that value. Under the High feed efficiency setting the demand model's value falls linearly from BAU in 2010
   to its High value in the convergence year.
5. The base-year beef data of LUTO2 are observed and already contain the cattle on feed in that year. Each ratio is
   therefore divided by its base-year value and the extra feed has its base-year value subtracted, for base years
   2010 and 2021.

The ratios are written for both `Beef - modified land` and `Beef - natural land`.

## Output

`feedlot_coefficients.csv`, long format, 2010 to 2100.

| Column | Values |
|---|---|
| `BASE_YEAR` | 2010, 2021 (read the rows of `YR_CAL_BASE`) |
| `LEVEL` | Low, Medium, High, Very_High |
| `FEED_EFFICIENCY` | BAU, High (the food demand setting) |
| `CONVERGENCE` | 2050, 2100 (the food demand setting) |
| `YEAR` | 2010 to 2100 |
| `TYPE` | `cost`, `revenue`, `water`, `ghg` (ratios) or `feed` |
| `ITEM` | the beef land use for a ratio, the LUTO commodity (lower case) for feed |
| `VALUE` | ratio (1 in the base year) or extra feed in t per t of beef (0 in the base year) |
| `UNIT` | unit of `VALUE` |

`feedlot_coefficients_not_anchored.csv` holds the same values before step 5, for checking. The ratios do not depend
on `FEED_EFFICIENCY` or `CONVERGENCE` and are repeated across them so that one filter selects a full set.
`feedlot_coefficients.png` plots the share, the four ratios and the feed for each level.

No value is missing. The script asserts that no `VALUE` is NaN, that every ratio equals 1 in its base year and that
every feed value equals 0 in its base year.

## Open items

- [!] The national herd behind the share series of `Feedlot_cattle_share/` is not documented. Dividing head on feed
  by the share gives 25.07 million head in 2010, and FAOSTAT cattle stocks do not reproduce the series.
- [!] The source of the rations in `Feedlot_rations/` is not documented.
- [!] The head on feed are the cattle in feedlots at one time (standing stock), not the cattle finished in a year.
  The Australian Lot Feeders' Association and Meat & Livestock Australia (MLA) survey for the June quarter of 2024
  reports 1,418,192 head on feed and 2,782,276 head turned off in FY2023, so the share of beef from feedlots, and with
  it the effect of the module, is likely understated. The method is kept as in the published study for now.
- [!] The table numbers in Wiedemann et al. (2017) for entry liveweight and days on feed are not yet confirmed.
- All inputs here are compiled from published sources and can be shared.
- The grass-finished baseline uses the 2010-base `.h5` livestock layers. It will move to the 2020-21 layers once the
  livestock economics of this repository are built.
