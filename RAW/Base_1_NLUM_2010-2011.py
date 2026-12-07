"""Download ABARES Land Use of Australia 2010-11 (released 4 July 2016) into RAW/Base_1_NLUM_2010-2011/, as published.

The geographic ESRI grid (lu10v5ug, 0.01 degree, GDA94) is the grid every LUTO input sits on: its valid pixels are
LUTO's 6,956,407 cells. Stage 1 of this master builds every 2020-21 input on it, so that each one can replace its 2010
version in LUTO's input/ on its own (decided 2026-12-02); stage 2 moves to the 1 km grid of the 2020-21 map.
The zip is kept as downloaded; the build reads the grid inside it.

Source page: https://www.agriculture.gov.au/abares/aclump/land-use/land-use-of-australia-2010-11
Licence: CC BY 3.0 AU, (c) Commonwealth of Australia 2016. Cite: ABARES 2016, Land Use of Australia 2010-11, ABARES, Canberra.

Run from RAW/, where this script is saved: python Base_1_NLUM_2010-2011.py
"""
from pathlib import Path
import hashlib
import urllib.request

ABARES = 'https://www.agriculture.gov.au/sites/default/files/documents/'
FILES = {
    'nlum_2010-11_geographic_grid.zip': ABARES + 'nlum_2010-11_geographic_grid.zip',   # the grid: ESRI grid lu10v5ug + its class table
    'metadata_0.txt': ABARES + 'metadata_0.txt',                                         # how the map was made
    'NLUM_UserGuide_2010-11_v1.0.0.pdf': 'https://catalog.anrdl.cp1.agriculture.gov.au/warehouse/luav5g9abll20160704/'
                                         'luav5g9abll20160704a00ap_____16/NLUM_UserGuide_2010-11_v1.0.0.pdf',
}

out_dir = Path('Base_1_NLUM_2010-2011')         # run from RAW/, where this script is saved
out_dir.mkdir(exist_ok=True)

for name, url in FILES.items():
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})   # the site refuses Python's default agent
    with urllib.request.urlopen(request) as response:
        content = response.read()
    (out_dir / name).write_bytes(content)
    print(f'{name}: {len(content):,} bytes, sha256 {hashlib.sha256(content).hexdigest()}')
