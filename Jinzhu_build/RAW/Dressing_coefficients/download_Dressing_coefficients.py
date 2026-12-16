"""Download the sources of the dressing coefficients: carcass weight (HSCW) over liveweight at feedlot exit, and the
liveweight and carcass weights from which the carcass gain per kg of liveweight gain is derived. Download only; the
derivation is PROCESSED/Dressing_coefficients/. Herd et al. 2011 (final weight and HSCW, Table 1) is downloaded by
RAW/Feedlot_performance_papers/.

    python download_Dressing_coefficients.py

SOURCES: key = source, report number and table/page; value = the file's URL. sha256sums.tsv records every download.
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
