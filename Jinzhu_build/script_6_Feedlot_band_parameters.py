"""Feedlot performance per days-on-feed (DOF) band: band days, liveweight daily gain (ADG) and mortality, transcribed
from the papers, with citation, table and page. Feeds step 3 of PROCESSED/Feedlot_gain_share/.

    python script_6_Feedlot_band_parameters.py

Bands are the turnoff bands of the DOF charts (PROCESSED/DOF_turnoff_charts/): <100, 100-199, 200-299, 300+.
- <100, 100-199, 300+: Wiedemann et al. 2017, Animal Production Science 57, 1149-1162, doi:10.1071/AN15454, Table 1
  p.1151 (domestic short-fed n = 5, export mid-fed n = 4, export long-fed n = 1). ADG = (exit LW - entry LW) / days,
  from the table's own weights (Table 1 prints 1.75 / 1.84 / 0.99). The paper is closed access and is not in RAW; the
  values were read from the copy the user obtained (2026-12-16). Its Crossref record is in RAW/Feedlot_performance_papers/.
- 200-299: Herd et al. 2011, AFBM Journal 8(1) 73-76, Table 1 p.75 (RAW/Feedlot_performance_papers/Herd_08.pdf):
  Angus steers, 251 DOF, three groups of 68 / 72 / 68; ADG = n-weighted (exit - entry) / 251 = 1.08 kg/d.
  Band days 265: ASSUMED (the band's cattle sit between Herd's 251-d trial and the 300-d boundary; not measured).
  Mortality 0.014: PLACEHOLDER, the mean of the 100-199 (0.007) and 300+ (0.021) values; no source gives it.

Writes feedlot_band_parameters.csv (one row per band and parameter: DOF_BAND, PARAMETER, VALUE, UNIT, SOURCE).
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'PROCESSED' / 'Feedlot_band_parameters'               # this step's outputs
OUT.mkdir(parents=True, exist_ok=True)
WIEDEMANN = 'Wiedemann et al. 2017, Anim. Prod. Sci. 57:1149-1162, doi:10.1071/AN15454, Table 1 p.1151'
HERD = 'Herd et al. 2011, AFBM J. 8(1):73-76, Table 1 p.75'

herd_groups = [(68, 435, 713), (72, 448, 714), (68, 432, 701)]           # (n, entry LW, final LW), Table 1 p.75
herd_n = sum(n for n, _, _ in herd_groups)
herd_entry = sum(n * entry for n, entry, _ in herd_groups) / herd_n
herd_exit = sum(n * final for n, _, final in herd_groups) / herd_n

rows = []
for band, days, entry, exit_, mortality, days_source, adg_source, mortality_source in (
    ('<100', 69, 347, 468, 0.008, WIEDEMANN + ' (domestic short-fed)', WIEDEMANN, WIEDEMANN),
    ('100-199', 125, 421, 652, 0.007, WIEDEMANN + ' (export mid-fed)', WIEDEMANN, WIEDEMANN),
    ('200-299', 265, herd_entry, herd_exit, 0.014, 'ASSUMED: between Herd et al. 2011 (251 d) and 300 d', HERD + ' (251 d, n-weighted)',
     'PLACEHOLDER: mean of the 100-199 and 300+ values'),
    ('300+', 346, 441, 784, 0.021, WIEDEMANN + ' (export long-fed, n = 1)', WIEDEMANN, WIEDEMANN),
):
    adg_days = 251 if band == '200-299' else days
    rows += [
        {'DOF_BAND': band, 'PARAMETER': 'days on feed', 'VALUE': days, 'UNIT': 'days', 'SOURCE': days_source},
        {'DOF_BAND': band, 'PARAMETER': 'entry liveweight', 'VALUE': round(entry, 1), 'UNIT': 'kg', 'SOURCE': adg_source},
        {'DOF_BAND': band, 'PARAMETER': 'exit liveweight', 'VALUE': round(exit_, 1), 'UNIT': 'kg', 'SOURCE': adg_source},
        {'DOF_BAND': band, 'PARAMETER': 'liveweight daily gain', 'VALUE': round((exit_ - entry) / adg_days, 3), 'UNIT': 'kg/head/day',
         'SOURCE': adg_source + f' (exit - entry) / {adg_days} d'},
        {'DOF_BAND': band, 'PARAMETER': 'mortality', 'VALUE': mortality, 'UNIT': 'fraction of head over the feeding period', 'SOURCE': mortality_source},
    ]
table = pd.DataFrame(rows)
table.to_csv(OUT / 'feedlot_band_parameters.csv', index=False, lineterminator='\n')
print(table.pivot(index='DOF_BAND', columns='PARAMETER', values='VALUE').loc[['<100', '100-199', '200-299', '300+']].to_string())

# Check against the build of 2026-12-16 (README, Rebuild): PASS / FAIL per item, exit code 1 on any FAIL
adg = table[table.PARAMETER == 'liveweight daily gain'].set_index('DOF_BAND').VALUE
checks = [
    ('liveweight daily gain <100 d (kg/head/day)', adg['<100'], 1.754, 0.0005),
    ('liveweight daily gain 100-199 d', adg['100-199'], 1.848, 0.0005),
    ('liveweight daily gain 200-299 d', adg['200-299'], 1.079, 0.0005),
    ('liveweight daily gain 300+ d', adg['300+'], 0.991, 0.0005),
]
failed = 0
for name, value, expected, tolerance in checks:
    passed = abs(value - expected) <= tolerance
    failed += not passed
    print(f'{"PASS" if passed else "FAIL"}  {name:55s} {value:>14,.4f}  expected {expected:>14,.4f} +- {tolerance:g}')
sys.exit(1 if failed else 0)
