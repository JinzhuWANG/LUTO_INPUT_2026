"""Download the MLA Lot Feeding Briefs and the ALFA/MLA feedlot survey media releases: the quarterly national
survey of accredited feedlots (cattle on feed at quarter end, quarterly turnoff, capacity and utilisation).
script_1_MLA_ALFA_feedlot_survey.py parses them.

    python RAW/MLA_ALFA_feedlot_survey.py

80 PDFs, survey quarters 2007-Q3 to 2026-Q3: one per quarter where the latest release covers the earlier ones, and
both briefs of 2024-Q4, which MLA posted twice under the same name.
Publishers: Meat & Livestock Australia (Lot Feeding Brief, mla.com.au) and the Australian Lot Feeders' Association
(survey media releases, feedlots.com.au). Four older ALFA releases were found only as Beef Central copies
(beefcentral.com); their URLs say so.
Licence: copyright MLA / ALFA; publicly downloadable; not committed (Rule 2).

SOURCES: key = publisher, document and the survey quarter it reports (its latest quarter); value = the PDF's URL.
Each file is saved in RAW/MLA_ALFA_feedlot_survey/ under the name `file_name(url)` gives;
RAW/MLA_ALFA_feedlot_survey/sha256sums.tsv records the first download (see check_record below).
The one misprinted column header found in these PDFs is corrected in script_1 (HEADER_FIXES).
"""
import hashlib
import time
import urllib.parse
from pathlib import Path

import requests

