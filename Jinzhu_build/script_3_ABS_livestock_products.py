"""Australian beef and veal produced (tonnes, carcass weight) and cattle and calves slaughtered, by calendar year (CY)
and financial year (FY), from ABS Livestock Products, Australia (cat. 7215.0), Sep 2026 release, downloaded by
RAW/ABS_livestock_products_Sep2026/.

    python script_3_ABS_livestock_products.py

Series (sheet Data1; the 'Total (State)', 'Original' column of each table):
  Table 9  7215009.xlsx  Meat Produced; CATTLE (excl. calves)  A117733801R  tonnes, per quarter
  Table 10 7215010.xlsx  Meat Produced; CALVES                 A117733887R  tonnes, per quarter
  Table 3  7215003.xlsx  Number Slaughtered; CATTLE (excl. calves)          '000 head, per quarter
  Table 4  7215004.xlsx  Number Slaughtered; CALVES                         '000 head, per quarter
The methodology page (RAW) says: "Red meat produced is shown in carcass weight and excludes offal."
A quarter is dated by its last month (Mar, Jun, Sep, Dec). CY t = the four quarters ending in t; FY t = Sep and Dec of
t-1 with Mar and Jun of t. Only years with all four quarters are written.

Writes abs_beef_veal_production.csv (long format: YEAR, BASIS, ITEM, VALUE, UNIT) and abs_beef_veal_production.png.
"""
import sys
from pathlib import Path

import matplotlib
import openpyxl
import pandas as pd

matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'PROCESSED' / 'ABS_livestock_products_Sep2026'               # this step's outputs
OUT.mkdir(parents=True, exist_ok=True)
RAW = ROOT / 'RAW' / 'ABS_livestock_products_Sep2026'


def quarterly(file, column_title_start):
    """The 'Total (State)', 'Original' series of the table whose column title starts with column_title_start."""
    rows = list(openpyxl.load_workbook(RAW / file, read_only=True, data_only=True)['Data1'].iter_rows(values_only=True))
    column = next(i for i, title in enumerate(rows[0]) if title and title.startswith(column_title_start) and 'Total (State)' in title)
    assert rows[2][column] == 'Original', rows[2][column]
    return pd.Series({row[0]: row[column] for row in rows[10:] if row[0] is not None and row[column] is not None}, dtype=float), rows[9][column]


beef, beef_id = quarterly('7215009.xlsx', 'Meat Produced ;  CATTLE (excl. calves)')
veal, veal_id = quarterly('7215010.xlsx', 'Meat Produced ;  CALVES')
assert (beef_id, veal_id) == ('A117733801R', 'A117733887R'), (beef_id, veal_id)
cattle, _ = quarterly('7215003.xlsx', 'Number Slaughtered ;  CATTLE (excl. calves)')
calves, _ = quarterly('7215004.xlsx', 'Number Slaughtered ;  CALVES')
quarters = pd.DataFrame({
    'beef produced (cattle excl. calves)': beef,
    'veal produced (calves)': veal,
    'cattle slaughtered (excl. calves)': cattle * 1000,
    'calves slaughtered': calves * 1000,
})
quarters.index = pd.to_datetime(quarters.index)
quarters['beef and veal produced'] = quarters['beef produced (cattle excl. calves)'] + quarters['veal produced (calves)']
units = {'beef produced (cattle excl. calves)': 'tonnes carcass weight', 'veal produced (calves)': 'tonnes carcass weight',
         'beef and veal produced': 'tonnes carcass weight', 'cattle slaughtered (excl. calves)': 'head', 'calves slaughtered': 'head'}

records = []
for basis, year_of in (('CY', lambda date: date.year), ('FY', lambda date: date.year + (1 if date.month >= 7 else 0))):
    grouped = quarters.groupby(quarters.index.map(year_of))
    annual = grouped.sum()[grouped.size() == 4]
    for year, row in annual.iterrows():
        for item, value in row.items():
            records.append({'YEAR': year, 'BASIS': basis, 'ITEM': item, 'VALUE': round(value, 1), 'UNIT': units[item]})
production = pd.DataFrame(records)
production.to_csv(OUT / 'abs_beef_veal_production.csv', index=False, lineterminator='\n')

cy = production[(production.BASIS == 'CY') & (production.ITEM == 'beef and veal produced')]
figure, axis = plt.subplots(figsize=(7, 3.5))
axis.plot(cy.YEAR, cy.VALUE / 1e6, marker='o', color='#4a6fa5')
axis.set_ylabel('million tonnes carcass weight'); axis.set_title('ABS beef and veal produced, calendar year (7215.0, Sep 2026)')
axis.grid(alpha=0.3); figure.tight_layout(); figure.savefig(OUT / 'abs_beef_veal_production.png', dpi=150)
print(cy[(cy.YEAR >= 2010)].to_string(index=False))

# Check against the build of 2026-12-16 (README, Rebuild): PASS / FAIL per item, exit code 1 on any FAIL
checks = [
    ('beef and veal produced CY2010 (t carcass weight)', cy.set_index('YEAR').VALUE[2010], 2128598, 1),
]
failed = 0
for name, value, expected, tolerance in checks:
    passed = abs(value - expected) <= tolerance
    failed += not passed
    print(f'{"PASS" if passed else "FAIL"}  {name:55s} {value:>14,.4f}  expected {expected:>14,.4f} +- {tolerance:g}')
sys.exit(1 if failed else 0)
