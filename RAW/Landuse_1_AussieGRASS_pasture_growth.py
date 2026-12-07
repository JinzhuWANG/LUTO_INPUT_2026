r"""Download the AussieGRASS total pasture growth grids, FY2016 to FY2025, into RAW/Landuse_1_AussieGRASS_pasture_growth/.

Source: Queensland Government, LongPaddock, AussieGRASS national grids, "12months.growth.tot": total pasture growth
over the 12 months July to June (kg dry matter / ha), ERDAS Imagine (.img) in a zip, 0.05 degree (~5 km), 840 x 680,
CC BY 4.0. https://data.longpaddock.qld.gov.au/AussieGRASS2/AUS/<yyyy>06/<yyyy>06.12months.growth.tot.aus.img.zip
(issue <yyyy>06 = the financial year July <yyyy-1> to June <yyyy>).

Years: FY2016 to FY2025, ten years centred on the 2020-21 base year (the year matters: pasture acts as a yield).
LongPaddock rebuilds recent issues with new metadata and the same values (FY2025 rebuilt 22 Nov 2026), so a rerun may
give other bytes: the sha256 printed here is of the file downloaded on the day.

Replaces Nick's download: the same files as `input/Nick_build/scripts/pasture_productivity.py` (its `SOURCES`: LongPaddock
`12months.growth.tot`, issues 2016-06 to 2025-06), without its cache, pins and overrides. Kept as a record so that Nick's
script can be retired once item 10 is built here and matches its output.

Run from RAW/, where this script is saved: python Landuse_1_AussieGRASS_pasture_growth.py
"""
from pathlib import Path
import hashlib
import urllib.request

LONGPADDOCK = 'https://data.longpaddock.qld.gov.au/AussieGRASS2/AUS/'
OUT_DIR = Path('Landuse_1_AussieGRASS_pasture_growth')


def download(issue):
    """Save the grid of one issue (yyyy06) as published, and print its size and sha256."""
    name = f'{issue}.12months.growth.tot.aus.img.zip'
    OUT_DIR.mkdir(exist_ok=True)
    request = urllib.request.Request(f'{LONGPADDOCK}{issue}/{name}', headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(request) as response:
        content = response.read()
    (OUT_DIR / name).write_bytes(content)
    print(f'{name}: {len(content):,} bytes, sha256 {hashlib.sha256(content).hexdigest()}')


# ------------ Total pasture growth, July to June, FY2016 to FY2025 --------------
for year in range(2016, 2026):
    download(f'{year}06')
