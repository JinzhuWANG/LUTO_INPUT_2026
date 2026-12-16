"""Download the two published charts of feedlot turnoff by length of days on feed (DOF), and the two pages that print the
only published numbers. Download only; the pixel-digitising is PROCESSED/DOF_turnoff_charts/.

    python download_DOF_turnoff_charts.py

- MLA slide 'Quarterly turnoff by length of Days on Feed' (Source: MLA, ALFA): 100 % stacked area, Sep-14 to Mar-25,
  bands 0-100 / 100-199 / 200-299 / 300+ DOF, with a pie 'Turnoff - Q1 2025' printing 20.0 / 66.2 / 5.1 / 8.7 %.
  Published in Beef Central, 9 Jul 2025 (the article's text calls the pie's figures the December 2024 quarter; the
  slide's own title and series end say Q1 2025).
- ALFA chart 'Quarterly feedlot turnoff by days on feed - historic', Sep-qtr 2026 release: 100 % stacked area,
  Mar-15 to Sep-26, bands <60 / 60-99 / 100-199 / 200-299 / 300+ DOF; the release text prints the Sep-qtr 2026
  shares 11.5 % (< 100 d), 72.8 % (100-199 d), 15.7 % (200+ d).

SOURCES: key = source, date and figure; value = the file's URL. sha256sums.tsv records every download.
"""
import hashlib
import time
import urllib.parse
from pathlib import Path

import requests

SOURCES = {
    'MLA/ALFA slide, Quarterly turnoff by length of Days on Feed, Sep-14 to Mar-25 (Beef Central, 9 Jul 2025, Slide1-1.jpg)': 'https://www.beefcentral.com/wp-content/uploads/2025/07/Slide1-1.jpg',
    'Beef Central, 9 Jul 2025, Segmented days-on-feed data adds value to quarterly feedlot industry surveys (article with the slide)': 'https://www.beefcentral.com/news/segmented-days-on-feed-data-adds-value-to-quarterly-feedlot-industry-surveys/',
    'ALFA, Sep-qtr 2026 survey release, chart Quarterly feedlot turnoff by days on feed - historic, Mar-15 to Sep-26': 'https://static.wixstatic.com/media/7c4e35_62f0370a242443bb97d3a01eb4ed48ef~mv2.png',
    'ALFA, Sep-qtr 2026 survey release (text: 11.5 / 72.8 / 15.7 % of turnoff by DOF)': 'https://www.feedlots.com.au/post/australian-feedlot-sector-continues-to-break-capacity-and-cattle-on-feed-records',
}

FILE_NAMES = {
    'https://www.beefcentral.com/news/segmented-days-on-feed-data-adds-value-to-quarterly-feedlot-industry-surveys/': 'beefcentral_2025-07-09_segmented-days-on-feed.html',
    'https://static.wixstatic.com/media/7c4e35_62f0370a242443bb97d3a01eb4ed48ef~mv2.png': 'alfa_Sep-qtr-2026_DOF_chart.png',
    'https://www.feedlots.com.au/post/australian-feedlot-sector-continues-to-break-capacity-and-cattle-on-feed-records': 'alfa_Sep-qtr-2026_release.html',
    'https://www.beefcentral.com/wp-content/uploads/2025/07/Slide1-1.jpg': 'mla_slide_DOF_turnoff_Sep14-Mar25.jpg',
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
