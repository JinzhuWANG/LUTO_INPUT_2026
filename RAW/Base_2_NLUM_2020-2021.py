"""Download ABARES Land Use of Australia 2020-21 (NLUM v7.1, ALUM v8 classes, 250 m) into RAW/Base_2_NLUM_2020-2021/, as published.

The 250 m raster (EPSG:3577, GDA94 Australian Albers) is the only source of the LUTO grid (script_BASE_NLUM_MASK_and_Area.py):
0.01 degree cells in GDA94, centres on whole hundredths of a degree, spanning its land use; a cell is in the mask when it
holds the centre of at least one pixel with a land-use class.
The zip is kept as downloaded; the build reads the raster inside it (rasterio '/vsizip/...').

Source: ABARES, Land use of Australia 2010-11 to 2020-21 (NLUM v7.1), file NLUM_v7_1_250m_ALUMV8_2020_21_alb_20260814.zip,
https://www.agriculture.gov.au/abares/aclump/land-use/land-use-of-australia-2010-11-to-2020-21
Licence: CC BY 4.0, (c) Commonwealth of Australia. The same file as Nick's `input/Nick_build/scripts/nlum_map.py`
(`SOURCES['alum_2020_21']`, pinned sha256 6e937a1c...1fb7).

Run from RAW/, where this script is saved: python Base_2_NLUM_2020-2021.py
"""
from pathlib import Path
import hashlib
import urllib.request

ABARES = 'https://www.agriculture.gov.au/sites/default/files/documents/'
FILES = {
    'NLUM_v7_1_250m_ALUMV8_2020_21_alb_20260814.zip': ABARES + 'NLUM_v7_1_250m_ALUMV8_2020_21_alb_20260814.zip',   # the 250 m raster + its class table
}

out_dir = Path('Base_2_NLUM_2020-2021')         # run from RAW/, where this script is saved
out_dir.mkdir(exist_ok=True)

for name, url in FILES.items():
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})   # the site refuses Python's default agent
    with urllib.request.urlopen(request) as response:
        content = response.read()
    (out_dir / name).write_bytes(content)
    print(f'{name}: {len(content):,} bytes, sha256 {hashlib.sha256(content).hexdigest()}')
