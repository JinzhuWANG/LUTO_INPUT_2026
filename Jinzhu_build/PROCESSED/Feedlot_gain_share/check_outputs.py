"""Check the rebuilt outputs against the values of the build of 2026-12-16, each within a stated tolerance.

    python check_outputs.py        (run by ../../run_all.py after every rebuild)

Prints PASS or FAIL per item and exits with 1 if any item fails. Numbers are compared, not files: float formatting
can differ between library versions. A FAIL means a source changed (a data file's WARN in a download step says
which) or the code did.
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROCESSED = HERE.parent
results = []


def check(name, value, expected, tolerance):
    passed = abs(value - expected) <= tolerance
    results.append(passed)
    print(f'{"PASS" if passed else "FAIL"}  {name:52s} {value:>14,.4f}  expected {expected:>14,.4f} +- {tolerance:g}')


# Sources
survey = pd.read_csv(PROCESSED / 'MLA_ALFA_feedlot_survey' / 'mla_feedlot_annual.csv')
survey = survey[survey.period_type == 'CY'].astype({'period': int}).set_index('period')
check('survey: mean cattle on feed 2010 (head)', survey.mean_cattle_on_feed_head[2010], 751304, 0)
check('survey: mean cattle on feed 2025 (head)', survey.mean_cattle_on_feed_head[2025], 1552433, 0)
check('survey: implied days on feed 2010', survey.implied_days_on_feed[2010], 108.2, 0.05)
check('survey: implied days on feed 2025', survey.implied_days_on_feed[2025], 154.7, 0.05)
herd = pd.read_csv(PROCESSED / 'ABS_cattle_herd_2024-25' / 'abs_beef_cattle_herd.csv').set_index('YEAR').VALUE
check('ABS: beef cattle herd 30 June 2010 (head)', herd[2010], 26522869, 0)
check('ABS: beef cattle herd 30 June 2025 (head)', herd[2025], 27595693, 0)
production = pd.read_csv(PROCESSED / 'ABS_livestock_products_Sep2026' / 'abs_beef_veal_production.csv')
beef_veal = production[(production.BASIS == 'CY') & (production.ITEM == 'beef and veal produced')].set_index('YEAR').VALUE
check('ABS: beef and veal produced CY2010 (t)', beef_veal[2010], 2128598, 1)

# Digitised days-on-feed charts against the shares the publishers print
alfa = pd.read_csv(PROCESSED / 'DOF_turnoff_charts' / 'dof_turnoff_digitised_alfa_chart.csv')
sep26 = alfa[(alfa.year == 2026) & (alfa.quarter == 'Q3')].set_index('dof_band').share_of_turnoff_pct_approx
check('ALFA chart Sep-26: <100 d (%; release text 11.5)', sep26['<100'], 11.5, 1.5)
check('ALFA chart Sep-26: 100-199 d (%; release text 72.8)', sep26['100-199'], 72.8, 1.5)
mla = pd.read_csv(PROCESSED / 'DOF_turnoff_charts' / 'dof_turnoff_digitised_mla_slide.csv')
q1_25 = mla[(mla.year == 2025) & (mla.quarter == 'Q1')].set_index('dof_band').share_of_turnoff_pct_approx
check('MLA slide Mar-25: <100 d (%; slide pie 20.0)', q1_25['<100'], 20.0, 1.5)
check('MLA slide Mar-25: 100-199 d (%; slide pie 66.2)', q1_25['100-199'], 66.2, 1.5)

# Parameters
dressing = pd.read_csv(PROCESSED / 'Dressing_coefficients' / 'dressing_coefficients.csv')
default = dressing[dressing.DRESSING == 'per band 0.55/0.62'].set_index('DOF_BAND').VALUE
check('dressing <100 d', default['<100'], 0.55, 0)
check('dressing 300+ d', default['300+'], 0.62, 0)

# Steps 1-5 (defaults: START 2023-2025 mean, dressing 0.55/0.62)
history = pd.read_csv(HERE / 'history_2010_2025.csv').set_index('YEAR')
check('s 2010 (% of beef herd on feed)', history.on_feed_share_pct[2010], 2.8327, 0.0005)
check('s 2025 (% of beef herd on feed)', history.on_feed_share_pct[2025], 5.6256, 0.0005)
check('liveweight gain net of mortality, min 2010-2025', history.liveweight_gain_kg_per_head_day.min(), 1.5434, 0.001)
check('liveweight gain net of mortality, max 2010-2025', history.liveweight_gain_kg_per_head_day.max(), 1.6559, 0.001)
check('A 2010 (t carcass gain made in feedlots)', history.feedlot_carcass_gain_t[2010], 261824, 262)
check('g_2010 = A 2010 / beef and veal CY2010', history.g_check_A_over_beef_veal[2010], 0.1230, 0.0005)

# The LUTO table
g = pd.read_csv(HERE / 'feedlot_gain_share.csv')
for year, expected in ((2030, {'Low': 0.2202, 'Medium': 0.2485, 'High': 0.2585}), (2050, {'Low': 0.2202, 'Medium': 0.2842, 'High': 0.4116})):
    for scenario, value in expected.items():
        check(f'g {year} {scenario}', g[(g.YEAR == year) & (g.SCENARIO == scenario)].VALUE.iloc[0], value, 0.0005)
check('feedlot_gain_share.csv rows (91 years x 3 scenarios)', len(g), 273, 0)
shape_ok = (sorted(g.SCENARIO.unique()) == ['High', 'Low', 'Medium']
            and all(sorted(group.YEAR) == list(range(2010, 2101)) for _, group in g.groupby('SCENARIO'))
            and set(g.ITEM) == {'beef meat'} and g.VALUE.notna().all() and g.VALUE.between(0, 1).all())
results.append(shape_ok)
print(f'{"PASS" if shape_ok else "FAIL"}  feedlot_gain_share.csv: YEAR 2010-2100 per scenario, ITEM beef meat, VALUE in [0, 1], no NaN')

# Reproduction of the review (START 2025 observed, uniform 0.5)
lines = (HERE / 'reproduction_check.txt').read_text(encoding='utf-8').splitlines()[1:]
reproduced = len(lines) == 7 and all(line.rstrip().endswith('OK') for line in lines)
results.append(reproduced)
print(f'{"PASS" if reproduced else "FAIL"}  reproduction_check.txt: all 7 items OK')

print(f'\n{sum(results)} of {len(results)} PASS')
sys.exit(0 if all(results) else 1)