SOURCES = {
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2007-Q3': 'https://www.feedlots.com.au/_files/ugd/f25d7a_223b0c00bd404fec83e665aff5678b45.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2009-Q2': 'https://www.feedlots.com.au/_files/ugd/f25d7a_dfe45aaf2fb248ce9efa9dabba2b9574.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2010-Q1': 'https://www.feedlots.com.au/_files/ugd/f25d7a_0133d73a9c7540639a0af67d75e060da.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2010-Q2': 'https://www.feedlots.com.au/_files/ugd/f25d7a_661c95cb10084698aed55d5463e96e37.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2010-Q4': 'https://www.beefcentral.com/wp-content/uploads/2014/05/feedlot-survey-dec-10.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2011-Q1': 'https://www.beefcentral.com/wp-content/uploads/2014/05/alfa-survey-mar-11.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2011-Q2': 'https://www.feedlots.com.au/_files/ugd/f25d7a_9a458111ad084bb88eb7a1b0101f29f7.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2011-Q3': 'https://www.feedlots.com.au/_files/ugd/f25d7a_4ffa74a75df04b45a165322ba7705627.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2011-Q4': 'https://www.feedlots.com.au/_files/ugd/f25d7a_da9578518b3548cc8c06e28b6b1a482b.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2012-Q1': 'https://www.feedlots.com.au/_files/ugd/f25d7a_9e52021ec8054354ad4c0403210c6031.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2012-Q2': 'https://www.feedlots.com.au/_files/ugd/f25d7a_a6c2a75fda9749cda5322e3527ad07be.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2012-Q3': 'https://www.feedlots.com.au/_files/ugd/f25d7a_4d1a89eb7e534cae902c62687374fdf5.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2012-Q4': 'https://www.feedlots.com.au/_files/ugd/f25d7a_421fe56832e04bc9828a2ad0338c6dc0.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2013-Q1': 'https://www.feedlots.com.au/_files/ugd/f25d7a_ab7917916ac44cd985c379c68df5038a.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2013-Q2': 'https://www.feedlots.com.au/_files/ugd/f25d7a_12e3304a6b574c619806d69f257bc516.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2013-Q3': 'https://www.feedlots.com.au/_files/ugd/f25d7a_ba7308a55e184d6198f63286c926b527.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2014-Q1': 'https://www.beefcentral.com/wp-content/uploads/2014/06/feedlot-survey-march-14.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2014-Q2': 'https://www.feedlots.com.au/_files/ugd/f25d7a_2b61d4685fa3494c9daf9ffc1ee64716.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2014-Q3': 'https://www.beefcentral.com/wp-content/uploads/2014/11/Grainfed-survey-sept14.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2014-Q4': 'https://www.feedlots.com.au/_files/ugd/f25d7a_0afc339cd0f14a6dac479714d4090d70.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2015-Q1': 'https://www.feedlots.com.au/_files/ugd/f25d7a_df490967c3874cdd9c0ebb11248ef675.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2015-Q2': 'https://www.feedlots.com.au/_files/ugd/f25d7a_0b38ac38c9454092914877f96d5e78b1.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2015-Q3': 'https://www.feedlots.com.au/_files/ugd/f25d7a_95b31a30127b487cbfce20a6ec0415c8.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2015-Q4': 'https://www.feedlots.com.au/_files/ugd/f25d7a_5f453175a48044579753c1ea7a72537f.pdf',
    'MLA Lot Feeding Brief, survey quarter 2016-Q2': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lotfeeding-brief_august_2016.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2016-Q3': 'https://www.feedlots.com.au/_files/ugd/f25d7a_bfc0fd2f345445da8f2d9a382505f7cc.pdf',
    'MLA Lot Feeding Brief, survey quarter 2016-Q3': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lotfeeding-brief_november_2016.pdf',
    'MLA Lot Feeding Brief, survey quarter 2016-Q4': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_march-2017.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2017-Q1': 'https://www.feedlots.com.au/_files/ugd/f25d7a_6e98bb3afbb64db08329a23f0efc0e00.pdf',
    'MLA Lot Feeding Brief, survey quarter 2017-Q1': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_may-2017.pdf',
    'MLA Lot Feeding Brief, survey quarter 2017-Q2': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_august-2017.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2017-Q3': 'https://www.feedlots.com.au/_files/ugd/f25d7a_5a96f7860c464d868bba63d262aa617c.pdf',
    'MLA Lot Feeding Brief, survey quarter 2017-Q3': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_september-2017.pdf',
    'MLA Lot Feeding Brief, survey quarter 2017-Q4': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_february-2018.pdf',
    'MLA Lot Feeding Brief, survey quarter 2018-Q1': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_mar_quarter_2018.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2018-Q2': 'https://www.feedlots.com.au/_files/ugd/f25d7a_e50c8530caa447598158f16806cccd47.pdf',
    'MLA Lot Feeding Brief, survey quarter 2018-Q2': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_august-2018.pdf',
    'MLA Lot Feeding Brief, survey quarter 2018-Q3': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_november-19112018.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2018-Q4': 'https://www.feedlots.com.au/_files/ugd/f25d7a_bbaf2fe2879b48e0859fc5d513d190e7.pdf',
    'MLA Lot Feeding Brief, survey quarter 2018-Q4': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_february-2019.pdf',
    'MLA Lot Feeding Brief, survey quarter 2019-Q1': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_may-2019.pdf',
    'MLA Lot Feeding Brief, survey quarter 2019-Q2': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_august-2019.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2019-Q3': 'https://www.feedlots.com.au/_files/ugd/1aacec_9a3814b6303c4fc999a063cdca407bb3.pdf',
    'MLA Lot Feeding Brief, survey quarter 2019-Q3': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_november-2019.pdf',
    'MLA Lot Feeding Brief, survey quarter 2019-Q4': 'https://www.mla.com.au/contentassets/c65b6bdcfc7d429c891a7d305e607127/mla-feb-2020-q4-2019.pdf',
    'MLA Lot Feeding Brief, survey quarter 2020-Q1': 'https://www.mla.com.au/contentassets/eadd8996f98a44cb82225e67d97515c6/mla_lot-feeding-brief-q1-2020.pdf',
    'MLA Lot Feeding Brief, survey quarter 2020-Q2 (MLA contentassets 09cdc6bc)': 'https://www.mla.com.au/contentassets/09cdc6bce76542e6bf1be0357487c7bb/mla-lot-feeding-brief-q2-2020.pdf',
    'MLA Lot Feeding Brief, survey quarter 2020-Q2 (MLA contentassets mla-lot-feeding-brief-august-2020.pdf)': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla-lot-feeding-brief-august-2020.pdf',
    'MLA Lot Feeding Brief, survey quarter 2020-Q3': 'https://www.mla.com.au/contentassets/012580b15b73465eac5b11345676aa01/mla_lot-feeding-brief_q3-2020.pdf',
    'MLA Lot Feeding Brief, survey quarter 2020-Q4': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_february-2021.pdf',
    'MLA Lot Feeding Brief, survey quarter 2021-Q1': 'https://www.mla.com.au/contentassets/7b168c3a45ac4274bf0e160e7a63a97c/mla_lot-feeding-brief_q1-2021.pdf',
    'MLA Lot Feeding Brief, survey quarter 2021-Q2 (MLA contentassets e45f1983)': 'https://www.mla.com.au/contentassets/e45f1983886b4fc1a9c9b29b20414dbb/mla_lot-feeding-brief_q2-2021.pdf',
    'MLA Lot Feeding Brief, survey quarter 2021-Q2': 'https://www.mla.com.au/globalassets/mla-corporate/mla_lot-feeding-brief_august-2021_120821.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2021-Q3': 'https://feedlots.com.au/_files/ugd/f25d7a_df8b4e4926be44daa4791bec323daf69.pdf',
    'MLA Lot Feeding Brief, survey quarter 2021-Q3 (MLA contentassets 7d9ecbd4)': 'https://www.mla.com.au/contentassets/7d9ecbd4af73405bb0065ec54eb0bfb9/mla_lot-feeding-brief_q3-2021.pdf',
    'MLA Lot Feeding Brief, survey quarter 2021-Q3': 'https://www.mla.com.au/globalassets/mla-corporate/docs/mla_lot-feeding-brief_november-2021_181121.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2021-Q4': 'https://www.feedlots.com.au/_files/ugd/c95912_4368824bb67b4076b5e6b4a8eee3c51c.pdf',
    'MLA Lot Feeding Brief, survey quarter 2021-Q4': 'https://www.mla.com.au/contentassets/e11f98e863f4494aa08e792ef2e9d280/mla_lot-feeding-brief_q4-2021.pdf',
    'MLA Lot Feeding Brief, survey quarter 2022-Q1': 'https://www.mla.com.au/contentassets/419a190add3246da8b6b83ad577f4fb9/mla_lot-feeding-brief_q1-2022.pdf',
    'MLA Lot Feeding Brief, survey quarter 2022-Q2': 'https://www.mla.com.au/contentassets/80aacf86abd64d91a2ab68b9ff9976cb/mla_lot-feeding-brief_q2-2022.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2022-Q3': 'https://www.feedlots.com.au/_files/ugd/f25d7a_728a6cc325134552b4b1afcf5ad86438.pdf',
    'MLA Lot Feeding Brief, survey quarter 2022-Q3': 'https://www.mla.com.au/contentassets/49898e4ad80740dfa2694b034650d07e/mla_lot-feeding-brief-q3-2022.pdf',
    'MLA Lot Feeding Brief, survey quarter 2022-Q4': 'https://www.mla.com.au/contentassets/5300ec2761664601ac3fbfbe21bda0a6/mla_lot-feeding-brief_q4-2022.pdf',
    'MLA Lot Feeding Brief, survey quarter 2023-Q1': 'https://www.mla.com.au/contentassets/988ff2c4aa184762aed6eee8dac3f6f2/mla_lot-feeding-brief_may-q1-2023-report.pdf',
    'MLA Lot Feeding Brief, survey quarter 2023-Q2': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_june-2023_080823.pdf',
    'MLA Lot Feeding Brief, survey quarter 2023-Q3': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_november-2023_101123.pdf',
    'MLA Lot Feeding Brief, survey quarter 2023-Q4': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_feb-2024_270224.pdf',
    'MLA Lot Feeding Brief, survey quarter 2024-Q1': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_may-2024_170524.pdf',
    'MLA Lot Feeding Brief, survey quarter 2024-Q2': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_august-2024_220824.pdf',
    'MLA Lot Feeding Brief, survey quarter 2024-Q3': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_november-2024_151124_revised.pdf',
    'MLA Lot Feeding Brief, survey quarter 2024-Q4 (MLA contentassets 33ddf482)': 'https://www.mla.com.au/contentassets/33ddf48218a24f839c5c58511e32bf3b/mla_lot-feeding-brief_2024-q4.pdf',
    'MLA Lot Feeding Brief, survey quarter 2024-Q4 (MLA contentassets a5e77d84)': 'https://www.mla.com.au/contentassets/a5e77d84e3144e328c68b22ee3e6328d/mla_lot-feeding-brief_2024-q4.pdf',
    'MLA Lot Feeding Brief, survey quarter 2025-Q1': 'https://www.mla.com.au/contentassets/6a81aaabe04b4803bf854c29ea81aad7/mla_lot-feeding-brief_may-2025_140525.pdf',
    'ALFA/MLA National Accredited Feedlot Survey media release, survey quarter 2025-Q2': 'https://www.feedlots.com.au/_files/ugd/7c4e35_d93caf117d5a4159a3b41b0d06541bdc.pdf',
    'MLA Lot Feeding Brief, survey quarter 2025-Q2': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/lot-feeding-brief_august-2025_210825.pdf',
    'MLA Lot Feeding Brief, survey quarter 2025-Q3': 'https://www.mla.com.au/globalassets/mla-corporate/news-and-events/documents/reports/mla_lot-feeding-brief_november-2025_2271125.pdf',
    'MLA Lot Feeding Brief, survey quarter 2025-Q4': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/mla_lot-feeding-brief_march-2026_100326.pdf',
    'MLA Lot Feeding Brief, survey quarter 2026-Q1': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/lot-feeding-brief_may-2026_250526.pdf',
    'MLA Lot Feeding Brief, survey quarter 2026-Q2': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/lot-feeding-brief-q2-2026.pdf',
    'MLA Lot Feeding Brief, survey quarter 2026-Q3': 'https://www.mla.com.au/globalassets/mla-corporate/prices--markets/documents/trends--analysis/lot-feeding-brief/lot-feeding-brief_november-2026_171126.pdf',
}


def file_name(url):
    """The URL's file name; an MLA 'contentassets' file is prefixed with 8 characters of its folder, as two quarters
    have briefs of the same name in different folders; a feedlots.com.au file is prefixed with 'alfa_'."""
    parts = urllib.parse.urlparse(url).path.split('/')
    name = urllib.parse.unquote(parts[-1])
    if 'contentassets' in parts:
        return parts[parts.index('contentassets') + 1][:8] + '_' + name
    if 'feedlots.com.au' in url:
        return 'alfa_' + name
    return name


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
