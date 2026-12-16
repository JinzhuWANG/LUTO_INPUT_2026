"""Download the ABS cattle herd series at 30 June, 2005 to 2025.

    python RAW/ABS_cattle_herd_2024-25.py

Source: ABS, Australian Agriculture: Livestock, 2024-25 (released 28 Apr 2026), data cube 'Cattle herd series 2005 to
2025' (xlsx). These are ABS experimental estimates: one consistent series for 2005-2025.
Used: Table 1, row 'Australia', data item 'Beef cattle - Total (no.)', read by script_2_ABS_cattle_herd.py.
Licence: Creative Commons Attribution 4.0 (ABS).

SOURCES: key = source, release and table; value = the file's URL. The file is saved in RAW/ABS_cattle_herd_2024-25/;
RAW/ABS_cattle_herd_2024-25/sha256sums.tsv records the first download.
"""
import hashlib
import time
import urllib.parse
from pathlib import Path

import requests

SOURCES = {
    'ABS Australian Agriculture: Livestock, 2024-25 release, Cattle herd series 2005 to 2025 (xlsx), Table 1 Beef cattle - Total': 'https://www.abs.gov.au/statistics/industry/agriculture/australian-agriculture-livestock/2024-25/AALDC_Cattle%20herd%20series_2005_to_2025.xlsx',
}

FILE_NAMES = {
}


def file_name(url):
    """The file name a download is saved under: the last part of the URL path, or FILE_NAMES[url] where it is not unique
    or not a file name."""
    return FILE_NAMES.get(url) or urllib.parse.unquote(urllib.parse.urlparse(url).path.rstrip('/').rsplit('/', 1)[-1])


HEADERS = {'User-Agent': 'Mozilla/5.0'}   # Beef Central and MLA refuse the requests default; AgEcon Search answers a
                                          # full browser string with an empty 202 (a bot check), so keep it short


def download(url):
    """The file at url: three tries, 5 and 10 s apart; stops the run with the URL if all three fail."""
    for attempt in range(3):
        try:
            response = requests.get(url, headers=HEADERS, timeout=120)
            response.raise_for_status()
            if response.status_code != 200 or not response.content:
                raise requests.RequestException(f'HTTP {response.status_code}, {len(response.content)} bytes')
            return response.content
        except requests.RequestException as error:
            if attempt == 2:
                raise SystemExit(f'DOWNLOAD FAILED: {url}\n  {error}')
            time.sleep(5 * (attempt + 1))


if __name__ == '__main__':
    # RAW/<Dataset>/sha256sums.tsv is the record of the first download on this machine (git-ignored, like the data). A rerun checks every 'data' file
    # (PDF, xlsx, image) against it and warns on a difference; a 'context' file (a web page, .html / .json) can change
    # on every fetch, is read by no process script, and is not checked. The rerun writes its own record to
    # RAW/<Dataset>/download_record.tsv (git-ignored); without a record it writes sha256sums.tsv.
    script = Path(__file__).resolve()
    here = script.parent / script.stem                         # RAW/<Dataset>/: the downloaded files and their records
    here.mkdir(exist_ok=True)
    reference = here / 'sha256sums.tsv'                       # beside the files it records
    expected = {}
    if reference.exists():
        for line in reference.read_text(encoding='utf-8').splitlines()[1:]:
            fields = line.split('\t')
            expected[fields[2]] = fields[5]
    records = ['key\turl\tfile\trole\tsize_bytes\tsha256\taccessed']
    differences = []
    for key, url in SOURCES.items():
        content = download(url)
        target = here / file_name(url)
        target.write_bytes(content)
        sha256 = hashlib.sha256(content).hexdigest()
        role = 'context' if target.suffix.lower() in ('.html', '.json') else 'data'
        records.append('\t'.join([key, url, target.name, role, str(len(content)), sha256, time.strftime('%Y-%m-%d %H:%M:%S %z')]))
        if not expected:
            status = 'recorded'
        elif role == 'context':
            status = 'context page, not checked'
        else:
            status = 'sha256 matches' if expected.get(target.name) == sha256 else f'WARN: DIFFERS from {reference.name}'
        if status.startswith('WARN'):
            differences.append(f'{target.name}  {url}')
        print(f'{target.name}  {len(content):,} bytes  {status}', flush=True)
    (here / 'download_record.tsv' if expected else reference).write_text('\n'.join(records) + '\n', encoding='utf-8')
    if differences:
        print(f'WARN: {len(differences)} data file(s) differ from {reference.name}; the source may have been replaced:')
        print('\n'.join('  ' + line for line in differences))
