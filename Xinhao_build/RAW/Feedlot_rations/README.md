# Feedlot finishing rations

`write_Feedlot_rations.py` writes `feedlot_rations.csv`, one row per feed ingredient.

| Column | What |
|---|---|
| `luto_commodity` | the LUTO2 commodity the ingredient belongs to |
| `ingredient` | feed ingredient |
| `multiplier` | fraction of the ingredient that is a LUTO2 commodity grown for feed (0.325 for silage) |
| `byproduct` | 1 if the ingredient is a by-product of another crop (counted as 0 feed demand) |
| `short_fed`, `mid_fed`, `long_fed` | kg of the ingredient per head per day on feed |

The commodity names differ in case from the groups of `Feed_rations_AUS.xlsx` in the food demand model (for example
`Winter cereals` and `Winter Cereals`). The processing script matches them without regard to case and stops if a
commodity has no group, so the feedlot grain is not dropped as it was in the Ag2050 runs.

## How it was obtained (compiled by hand)

| Field | What |
|---|---|
| Who compiled it | Xinhao Pan, Deakin University |
| Earlier location | `myCode/Ag2050/0_original_data/Cattle_feed_parameter.xlsx` (18,041 bytes, sha256 `89842a5731d986a145b072feac08927a1d8eb36547584bcedfc4d3498251cee3`), xinhaopan/luto-2.0, branch `paper3`, commit `e437ad2` (2026-11-10) |
| Source of the rations | Wiedemann et al. (2017), *Animal Production Science* 57, 1149-1162. Each value is the commodity purchase per tonne of ration in Table 5 multiplied by the mean dry matter intake in Table 1 (9.0, 10.7 and 10.1 kg per head per day for short-, mid- and long-fed cattle) and divided by 1,000 |
| Can it be shared? | Yes |

## Known problems

- [!] Sorghum for mid- and long-fed cattle repeats the wheat values (3.16506 and 3.12393). Table 5 gives 289.4 and
  157.3 kg per tonne, which would give 3.09658 and 1.58873. Short-fed sorghum (2.8008) and all other values match.
- Table 5 is on an as-fed basis, while the intake in Table 1 is on a dry matter basis, so the rations mix the two bases.
