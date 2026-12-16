"""Carcass gain per kg of liveweight gain in the feedlot, per days-on-feed (DOF) band: the 'dressing' that turns the
feedlot's liveweight gain into carcass weight in step 4 of PROCESSED/Feedlot_gain_share/.

    python script_5_Dressing_coefficients.py

Definitions (all weights hot standard carcass weight, HSCW, and full liveweight, LW):
    whole-animal dressing   DP_exit = HSCW / exit LW
    carcass gain per kg LW gain   r = (HSCW - DP_entry x entry LW) / (exit LW - entry LW)
r is what multiplies a liveweight GAIN: the carcass the feedlot adds is the exit carcass less the carcass the animal
already carried at entry. DP_entry is NOT measured in any open source; it is set to 0.51 / 0.525 / 0.54, the NSW DPI
Primefact 340 (2007) guide for young cattle at fat score 2 (51-54 %, HSCW, about 2 h off pasture), as reproduced in
FutureBeef's Table 2 (RAW/Dressing_coefficients/futurebeef_live-assessing.html).

Datasets (measured, open; entry LW, exit LW, HSCW transcribed with table and page; RAW/Dressing_coefficients/):
the B.FLT.1022 domestic heifers are the one short-fed (<100 d) dataset; the eight others are export / long-fed.
The B.FLT.5008 benchmark values are assumptions (pers. comm.), not measurements, and are left out.

Defaults (user decision, 2026-12-16):
    <100 d                   0.55  = the B.FLT.1022 domestic range 0.50-0.59 (r at DP_entry 0.54 / 0.51), mid-point,
                                     rounded; r at 0.525 is 0.544
    100-199, 200-299, 300+   0.62  = median of the eight export / long-fed datasets at DP_entry 0.525 (0.6215);
                                     their range at 0.51-0.54 is 0.55-0.70, the 0.58-0.68 at 52.5 %
Whole-animal dressing for comparison: B.FLT.1022 Table 2 gives 53.0 / 56.1 / 57.8 % (domestic / short-fed export /
long-fed Wagyu); every measured Australian value found is 53-58 %. Uniform 0.5 (the PR's LW_DW, kept as the
reproduction switch) is below all of them, and below every r here.

Writes dressing_datasets.csv (each dataset with DP_exit and r at the three DP_entry) and dressing_coefficients.csv
(DOF_BAND, DRESSING, VALUE, UNIT, SOURCE) for both switches: 'per band 0.55/0.62' and 'uniform 0.5'.
"""
import sys
from pathlib import Path
from statistics import median

import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'PROCESSED' / 'Dressing_coefficients'               # this step's outputs
OUT.mkdir(parents=True, exist_ok=True)
ENTRY_DP = (0.51, 0.525, 0.54)

datasets = pd.DataFrame([
    # id, market, DOF, n, entry LW, exit LW, HSCW, source (table, page)
    ('BFLT1022_domestic', 'short-fed', 74.74, 1968, 357.69, 487.75, 258.49, 'MLA B.FLT.1022 (2025) Table 2 p.21'),
    ('BFLT1022_short_fed_export', 'export / long-fed', 125.16, 1896, 438.4, 668.47, 374.63, 'MLA B.FLT.1022 s3.3.2 p.12 (entry) and Table 2 p.21'),
    ('BFLT1022_long_fed_Wagyu', 'export / long-fed', 339.71, 768, 407.25, 732.71, 423.80, 'MLA B.FLT.1022 s4.1.3 p.18 and Table 2 p.22'),
    ('BFLT4017', 'export / long-fed', 176.2, 2226, 432.0, 739.2, 403.3, 'MLA B.FLT.4017 (2023) Table 1 p.16, s3.13 p.13'),
    ('PPSH1353_control', 'export / long-fed', 275, 40, 449.6, 732.2, 405.9, 'MLA P.PSH.1353 (2023) Table 4 p.17, Table 7 p.19; exit LW = shrunk LW / 0.95'),
    ('Herd2011', 'export / long-fed', 251, 208, (435 * 68 + 448 * 72 + 432 * 68) / 208, (713 * 68 + 714 * 72 + 701 * 68) / 208,
     (417 * 68 + 420 * 72 + 406 * 68) / 208, 'Herd et al. 2011 AFBM J. 8(1) Table 1 p.75 (n-weighted)'),
    ('M112', 'export / long-fed', 150, 1507, 431, 672, 384, 'MRC M.112 (1996) Table 4 p.10'),
    ('M112B_southern', 'export / long-fed', 200, 4594, 727 - 282, 727, 407, 'MLA M.112B (1996) Table 2.2 p.16; entry = exit - gain'),
    ('DAQ065_21414', 'export / long-fed', 208, 38, 540, 819, 446, 'MRC DAQ.065 Experiment 21414 text; exit LW estimated (1.4 kg/d x 208 d)'),
], columns=['DATASET', 'MARKET', 'DOF', 'N', 'ENTRY_LW_KG', 'EXIT_LW_KG', 'HSCW_KG', 'SOURCE'])
datasets['DP_EXIT'] = (datasets.HSCW_KG / datasets.EXIT_LW_KG).round(4)
for entry_dp in ENTRY_DP:
    datasets[f'R_AT_ENTRY_DP_{entry_dp}'] = ((datasets.HSCW_KG - entry_dp * datasets.ENTRY_LW_KG)
                                             / (datasets.EXIT_LW_KG - datasets.ENTRY_LW_KG)).round(3)
