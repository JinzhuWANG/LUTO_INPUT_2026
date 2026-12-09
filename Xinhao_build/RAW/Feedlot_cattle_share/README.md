# Cattle on feed and their share of the national herd

`write_Feedlot_cattle_share.py` writes `feedlot_cattle_share.csv` with three columns.

| Column | Years | What |
|---|---|---|
| `year` | 1996 to 2025 | calendar year |
| `cattle_on_feed_head` | 1996 to 2025 | cattle in Australian feedlots (head) |
| `share_of_national_herd_pct` | 2005 to 2024 | mean cattle on feed over the four quarters as a percentage of the national beef cattle herd at 30 June |

## How it was obtained (compiled by hand)

| Field | What |
|---|---|
| Who compiled it | Xinhao Pan, Deakin University |
| Earlier location | `myCode/Ag2050/0_original_data/Cattle_number.xlsx` (head on feed, 9,390 bytes, sha256 `bcf0135ce00e032b6e4ba5ecff017bb02b78eff17bafbee1b43cf4bdb780c2de`) and the share hard-coded in `myCode/Ag2050/1_Scripts/5_Feedlots_percent.py`, both in xinhaopan/luto-2.0, branch `paper3`, commit `e437ad2` (2026-11-10) |
| Source of head on feed | National Accredited Feedlot Survey, run each quarter since 1990 by the Australian Lot Feeders' Association (ALFA) and Meat & Livestock Australia (MLA) (ALFA, Feedlot industry figures, https://www.feedlots.com.au/resources/figures; MLA, Lot feeding brief). The same sources are cited for the feedlot numbers in Table S12 of the Paper 3 supplement. For 2024 the four quarterly counts in the MLA lot feeding briefs (1,354,747, 1,418,192, 1,424,392 and 1,450,481 head from the March to the December quarter) average 1,411,953 head, 63 head fewer than the value here. [!] The values for 1996 to 2022 are rounded to 10,000 head, and the quarter or average behind them and behind the 2025 value is not recorded. The processing reads only the share |
| Source of the national herd | Australian Bureau of Statistics (ABS), Australian Agriculture: Livestock, 2023-24, released 12 June 2025, datacube Cattle herd series 2005 to 2024, Table 1 (cattle herd at 30 June, experimental estimates), row Australia, `Beef cattle - Total (no.)`, https://www.abs.gov.au/statistics/industry/agriculture/australian-agriculture-livestock/2023-24. The share is the mean of the four quarterly counts of cattle on feed divided by this herd. For 2024, 1,411,953 head divided by 28,211,537 head gives 5.004877969%, the value in the script. For every year from 2005 to 2024 the share times the herd is a multiple of 0.25 head, as a mean of four counts is, and for 2023 a herd of 27,818,009 gives exactly 1,241,995 head, the value of `cattle_on_feed_head`. The 2022-23 release (12 July 2024) gives 27,816,186 head for 2023 and does not reproduce the 2023 share. For 2005 to 2022 the head column is not the numerator of the share. For 2010, for example, the share times the herd gives 751,304.25 head, against 710,000 in the head column. Section 2.3 of the Paper 3 supplement attributes the shares to MLA and ALFA (its references 39 to 41) and does not name the herd |
| Can it be shared? | Yes. The numbers are compiled from published survey totals and ABS herd estimates |

The values are typed into the script exactly as in the earlier files, so the script is the record of the numbers.

## Note

The head on feed are the cattle in feedlots at one time (standing stock). The cattle finished in a year are about two
to four times as many (MLA feedlot survey, June quarter 2024).
