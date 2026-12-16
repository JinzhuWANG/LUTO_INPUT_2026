"""Pixel-digitise the two published charts of feedlot turnoff by days on feed (DOF), downloaded by
RAW/DOF_turnoff_charts/, into quarterly shares of turnoff per DOF band.

    python script_4_DOF_turnoff_charts.py

Runs, on the RAW images:
  digitise_mla_slide.py   MLA slide, Sep-14 to Mar-25, bands <100 / 100-199 / 200-299 / 300+
                          -> dof_turnoff_digitised_mla_slide.csv, check_digitised.txt, overlay_mla_slide.png
  digitise_alfa_chart.py  ALFA chart, Mar-15 to Sep-26, bands <60 / 60-99 / 100-199 / 200-299 / 300+
                          -> dof_turnoff_digitised_alfa_chart.csv, check_digitised_alfa.txt, overlay_alfa_chart.png
Each script's docstring gives its method in full. Both digitisers were written by Denethor for the #135 review and are
used unchanged; the tables below are what they give on the RAW images (identical to the review's tables).

Method in short: the plot box and the y scale are found from the axis labels (0-100 %), the x positions from the year
labels; every quarter's column is read 3 px wide and each band's height is the run of pixels nearest its legend colour.
Precision about +-1 percentage point; the overlays show every boundary read. Checks (written to check_*.txt):
  - the MLA slide's last quarter against its own pie 'Turnoff - Q1 2025': 20.0 / 66.2 / 5.1 / 8.7 %;
  - the ALFA chart's Sep-26 quarter against the release text: 11.5 % (<100 d), 72.8 % (100-199 d), 15.7 % (200+ d);
  - the two charts against each other over the quarters they share (Mar-15 to Mar-25).
"""
import subprocess
import sys
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'PROCESSED' / 'DOF_turnoff_charts'               # this step's outputs
OUT.mkdir(parents=True, exist_ok=True)
RAW = ROOT / 'RAW' / 'DOF_turnoff_charts'

subprocess.run([sys.executable, '-I', str(ROOT / 'tools' / 'digitise_mla_slide.py'), str(RAW / 'mla_slide_DOF_turnoff_Sep14-Mar25.jpg'), str(OUT),
                '--url', 'https://www.beefcentral.com/wp-content/uploads/2025/07/Slide1-1.jpg'], check=True)
subprocess.run([sys.executable, '-I', str(ROOT / 'tools' / 'digitise_alfa_chart.py'), str(RAW / 'alfa_Sep-qtr-2026_DOF_chart.png'), str(OUT),
                '--url', 'https://static.wixstatic.com/media/7c4e35_62f0370a242443bb97d3a01eb4ed48ef~mv2.png',
                '--last-quarter', '2026Q3', '--mla-csv', str(OUT / 'dof_turnoff_digitised_mla_slide.csv')], check=True)

# Check against the build of 2026-12-16 (README, Rebuild): PASS / FAIL per item, exit code 1 on any FAIL
alfa = pd.read_csv(OUT / 'dof_turnoff_digitised_alfa_chart.csv')
sep26 = alfa[(alfa.year == 2026) & (alfa.quarter == 'Q3')].set_index('dof_band').share_of_turnoff_pct_approx
mla = pd.read_csv(OUT / 'dof_turnoff_digitised_mla_slide.csv')
mar25 = mla[(mla.year == 2025) & (mla.quarter == 'Q1')].set_index('dof_band').share_of_turnoff_pct_approx
checks = [                       # the digitised shares against the shares the publishers print
    ('ALFA chart Sep-26 <100 d (%; release text 11.5)', sep26['<100'], 11.5, 1.5),
    ('ALFA chart Sep-26 100-199 d (%; release text 72.8)', sep26['100-199'], 72.8, 1.5),
    ('MLA slide Mar-25 <100 d (%; slide pie 20.0)', mar25['<100'], 20.0, 1.5),
    ('MLA slide Mar-25 100-199 d (%; slide pie 66.2)', mar25['100-199'], 66.2, 1.5),
]
failed = 0
for name, value, expected, tolerance in checks:
    passed = abs(value - expected) <= tolerance
    failed += not passed
    print(f'{"PASS" if passed else "FAIL"}  {name:55s} {value:>14,.4f}  expected {expected:>14,.4f} +- {tolerance:g}')
sys.exit(1 if failed else 0)
