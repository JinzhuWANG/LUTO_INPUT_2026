"""Download the sources of the dressing coefficients: hot standard carcass weight (HSCW) and liveweight (LW) at
entry and exit for Australian grain-fed cattle, and the entry-dressing guide. script_5_Dressing_coefficients.py
transcribes the values and derives the carcass gain per kg of liveweight gain.

    python RAW/Dressing_coefficients.py

Values used, by SOURCES key:
    MLA B.FLT.1022 (2025), short lairage: Table 2 p.21-22, p.12 and p.18; whole-animal HSCW / exit LW 53.0 / 56.1 /
        57.8 % (domestic heifers 75 d; short-fed export 125 d; long-fed Wagyu 340 d), with entry LW.
    FutureBeef (Qld DAF), 'Live assessing to meet market specifications': Table 2, reproducing NSW DPI Primefact 340
        (2007): young cattle at fat score 2 dress 51-54 % (HSCW, about 2 h off pasture); the entry-dressing
        assumption. The Primefact itself is behind a bot filter.
    MLA B.FLT.4017 (2023): Table 1 p.16, p.13; 2,226 steers, 176 d, 54.6 % on exit truck weight.
    MLA B.FLT.4020 (2024): p.14, p.19; long-fed Angus 280 d, 56.7 % (corroborates; no entry weight at day 0, so not
        in the r table).
    MLA P.PSH.1353 (2023): Table 4 p.17, Table 7 p.19; F1 Wagyu 275 d (Beef Central copy of the MLA report).
    MRC M.112 (1996): Table 4 p.10; Beef City trial, about 150 d, 57.3 %.
    MLA M.112B (1996): Table 2.2 p.16; southern steers, 200 d, 55.9 %.
    MRC DAQ.065: Experiment 21414 text; Santa Gertrudis-cross, 208 d.
Herd et al. 2011 (Table 1 p.75, final weight and HSCW) is downloaded by RAW/Feedlot_performance_papers.py.

Licence: copyright MLA / Queensland Government (FutureBeef) / the authors; publicly downloadable; not committed
(Rule 2).

SOURCES: key = source, report number and table/page; value = the file's URL. Files are saved in
RAW/Dressing_coefficients/; RAW/Dressing_coefficients/sha256sums.tsv records the first download.
"""
import hashlib
import time
import urllib.parse
from pathlib import Path

import requests

SOURCES = {
    'MLA B.FLT.1022 (2025), short lairage, Table 2 p.21-22 and p.12, p.18: HSCW/LW 53.0 / 56.1 / 57.8 % (domestic, short-fed export, long-fed Wagyu)': 'https://www.mla.com.au/globalassets/mla-corporate/news-and-events/documents/reports/b.flt.1022-short-lairage-final-report-v2.0.pdf',
    'FutureBeef (Qld DAF), Live assessing to meet market specifications, Table 2 = NSW DPI Primefact 340 (2007) dressing % by fat score (entry dressing 51-54 %)': 'https://futurebeef.com.au/resources/live-assessing-to-meet-market-specifications/',
    'MLA B.FLT.4017 (2023), lairage duration, Table 1 p.16 and p.13: 2,226 steers, 176 days on feed': 'https://www.mla.com.au/contentassets/62eeb72013244406824516de090c8b39/b.flt.4017-final-report-260723.pdf',
    'MLA B.FLT.4020 (2024), long-fed Angus shelter and bedding, p.14 and p.19: 280 days on feed': 'https://www.mla.com.au/globalassets/mla-corporate/research-and-development/final-reports/b.flt.4020-final-report-with-cba-final.pdf',
    'MRC M.112 (1996), Japanese market feedlot trials, Table 4 p.10, Fig. 6 p.8': 'https://www.mla.com.au/contentassets/5b69f6253ff3456fbf89ea1453f718b6/m.112_final_report.pdf',
    'MLA M.112B (1996), Table 2.2 p.16: southern steers, 200-day Japanese market': 'https://www.mla.com.au/contentassets/f3869dc50b1246698eb43951b9dfeb78/m.112b_final_report.pdf',
    'MLA P.PSH.1353 (2023), F1 Wagyu 275 days on feed, Table 4 p.17 and Table 7 p.19 (Beef Central copy)': 'https://www.beefcentral.com/wp-content/uploads/2024/10/p.psh_.1353-mla-final-report-100723.pdf',
    'MRC DAQ.065 (QDPI, about 1995), Experiment 21414 text: Santa Gertrudis-cross, Japanese 200-day': 'https://www.mla.com.au/contentassets/1520500aafcd4f7ea552d07ab6a51f96/daq.065_final_report.pdf',
}

FILE_NAMES = {
    'https://futurebeef.com.au/resources/live-assessing-to-meet-market-specifications/': 'futurebeef_live-assessing.html',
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
