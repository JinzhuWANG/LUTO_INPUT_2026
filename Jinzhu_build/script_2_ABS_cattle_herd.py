"""Australian beef cattle herd at 30 June, 2005 to 2025, from the ABS cube downloaded by RAW/ABS_cattle_herd_2024-25/.

    python script_2_ABS_cattle_herd.py

Reads Table 1 of 'AALDC_Cattle herd series_2005_to_2025.xlsx' (ABS Australian Agriculture: Livestock, 2024-25 release),
row Region = 'Australia', Data item = 'Beef cattle - Total (no.)'. The cube's year labels are financial years
('2009-10'); the herd is counted at 30 June, so '2009-10' is the herd at 30 June 2010 and is written as YEAR 2010.
These are ABS experimental estimates, one consistent series for 2005-2025 (the older survey series breaks between 2022
and 2023, when farms below the EVAO cut-off were added).

Writes abs_beef_cattle_herd.csv (long format: YEAR, ITEM, VALUE, UNIT) and abs_beef_cattle_herd.png.
"""
import sys
from pathlib import Path

import matplotlib
import openpyxl
import pandas as pd

matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'PROCESSED' / 'ABS_cattle_herd_2024-25'               # this step's outputs
OUT.mkdir(parents=True, exist_ok=True)
RAW = ROOT / 'RAW' / 'ABS_cattle_herd_2024-25'

table = list(openpyxl.load_workbook(RAW / 'AALDC_Cattle herd series_2005_to_2025.xlsx', read_only=True, data_only=True)['Table 1'].iter_rows(values_only=True))
year_labels = table[3]                                                    # 'Region', 'Region codes', 'Data item', '2004-05 ', ...
herd_row = next(row for row in table if row[0] == 'Australia' and row[2] == 'Beef cattle - Total (no.)')
herd = pd.DataFrame({
    'YEAR': [int(str(label).strip()[:4]) + 1 for label, value in zip(year_labels[3:], herd_row[3:]) if isinstance(value, (int, float))],
    'ITEM': 'beef cattle herd, Australia, 30 June',
    'VALUE': [int(value) for value in herd_row[3:] if isinstance(value, (int, float))],
    'UNIT': 'head',
})
herd.to_csv(OUT / 'abs_beef_cattle_herd.csv', index=False, lineterminator='\n')

figure, axis = plt.subplots(figsize=(7, 3.5))
axis.plot(herd.YEAR, herd.VALUE / 1e6, marker='o', color='#4a6fa5')
axis.set_ylabel('million head'); axis.set_title('ABS beef cattle herd, Australia, 30 June (2024-25 release)')
axis.grid(alpha=0.3); figure.tight_layout(); figure.savefig(OUT / 'abs_beef_cattle_herd.png', dpi=150)
print(herd.to_string(index=False))

# Check against the build of 2026-12-16 (README, Rebuild): PASS / FAIL per item, exit code 1 on any FAIL
herd_by_year = herd.set_index('YEAR').VALUE
checks = [
    ('beef cattle herd 30 June 2010 (head)', herd_by_year[2010], 26522869, 0),
    ('beef cattle herd 30 June 2025 (head)', herd_by_year[2025], 27595693, 0),
]
failed = 0
for name, value, expected, tolerance in checks:
    passed = abs(value - expected) <= tolerance
    failed += not passed
    print(f'{"PASS" if passed else "FAIL"}  {name:55s} {value:>14,.4f}  expected {expected:>14,.4f} +- {tolerance:g}')
sys.exit(1 if failed else 0)
