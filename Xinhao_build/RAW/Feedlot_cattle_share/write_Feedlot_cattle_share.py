"""Write the hand-compiled feedlot cattle series to feedlot_cattle_share.csv, next to this script.

The values are typed in from the sources listed in README.md. Nothing can be downloaded, so this script is the
record of the numbers, and README.md says where each column comes from.
"""
from pathlib import Path
import pandas as pd

# Cattle on feed (head), ALFA and MLA quarterly feedlot surveys, 1996-2025
FEEDLOT_HEAD = {
    1996: 220000, 1997: 260000, 1998: 330000, 1999: 370000, 2000: 490000, 2001: 580000, 2002: 640000,
    2003: 710000, 2004: 730000, 2005: 820000, 2006: 870000, 2007: 760000, 2008: 670000, 2009: 680000,
    2010: 710000, 2011: 750000, 2012: 740000, 2013: 780000, 2014: 890000, 2015: 950000, 2016: 950000,
    2017: 940000, 2018: 1040000, 2019: 1160000, 2020: 1080000, 2021: 1120000, 2022: 1220000,
    2023: 1241995, 2024: 1412016, 2025: 1538250,
}

# Mean cattle on feed over the four quarters as a share of the ABS beef cattle herd at 30 June (%), 2005-2024
FEEDLOT_SHARE_PCT = {
    2005: 2.993448832, 2006: 3.224167607, 2007: 2.697157709, 2008: 2.427415254, 2009: 2.638308551,
    2010: 2.83266584, 2011: 2.703190004, 2012: 2.704179349, 2013: 2.821993961, 2014: 3.117485935,
    2015: 3.572668318, 2016: 3.339503754, 2017: 3.668430112, 2018: 3.891641129, 2019: 4.363652,
    2020: 4.1007007, 2021: 4.230847465, 2022: 4.388109456, 2023: 4.464715645, 2024: 5.004877969,
}

df = pd.DataFrame({'year': list(FEEDLOT_HEAD)})
df['cattle_on_feed_head'] = df.year.map(FEEDLOT_HEAD)
df['share_of_national_herd_pct'] = df.year.map(FEEDLOT_SHARE_PCT)
df.to_csv(Path(__file__).resolve().parent / "feedlot_cattle_share.csv", index=False)
print(df.to_string(index=False))