datasets.round(2).to_csv(OUT / 'dressing_datasets.csv', index=False, lineterminator='\n')

short_fed = datasets[datasets.MARKET == 'short-fed']
export = datasets[datasets.MARKET == 'export / long-fed']
short_fed_low, short_fed_high = short_fed['R_AT_ENTRY_DP_0.54'].iloc[0], short_fed['R_AT_ENTRY_DP_0.51'].iloc[0]
export_median = median(export['R_AT_ENTRY_DP_0.525'])
print(f'short-fed r at entry DP 0.54 / 0.525 / 0.51: {short_fed_low} / {short_fed["R_AT_ENTRY_DP_0.525"].iloc[0]} / {short_fed_high}')
print(f'export / long-fed r at entry DP 0.525: median {export_median:.4f}, range at 0.51-0.54 '
      f'{export["R_AT_ENTRY_DP_0.54"].min()}-{export["R_AT_ENTRY_DP_0.51"].max()}')
assert round((short_fed_low + short_fed_high) / 2, 2) in (0.54, 0.55) and round(export_median, 2) == 0.62

source_short = 'B.FLT.1022 domestic heifers, r 0.50-0.59 at entry DP 0.54-0.51 (dressing_datasets.csv)'
source_export = 'median of 8 export / long-fed datasets, r at entry DP 0.525 (dressing_datasets.csv)'
coefficients = pd.DataFrame(
    [{'DOF_BAND': band, 'DRESSING': 'per band 0.55/0.62', 'VALUE': 0.55 if band == '<100' else 0.62,
      'UNIT': 'kg carcass gain per kg liveweight gain', 'SOURCE': source_short if band == '<100' else source_export}
     for band in ('<100', '100-199', '200-299', '300+')]
    + [{'DOF_BAND': band, 'DRESSING': 'uniform 0.5 (PR / demand model LW_DW)', 'VALUE': 0.5,
        'UNIT': 'kg carcass weight per kg liveweight', 'SOURCE': 'reproduction switch: the value Xinhao_build uses'}
       for band in ('<100', '100-199', '200-299', '300+')])
coefficients.to_csv(OUT / 'dressing_coefficients.csv', index=False, lineterminator='\n')
print(datasets[['DATASET', 'DP_EXIT', 'R_AT_ENTRY_DP_0.51', 'R_AT_ENTRY_DP_0.525', 'R_AT_ENTRY_DP_0.54']].to_string(index=False))

# Check against the build of 2026-12-16 (README, Rebuild): PASS / FAIL per item, exit code 1 on any FAIL
checks = [
    ('r <100 d at entry DP 0.525 (B.FLT.1022 domestic)', short_fed['R_AT_ENTRY_DP_0.525'].iloc[0], 0.5436, 0.0005),
    ('median r, 8 export / long-fed datasets, entry DP 0.525', export_median, 0.6215, 0.0005),
    ('dressing default <100 d', coefficients.set_index(['DRESSING', 'DOF_BAND']).VALUE[('per band 0.55/0.62', '<100')], 0.55, 0),
    ('dressing default 300+ d', coefficients.set_index(['DRESSING', 'DOF_BAND']).VALUE[('per band 0.55/0.62', '300+')], 0.62, 0),
]
failed = 0
for name, value, expected, tolerance in checks:
    passed = abs(value - expected) <= tolerance
    failed += not passed
    print(f'{"PASS" if passed else "FAIL"}  {name:55s} {value:>14,.4f}  expected {expected:>14,.4f} +- {tolerance:g}')
sys.exit(1 if failed else 0)
