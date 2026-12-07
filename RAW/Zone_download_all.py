r"""Download (or copy) the boundaries of every zone layer into its own folder, RAW/Zone_<n>_<name>/, as published.

| Folder | Source | Release |
|---|---|---|
| Zone_1_State_2021 | ABS ASGS Edition 3, states and territories (STE), GDA94 | July 2021 |
| Zone_2_SA2_2021 | ABS ASGS Edition 3, Statistical Areas Level 2 (with SA3, SA4, state codes) | July 2021 |
| Zone_3_NRM_2023 | DCCEEW Natural Resource Management (NRM) Regions 2023, FED item fb3ae400e713431cb05eca1f9f8d54b8 | 2023 |
| Zone_4_IBRA7.1_regions | DCCEEW IBRA Version 7.1, regions, FED item a5a9a356105b4a728d0606194d8bdf38 | 7.1 (2024) |
| Zone_5_IBRA7.1_subregions | DCCEEW IBRA Version 7.1, subregions, FED item 38e668537a2141be85b8418ac8b6f3ed | 7.1 (2024) |
| Zone_6_Drainage_divisions_Geofabric_V3.3 | BoM Geofabric Hydrology Reporting Regions (AWRA drainage divisions) | V3.3 (Dec 2022) |
| Zone_7_River_regions_Geofabric_V3.3 | the same file (river regions) | V3.3 |
| Zone_8_ABARES_AAGIS_regions | ABARES farm survey (AAGIS) regions, on ASGS 2016 | in use for the 2020-21 surveys |
| Zone_9_LGA_2025 | ABS ASGS Edition 3, Local Government Areas, GDA2020 (published in GDA2020 only from 2023) | 2025 |
| Zone_10_Irrigation_areas_AIA | ABARES / NLWRA Australian Irrigation Areas | v1A (the only national release) |

The SA2 replaced the Statistical Local Area (SLA) of the old ASGC in July 2011: LUTO uses SA2 where the 2010 build used SLA.
The most recent release of each dataset is used, unless the year matters (then the 2020-21 release). The ASGS 2021 states and
SA2 are the current ASGS edition (Edition 3, 2021-2026).

Geofabric: V3.3 (Dec 2022), the release BoM publishes (ftp://ftp.bom.gov.au/anon/home/geofabric/); V3.2, the release
in force in 2020-21, is no longer published. One zip holds both the drainage divisions and the river regions: it is
downloaded into both Zone_6 and Zone_7.

Licences: ABS, ABARES and DCCEEW data CC BY 3.0 AU / 4.0; BoM Geofabric CC BY 4.0; (c) Commonwealth of Australia.

Run from RAW/, where this script is saved: python Zone_download_all.py
"""
from pathlib import Path
import hashlib
import urllib.request

ABS = ('https://www.abs.gov.au/statistics/standards/australian-statistical-geography-standard-asgs-edition-3/'
       'jul2021-jun2026/access-and-downloads/digital-boundary-files/')
FED_DOWNLOAD = 'https://fed.dcceew.gov.au/api/download/v1/items/'     # DCCEEW's Find Environmental Data hub: shapefile export


def download(url, path):
    """Save the file at `url` to `path` as published, and print its size and sha256."""
    Path(path).parent.mkdir(exist_ok=True)
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})   # some sites refuse Python's default agent
    with urllib.request.urlopen(request) as response:
        content = response.read()
    Path(path).write_bytes(content)
    print(f'{path}: {len(content):,} bytes, sha256 {hashlib.sha256(content).hexdigest()}')


# ------------ 1. State (ABS ASGS 2021) --------------
download(ABS + 'STE_2021_AUST_SHP_GDA94.zip', 'Zone_1_State_2021/STE_2021_AUST_SHP_GDA94.zip')


# ------------ 2. SA2 (ABS ASGS 2021) --------------
download(ABS + 'SA2_2021_AUST_SHP_GDA94.zip', 'Zone_2_SA2_2021/SA2_2021_AUST_SHP_GDA94.zip')


# ------------ 3. NRM regions (DCCEEW, 2023) --------------
download(FED_DOWNLOAD + 'fb3ae400e713431cb05eca1f9f8d54b8/shapefile?layers=0', 'Zone_3_NRM_2023/NRM_regions_2023.zip')


# ------------ 4. IBRA 7.1 regions (DCCEEW) --------------
download(FED_DOWNLOAD + 'a5a9a356105b4a728d0606194d8bdf38/shapefile?layers=0', 'Zone_4_IBRA7.1_regions/IBRA7.1_regions.zip')


# ------------ 5. IBRA 7.1 subregions (DCCEEW) --------------
download(FED_DOWNLOAD + '38e668537a2141be85b8418ac8b6f3ed/shapefile?layers=0', 'Zone_5_IBRA7.1_subregions/IBRA7.1_subregions.zip')


# ------------ 6. Drainage divisions (BoM Geofabric V3.3) --------------
GEOFABRIC = 'ftp://ftp.bom.gov.au/anon/home/geofabric/'
download(GEOFABRIC + 'HR_Regions_GDB_V3_3.zip', 'Zone_6_Drainage_divisions_Geofabric_V3.3/HR_Regions_GDB_V3_3.zip')
download(GEOFABRIC + 'Geofabric_National_V3_3_PRODUCT_README.txt', 'Zone_6_Drainage_divisions_Geofabric_V3.3/Geofabric_National_V3_3_PRODUCT_README.txt')


# ------------ 7. River regions (BoM Geofabric V3.3, the same zip) --------------
download(GEOFABRIC + 'HR_Regions_GDB_V3_3.zip', 'Zone_7_River_regions_Geofabric_V3.3/HR_Regions_GDB_V3_3.zip')
download(GEOFABRIC + 'Geofabric_National_V3_3_PRODUCT_README.txt', 'Zone_7_River_regions_Geofabric_V3.3/Geofabric_National_V3_3_PRODUCT_README.txt')


# ------------ 8. ABARES farm survey (AAGIS) regions --------------
download('https://www.agriculture.gov.au/sites/default/files/documents/aagis_asgs16v1_g5a.shp_.zip',
         'Zone_8_ABARES_AAGIS_regions/aagis_asgs16v1_g5a.shp_.zip')


# ------------ 9. LGA (ABS ASGS, 2025) --------------
download(ABS + 'LGA_2025_AUST_GDA2020.zip', 'Zone_9_LGA_2025/LGA_2025_AUST_GDA2020.zip')


# ------------ 10. Irrigation areas (AIA v1A) --------------
download('https://data.gov.au/data/dataset/3c934692-b670-4608-8f74-ee36583f74c1/resource/'
         '4b926ea7-3453-4194-b402-3e4b7dc76fd6/download/aia__r9ab__00211a02e_sgeo___.zip',
         'Zone_10_Irrigation_areas_AIA/aia__r9ab__00211a02e_sgeo___.zip')
