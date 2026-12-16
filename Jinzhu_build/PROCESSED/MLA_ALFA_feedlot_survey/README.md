# Cattle on feed, turnoff and capacity from the feedlot survey

`process_MLA_ALFA_feedlot_survey.py` extracts the text of every PDF in `RAW/MLA_ALFA_feedlot_survey/` with
`pdftotext -raw` and reads the national quarterly figures. For each quarter it takes the most recent document that
reports it; earlier documents' values are kept, and disagreements are logged.

| File | Content |
|---|---|
| `mla_feedlot_quarterly.csv` | per quarter and source document: on feed at quarter end, turnoff, capacity, utilisation; the row used is marked `used` in `note` |
| `mla_feedlot_annual.csv` | per calendar year (CY) and financial year (FY): turnoff sum, mean of the four quarter-end on-feed counts, implied days on feed = 365 x mean on feed / turnoff |
| `parse_log.txt` | what was read from each PDF, the header fix applied, the disagreements |
| `header_fixes.tsv` | **hand-written input**, kept in git: the one misprinted column header found (see below) |

The parser was written by Denethor for the review (2026-12-16); only the way it reads the source list (the RAW
script's `SOURCES` dict) was changed.

Checked against the review's tables (built with xpdf `pdftotext` 4.00):
- `mla_feedlot_annual.csv` is identical, and so is every `used` row of the quarterly table.
- One unused row differs: with poppler 26.12 the 2016-Q1 turnoff is not read from the August 2016 brief, a document
  superseded by the 2017-Q1 release, which is the one used.

Used in steps 1-2 of `PROCESSED/Feedlot_gain_share/`: CY2010-2025 mean on feed and implied days.

## header_fixes.tsv: the misprint, traced

| | |
|---|---|
| Document | MLA Lot Feeding Brief, August 2017 (survey quarter 2017-Q2), `mla_lot-feeding-brief_august-2017.pdf` |
| Where | page 1, Table 1 'MLA/ALFA Survey of feedlot activity', row Australia |
| What it prints | the year-ago columns are headed Dec-16 for capacity, cattle on feed and utilisation: 1,240,389 / 910,967 / 73 % |
| Why it is wrong | 910,967 is the cattle on feed at **Jun-16**: page 2 of the same brief (Tables 2-3, column Jun-16, Total 910,967) and the 2016-Q2 brief give it for June 2016. The capacity 1,240,389 is the real Dec-16 value. |
| Fix | the on-feed value 910,967 is assigned to 2016-Q2 (not 2016-Q4); the utilisation 73 % (= 910,967 / 1,240,389, Jun-16 on feed over Dec-16 capacity) is dropped |

The parser logs every use of the fix (`FIX ...` lines in `parse_log.txt`). After the fix, this brief is the latest
release reporting 2016-Q2, so its 910,967 is the 2016-Q2 value used; it equals the value in the 2016-Q2 brief itself.
Without the fix, 910,967 would have replaced the Dec-16 on-feed count. The 2016-Q4 value used comes from the
February 2018 brief.
