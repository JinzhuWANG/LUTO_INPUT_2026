# Feed rations of the food demand model

`Feed_rations_AUS.xlsx` gives the feed conversion ratio of each livestock product (sheet `FCR`) and how the feed is split
among commodities (sheet `Composition`). The processing script uses them to compute the beef crop feed per tonne that
the food demand model already counts, so that only the extra feed of feedlot cattle is added.

## How it was obtained (copied from a private repository)

| Field | What |
|---|---|
| Repository | au.food.demand (private), the food demand model of the LUTO team |
| File | `Feed_module/Feed_rations_AUS.xlsx`, last changed in commit `2ccb8a1` (2023-12-22, Michalis Hadjikakou) |
| Copy used | branch `xinhao`, commit `c3a5280` (2026-03-11) |
| Size and sha256 | 17,751 bytes, `80f09fc83ba7533fc292265d11101b8398fa601bffdeba7b76bd081803fe9dda` |
| Can it be shared? | no, it belongs to a private repository; ask the repository owners before sharing it outside the team |

Run `python copy_FoodDemand_feed_rations.py /path/to/au.food.demand`. The script checks the sha256 above.
