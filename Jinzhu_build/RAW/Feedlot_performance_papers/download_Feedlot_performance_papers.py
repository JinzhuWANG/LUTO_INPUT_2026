"""Download the open-access papers behind the per-band feedlot performance (days on feed, entry and exit liveweight,
daily gain, mortality). Download only; the transcribed values are PROCESSED/Feedlot_band_parameters/.

    python download_Feedlot_performance_papers.py

Wiedemann et al. (2017), Animal Production Science 57, 1149-1162, doi:10.1071/AN15454, Table 1 p.1151, is closed
access: it is not downloaded here (see README.md); only its Crossref record is.
SOURCES: key = source, year and table/page; value = the file's URL. sha256sums.tsv records every download.
"""
import hashlib
import time
import urllib.parse
from pathlib import Path

import requests

SOURCES = {
    'Herd et al. 2011, AFBM Journal 8(1) 73-76, Table 1 p.75 (Angus, 251 days on feed)': 'https://ageconsearch.umn.edu/record/120913/files/Herd_08.pdf',
    'Wiedemann et al. 2017, Animal Production Science 57:1149-1162, doi:10.1071/AN15454 (Crossref record only; paper closed access)': 'https://api.crossref.org/works/10.1071/AN15454',
}

FILE_NAMES = {
    'https://api.crossref.org/works/10.1071/AN15454': 'crossref_AN15454.json',
}


def file_name(url):
    """The file name a download is saved under: the last part of the URL path, or FILE_NAMES[url] where it is not unique
    or not a file name."""
    return FILE_NAMES.get(url) or urllib.parse.unquote(urllib.parse.urlparse(url).path.rstrip('/').rsplit('/', 1)[-1])


HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) '
                         'Chrome/124.0 Safari/537.36'}   # Beef Central and MLA refuse the requests default


def download(url):
    """The file at url: three tries, 5 and 10 s apart; stops the run with the URL if all three fail."""
    for attempt in range(3):
        try:
            response = requests.get(url, headers=HEADERS, timeout=120)
            response.raise_for_status()
            return response.content
        except requests.RequestException as error:
            if attempt == 2:
                raise SystemExit(f'DOWNLOAD FAILED: {url}\n  {error}')
            time.sleep(5 * (attempt + 1))


if __name__ == '__main__':
    # sha256sums.tsv (committed) is the record of the first download, 2026-12-16. A rerun checks every 'data' file
    # (PDF, xlsx, image) against it and warns on a difference; a 'context' file (a web page, .html / .json) can change
    # on every fetch, is read by no process script, and is not checked. The rerun writes its own record to
    # download_record.tsv (git-ignored); without sha256sums.tsv it writes sha256sums.tsv.
    here = Path(__file__).resolve().parent
    reference = here / 'sha256sums.tsv'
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
            status = 'sha256 matches' if expected.get(target.name) == sha256 else 'WARN: DIFFERS from sha256sums.tsv'
        if status.startswith('WARN'):
            differences.append(f'{target.name}  {url}')
        print(f'{target.name}  {len(content):,} bytes  {status}', flush=True)
    (here / ('download_record.tsv' if expected else 'sha256sums.tsv')).write_text('\n'.join(records) + '\n', encoding='utf-8')
    if differences:
        print(f'WARN: {len(differences)} data file(s) differ from sha256sums.tsv; the source may have been replaced:')
        print('\n'.join('  ' + line for line in differences))
