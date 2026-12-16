# Beef cattle herd at 30 June

`process_ABS_cattle_herd_2024-25.py` reads Table 1 of the ABS cube, row Australia, 'Beef cattle - Total (no.)'.
- The cube labels years as financial years: '2009-10' is the herd at 30 June 2010, written as YEAR 2010.
- Output: `abs_beef_cattle_herd.csv` (YEAR, ITEM, VALUE, UNIT = head, 2005-2025) and `abs_beef_cattle_herd.png`.
- Used in step 1 of `PROCESSED/Feedlot_gain_share/` (the denominator of the on-feed share).
