"""Australian beef cattle herd at 30 June, 2005 to 2025, from the ABS cube downloaded by RAW/ABS_cattle_herd_2024-25/.

    python process_ABS_cattle_herd_2024-25.py

Reads Table 1 of 'AALDC_Cattle herd series_2005_to_2025.xlsx' (ABS Australian Agriculture: Livestock, 2024-25 release),
row Region = 'Australia', Data item = 'Beef cattle - Total (no.)'. The cube's year labels are financial years
('2009-10'); the herd is counted at 30 June, so '2009-10' is the herd at 30 June 2010 and is written as YEAR 2010.
These are ABS experimental estimates, one consistent series for 2005-2025 (the older survey series breaks between 2022
and 2023, when farms below the EVAO cut-off were added).

Writes abs_beef_cattle_herd.csv (long format: YEAR, ITEM, VALUE, UNIT) and abs_beef_cattle_herd.png.
"""
from pathlib import Path

import matplotlib
import openpyxl
import pandas as pd

matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[1] / 'RAW' / 'ABS_cattle_herd_2024-25'

table = list(openpyxl.load_workbook(RAW / 'AALDC_Cattle herd series_2005_to_2025.xlsx', read_only=True, data_only=True)['Table 1'].iter_rows(values_only=True))
year_labels = table[3]                                                    # 'Region', 'Region codes', 'Data item', '2004-05 ', ...
herd_row = next(row for row in table if row[0] == 'Australia' and row[2] == 'Beef cattle - Total (no.)')
herd = pd.DataFrame({
    'YEAR': [int(str(label).strip()[:4]) + 1 for label, value in zip(year_labels[3:], herd_row[3:]) if isinstance(value, (int, float))],
    'ITEM': 'beef cattle herd, Australia, 30 June',
    'VALUE': [int(value) for value in herd_row[3:] if isinstance(value, (int, float))],
    'UNIT': 'head',
})
herd.to_csv(HERE / 'abs_beef_cattle_herd.csv', index=False)

figure, axis = plt.subplots(figsize=(7, 3.5))
axis.plot(herd.YEAR, herd.VALUE / 1e6, marker='o', color='#4a6fa5')
axis.set_ylabel('million head'); axis.set_title('ABS beef cattle herd, Australia, 30 June (2024-25 release)')
axis.grid(alpha=0.3); figure.tight_layout(); figure.savefig(HERE / 'abs_beef_cattle_herd.png', dpi=150)
print(herd.to_string(index=False))
