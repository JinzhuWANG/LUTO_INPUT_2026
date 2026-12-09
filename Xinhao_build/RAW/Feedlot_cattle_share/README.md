# Cattle on feed and their share of the national herd

`write_Feedlot_cattle_share.py` writes `feedlot_cattle_share.csv` with three columns.

| Column | Years | What |
|---|---|---|
| `year` | 1996 to 2025 | calendar year |
| `cattle_on_feed_head` | 1996 to 2025 | cattle in Australian feedlots (head) |
| `share_of_national_herd_pct` | 2005 to 2024 | cattle on feed as a percentage of the national cattle herd |

## How it was obtained (compiled by hand)

| Field | What |
|---|---|
| Who compiled it | Xinhao Pan, Deakin University |
| Earlier location | `myCode/Ag2050/0_original_data/Cattle_number.xlsx` (head on feed, 9,390 bytes, sha256 `bcf0135ce00e032b6e4ba5ecff017bb02b78eff17bafbee1b43cf4bdb780c2de`) and the share hard-coded in `myCode/Ag2050/1_Scripts/5_Feedlots_percent.py`, both in xinhaopan/luto-2.0, branch `paper3`, commit `e437ad2` (2026-11-10) |
| Source of head on feed | National Accredited Feedlot Survey, run each quarter since 1990 by the Australian Lot Feeders' Association (ALFA) and Meat & Livestock Australia (MLA) (ALFA, Feedlot industry figures, https://www.feedlots.com.au/resources/figures; MLA, Lot feeding brief). The same sources are cited for the feedlot numbers in Table S12 of the Paper 3 supplement. [!] The quarter used for each year is not recorded |
| Source of the national herd | Section 2.3 of the Paper 3 supplement states that the shares were obtained from industry statistics published by MLA and ALFA (its references 39 to 41). [!] The MLA publication that gives the shares or the herd is not recorded, and the MLA lot feeding briefs and ALFA survey releases checked do not print it. Head on feed divided by the share gives 25.07 million head in 2010 and 28.45 million in 2016. FAOSTAT cattle stocks for Australia (26.73 and 24.97 million head) do not reproduce the series in any year or with a one-year lag |
| Can it be shared? | Yes. The numbers are compiled from published survey totals |

The values are typed into the script exactly as in the earlier files, so the script is the record of the numbers.

## Note

The head on feed are the cattle in feedlots at one time (standing stock). The cattle finished in a year are about two
to four times as many (MLA feedlot survey, June quarter 2024).
