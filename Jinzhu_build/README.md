# Jinzhu_build: share of Australian beef that is feedlot liveweight gain, 2010-2100

Builds g(t), the share of Australian beef (carcass weight) that is liveweight gain made in feedlots, for three
scenarios of cattle on feed (Low, Medium, High), 2010-2100. It is the input the feedlot module of luto-2.0
(pull request 255) reads in place of Xinhao_build's feedlot cattle share; LUTO turns it into the off-land share of
beef itself, (g(t) - g_base) / (1 - g_base). Built 2026-12-16 for the review of that pull request (#135).

## LUTO layer supplied (Rule 4)

| Output | Goes under | LUTO input |
|---|---|---|
| `PROCESSED/Feedlot_gain_share/feedlot_gain_share.csv` | **Layer 5. Tables that are not spatial** | new table for the feedlot module (ITEM 'beef meat'); replaces the feedlot cattle share series of Xinhao_build |
| `PROCESSED/Feedlot_feed_and_GHG/feedlot_feed_ghg.csv` | **Layer 5. Tables that are not spatial** | new table for the feedlot module: extra crop feed and feedlot-stage emissions per tonne of feedlot carcass gain (step 8) |

Columns: YEAR (2010-2100), SCENARIO (Low, Medium, High), ITEM ('beef meat'), VALUE (g, a fraction), UNIT.

Columns of `feedlot_feed_ghg.csv`: FEED_EFFICIENCY (BAU, High), CONVERGENCE (2050, 2100), YEAR (2010-2100), TYPE
(feed, ghg), ITEM (a LUTO commodity, or 'Enteric fermentation (CH4)' and 'Manure (CH4 and N2O)'), VALUE, UNIT.

## Rebuild

From the `Jinzhu_build` folder, on Linux, macOS or Windows (conda or mamba). One script per dataset or step; the
numbers give the order.

```
conda env create -f environment.yml          # python 3.12, requests, pandas, numpy, openpyxl, pillow, matplotlib,
conda activate jinzhu_build                  # and poppler 26.12 (pdftotext), all from conda-forge

python RAW/MLA_ALFA_feedlot_survey.py        # downloads, about 49 MB in all
python RAW/ABS_cattle_herd_2024-25.py
python RAW/ABS_livestock_products_Sep2026.py
python RAW/DOF_turnoff_charts.py
python RAW/Feedlot_performance_papers.py
python RAW/Dressing_coefficients.py
python RAW/FoodDemand_feed_rations.py /path/to/au.food.demand   # private: copied from a local clone, not downloaded

python script_1_MLA_ALFA_feedlot_survey.py   # processing: script_1..6 are independent (each needs only its own download)
python script_2_ABS_cattle_herd.py
python script_3_ABS_livestock_products.py
python script_4_DOF_turnoff_charts.py
python script_5_Dressing_coefficients.py
python script_6_Feedlot_band_parameters.py
python script_7_Feedlot_gain_share.py        # reads the outputs of script_1..6
python script_8_Feedlot_feed_and_GHG.py      # reads the outputs of script_5..7 and the food demand feed rations: run it last
```

To save time, run the six downloads at once, start each script_1..6 as soon as its own download is done, and run
script_7 once all six have passed. Each script needs only these files:

| Script | Reads |
|---|---|
| script_1 | `RAW/MLA_ALFA_feedlot_survey/` (the largest download: 80 PDFs) |
| script_2 | `RAW/ABS_cattle_herd_2024-25/` |
| script_3 | `RAW/ABS_livestock_products_Sep2026/` |
| script_4 | `RAW/DOF_turnoff_charts/` |
| script_5 | nothing downloaded (the values are written out in the script; the PDFs in `RAW/Dressing_coefficients/` are its sources) |
| script_6 | nothing downloaded (the values are written out in the script; the papers in `RAW/Feedlot_performance_papers/` are its sources) |
| script_7 | `PROCESSED/` of script_1..6 |
| script_8 | `PROCESSED/` of script_5..7, and `RAW/FoodDemand_feed_rations/` |

The whole run of steps 1-7 takes about 3 minutes one after the other (2026-12-16, on a fast connection; most of it is the 80 PDFs
of RAW/MLA_ALFA_feedlot_survey.py), less when run as below.

**If creating the env is slow** (it can sit at "Collecting package metadata" for many minutes): check
`conda --version`. Below 23.10, conda solves with its old classic solver. Run once
`conda install -n base conda-libmamba-solver`, then `conda env create -f environment.yml --solver=libmamba`.
Or use mamba / Miniforge, which solve fast by default.

**Checks.** Each processing script ends by checking its own outputs against the build of 2026-12-16, each within a
stated tolerance. It prints PASS or FAIL per item and exits with code 1 on any FAIL. Expected values:

| Script | Item | Expected | Tolerance |
|---|---|---|---|
| script_1 | mean cattle on feed CY2010 / CY2025 (head) | 751,304 / 1,552,433 | 0 |
| script_1 | implied days on feed CY2010 / CY2025 | 108.2 / 154.7 | 0.05 |
| script_2 | beef cattle herd 30 June 2010 / 2025 (head) | 26,522,869 / 27,595,693 | 0 |
| script_3 | beef and veal produced CY2010 (t) | 2,128,598 | 1 |
| script_4 | ALFA chart Sep-26, <100 d / 100-199 d (%; release text) | 11.5 / 72.8 | 1.5 |
| script_4 | MLA slide Mar-25, <100 d / 100-199 d (%; slide pie) | 20.0 / 66.2 | 1.5 |
| script_5 | r <100 d at entry DP 0.525 (B.FLT.1022 domestic) | 0.5436 | 0.0005 |
| script_5 | median r of the 8 export / long-fed datasets at 0.525 | 0.6215 | 0.0005 |
| script_5 | dressing defaults <100 d / 300+ d | 0.55 / 0.62 | 0 |
| script_6 | liveweight daily gain <100 / 100-199 / 200-299 / 300+ d | 1.754 / 1.848 / 1.079 / 0.991 | 0.0005 |
| script_7 | reproduction of the review (7 items, START 2025 observed, uniform 0.5) | see below | as stated |
| script_7 | s 2010 / s 2025 (% of beef herd on feed) | 2.8327 / 5.6256 | 0.0005 |
| script_7 | liveweight gain net of mortality, min / max 2010-2025 | 1.5434 / 1.6559 | 0.001 |
| script_7 | A 2010 (t carcass gain made in feedlots) | 261,824 | 262 |
| script_7 | g_2010 | 0.1230 | 0.0005 |
| script_7 | g 2030 Low / Medium / High | 0.2202 / 0.2485 / 0.2585 | 0.0005 |
| script_7 | g 2050 Low / Medium / High | 0.2202 / 0.2842 / 0.4116 | 0.0005 |
| script_7 | feedlot_gain_share.csv: 273 rows, years 2010-2100 per scenario, VALUE in [0, 1] | yes | |
| script_8 | Table 5 rations of the three classes sum to 1,000 kg | yes | 0.05 |
| script_8 | feedlot-stage GHG, kg CO2-e per kg carcass gain, 2010 / 2026 on | 9.4632 / 9.7579 | 0.0005 |
| script_8 | ration, t per t carcass gain, winter cereals 2010 / summer cereals 2026 on | 4.9051 / 3.4239 | 0.0005 |
| script_8 | short-fed ration dry matter, fraction of as fed | 0.8067 | 0.00005 |
| script_8 | oil conversion factor read from the food demand model | 0.45 | 0 |
| script_8 | demand model beef feed, winter cereals, BAU (t per t dressed weight) | 0.9697 | 0.0005 |
| script_8 | feedlot_feed_ghg.csv: 2,912 rows (4 feed settings x 91 years x 8 items) | 2,912 | 0 |

**Download records.** Each download script writes `RAW/<Dataset>/sha256sums.tsv` on its first run (key, URL, file,
role, size, sha256, access time). A later run checks every **data** file (PDF, xlsx, image) against it and prints
`WARN` with the file and URL if one differs or comes back empty. A **context** file (a web page) is fetched but not
checked: pages change on every fetch, and no script reads them. Like the data, the record is not committed. Each
person's first download is their own reference; the sha256 values of the build of 2026-12-16 are on N: in
`Jinzhu_build/RAW/<Dataset>/sha256sums.tsv`.

**Tested** (2026-12-16, a fresh clone into an empty folder and a fresh env from `environment.yml`):
- Linux (WSL2, conda 26.7.3): env created in 22 s; downloads and script_1..7, run in parallel as above, in 129 s;
  40 PASS, 0 FAIL, no download WARN; `feedlot_gain_share.csv` sha256 bd639c5d...
- Windows (Windows Server 2025, conda 23.7.2): env created with `--solver=libmamba` in 394 s (the classic solver of
  conda below 23.10 stalled for over 10 min, see the conda note above); downloads in parallel in 72 s, script_1..7 one
  after the other in 36 s; 40 PASS, 0 FAIL, no download WARN; `feedlot_gain_share.csv` sha256 bd639c5d... once its
  CRLF line endings are made LF (the run came before the line-ending change below).
- Versions on both: Python 3.12.16, requests 2.34.2, pandas 3.0.6, numpy 2.4.6, openpyxl 3.1.5, pillow 13.0.0,
  matplotlib 3.11.2, poppler 26.12.0.
- The outputs are byte-identical on Linux and Windows: the pandas CSVs are written with `lineterminator='\n'`, and the
  four written by Python's `csv` module (script_1, the two digitisers) end their lines in `\r\n` on every system.

**No data is committed**, raw or processed. `.gitignore` ignores every RAW data folder and `PROCESSED/` whole. git
keeps only:
- the download scripts `RAW/<Dataset>.py` (the docstring describes the source, licence and files; the `SOURCES` dict
  holds the URLs);
- the processing scripts `script_1..7_*.py`, and `tools/` (the two digitisers, run by script_4);
- this README and `environment.yml`.

The one hand-made input, the correction of a misprinted column header, is the `HEADER_FIXES` constant in script_1.

Downloads use `requests` (three tries; User-Agent `Mozilla/5.0`) and write into `RAW/<Dataset>/`. This is stricter
than the repository's top-level `.gitignore`, which commits tabular PROCESSED outputs.

## Datasets

| RAW / PROCESSED folder | What | Used in |
|---|---|---|
| `MLA_ALFA_feedlot_survey` | 80 MLA Lot Feeding Briefs and ALFA/MLA survey releases, 2007-Q3 to 2026-Q3: cattle on feed at quarter end, quarterly turnoff, capacity | steps 1-2 |
| `ABS_cattle_herd_2024-25` | ABS beef cattle herd at 30 June, 2005-2025 (Australian Agriculture: Livestock 2024-25) | step 1 |
| `ABS_livestock_products_Sep2026` | ABS 7215.0 beef and veal produced (t carcass weight), cattle and calves slaughtered | step 5 |
| `DOF_turnoff_charts` | the MLA slide (Sep-14 to Mar-25) and ALFA chart (Mar-15 to Sep-26) of turnoff by days on feed, pixel-digitised | step 3 |
| `Feedlot_performance_papers` / `script_6_Feedlot_band_parameters.py` | days on feed, daily gain, mortality per band (Wiedemann et al. 2017 Table 1; Herd et al. 2011 Table 1) | steps 3-4 |
| `Dressing_coefficients` | carcass gain per kg liveweight gain (MLA B.FLT.1022, B.FLT.4017, B.FLT.4020, P.PSH.1353, Herd 2011, MRC M.112, M.112B, DAQ.065; entry dressing from Primefact 340 via FutureBeef) | step 4 |
| `script_7_Feedlot_gain_share.py` | steps 1-7 and the output table | output |
| `FoodDemand_feed_rations` | feed conversion ratio and feed split of beef in the food demand model (au.food.demand `Feed_module/Feed_rations_AUS.xlsx`, **private**, copied and checked by sha256) | step 8 |
| `script_8_Feedlot_feed_and_GHG.py` | step 8: rations (Wiedemann et al. 2017 Table 5 and Table 1) and emissions (Table 9 and p.1155) per tonne of feedlot carcass gain | output |

## Method

Every year t is a calendar year.

1. **On-feed share** s(t), 2010-2025 = MLA/ALFA calendar-year mean of the four quarter-end counts of cattle on feed /
   ABS beef cattle herd at 30 June ('Beef cattle - Total', Australia, 2024-25 release).
2. **Implied days on feed** = 365 x mean on feed / calendar-year turnoff (survey). Used for the 2010-2013 mix and as
   a check.
3. **Days-on-feed mix**: the year's mean of the digitised quarterly turnoff shares per band (<100, 100-199, 200-299,
   300+; ALFA chart 2015-2025, MLA slide 2014). 2010-2013 are not published: the 2014-2015 mean mix, with share moved
   between <100 and 100-199 so that the mix's days equal the survey days (**assumption**). Stock share = turnoff share
   x band days (69 / 125 / 265 / 346), normalised.
4. **Feedlot carcass gain** A(t) = mean on feed x 365 x sum over bands of (stock share x ADG x (1 - mortality) x
   dressing). ADG 1.754 / 1.848 / 1.079 / 0.991 kg/head/day; mortality 0.008 / 0.007 / 0.014 / 0.021; dressing per
   band below.
5. **g_2010** = A(2010) / ABS beef and veal produced, CY2010 (2,128,598 t).
6. **Scenarios** of s, 2026-2100, flat after 2050, from the START level L; b = OLS slope of s over 2010-2025
   (0.175 percentage points a year). Low: s = L. Medium: damped trend, phi 0.9. High: linear trend b to 2050.
7. **g(t)** = g_2010 x s(t) / s(2010) x C(t) / C(2010), where C is the carcass gain per head on feed per day of
   step 4; C for 2026+ = the 2022-2025 mean. Beef per head of the herd is held at its 2010 level.

### Settings (top of `script_7_Feedlot_gain_share.py`)

| Setting | Default (final) | Other value (reproduction check only) |
|---|---|---|
| `START` | `'2023-2025 mean'`: L = mean s of 2023-2025 = 5.03 % | `'2025 observed'`: L = 5.63 % |
| `DRESSING` | `'per band 0.55/0.62'`: 0.55 for <100 d, 0.62 for 100 d and over | `'uniform 0.5 (PR / demand model LW_DW)'` |

### Results

g under the defaults: g_2010 = **0.1230**.

| Year | Low | Medium | High |
|---|---|---|---|
| 2010 | 12.3 % | 12.3 % | 12.3 % |
| 2025 | 24.8 % | 24.8 % | 24.8 % |
| 2026 | 22.0 % | 22.7 % | 22.8 % |
| 2030 | 22.0 % | 24.9 % | 25.9 % |
| 2050 (held to 2100) | 22.0 % | 28.4 % | 41.2 % |

All four combinations of the settings: `PROCESSED/Feedlot_gain_share/options.csv`.

**The 2025 to 2026 step down.** 2025 is a cyclical high: record numbers on feed while the herd fell, and record
slaughter. Starting the scenarios from the 2023-2025 mean (5.03 %) instead of the 2025 value (5.63 %) gives the
step from 24.8 % to 22-23 %. The observed g of 2025 (A / beef and veal of the year, 0.19) is lower than the modelled
0.25, because record slaughter raised the year's beef output well above its 2010 level per head of herd.

**Reproduction check** (`reproduction_check.txt`, written by every run): START '2025 observed' with uniform 0.5
gives s 2010 2.83 %, 2025 5.63 %; A(2010) 220,792 t (the review's 220,810 used ADG 1.08 for 200-299 d, here 1.079 as
computed); g_2010 0.1037; g 2050 Low 20.1 %, Medium 25.3 %, High 35.7 %: all as in the review.

### Dressing (step 4)

Definitions (hot standard carcass weight HSCW, full liveweight LW):
- whole-animal dressing = HSCW / exit LW;
- carcass gain per kg LW gain r = (HSCW - DP_entry x entry LW) / (exit LW - entry LW).

The feedlot adds liveweight GAIN, so r is the factor; the carcass the animal carried at entry is not the feedlot's.
- **0.55 for <100 d**: the one measured short-fed dataset (B.FLT.1022 domestic heifers) gives r = 0.50-0.59 over an
  entry dressing of 54-51 %. The mid-point is 0.55 (0.544 at 52.5 %).
- **0.62 for 100 d and over**: the median of eight export / long-fed datasets at 52.5 % entry dressing (0.6215). Their
  range over 51-54 % is 0.55-0.70, 0.58-0.68 at 52.5 %.
- **Caveat: entry dressing is assumed, not measured.** No open source measures it. The range 51-54 % is NSW DPI
  Primefact 340's guide for young cattle at fat score 2, via FutureBeef Table 2.
- **For comparison, whole-animal dressing** in B.FLT.1022 Table 2 is 53.0 / 56.1 / 57.8 % (domestic, short-fed
  export, long-fed Wagyu). Uniform 0.5 is below every measured Australian value found (53-58 %) and below every r.

Details and the per-dataset table: section `script_5_Dressing_coefficients.py` below.

### Capacity: is High plausible? (context; not an input of this build)

- National feedlot capacity rose from 1.28 M head (2010) to 1.72 M (2025), and utilisation from about 59 % to 90 %
  (survey).
- High reaches 9.99 % in 2050 under START '2025 observed', about 2.76 M head at the 2025 herd. That needs capacity to
  grow about 2.2-2.3 % a year at 90-93 % utilisation, between the 2010-2025 rate (2.0 % a year) and the 2015-2025
  rate (3.7-3.9 % a year).
- ALFA's president (July 2026) expects 2-2.5 M head on feed by 2035.
- In the US, cattle on feed are 16-19.5 % of non-dairy cattle.
- So High is plausible, not extreme. Under the default START it reaches 9.39 %, about 2.59 M head.

## Processing scripts

One script per step, run in number order from the `Jinzhu_build` folder. Each writes to `PROCESSED/<Step>/` and ends with its own checks (PASS / FAIL per item; exit code 1 on any FAIL).

### `script_1_MLA_ALFA_feedlot_survey.py`: Cattle on feed, turnoff and capacity from the feedlot survey

`script_1_MLA_ALFA_feedlot_survey.py` extracts the text of every PDF in `RAW/MLA_ALFA_feedlot_survey/` with
`pdftotext -raw` and reads the national quarterly figures. For each quarter it takes the most recent document that
reports it; earlier documents' values are kept, and disagreements are logged.

| File | Content |
|---|---|
| `mla_feedlot_quarterly.csv` | per quarter and source document: on feed at quarter end, turnoff, capacity, utilisation; the row used is marked `used` in `note` |
| `mla_feedlot_annual.csv` | per calendar year (CY) and financial year (FY): turnoff sum, mean of the four quarter-end on-feed counts, implied days on feed = 365 x mean on feed / turnoff |
| `parse_log.txt` | what was read from each PDF, the header fix applied, the disagreements |
| `HEADER_FIXES` in script_1 | **hand-written input**: the one misprinted column header found (see below) |

The parser was written by Denethor for the review (2026-12-16); only the way it reads the source list (the RAW
script's `SOURCES` dict) was changed.

Checked against the review's tables (built with xpdf `pdftotext` 4.00):
- `mla_feedlot_annual.csv` is identical, and so is every `used` row of the quarterly table.
- One unused row differs: with poppler 26.12 the 2016-Q1 turnoff is not read from the August 2016 brief, a document
  superseded by the 2017-Q1 release, which is the one used.

Used in steps 1-2 of `PROCESSED/Feedlot_gain_share/`: CY2010-2025 mean on feed and implied days.

#### HEADER_FIXES: the misprint, traced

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

### `script_2_ABS_cattle_herd.py`: Beef cattle herd at 30 June

`script_2_ABS_cattle_herd.py` reads Table 1 of the ABS cube, row Australia, 'Beef cattle - Total (no.)'.
- The cube labels years as financial years: '2009-10' is the herd at 30 June 2010, written as YEAR 2010.
- Output: (in `PROCESSED/ABS_cattle_herd_2024-25/`) `abs_beef_cattle_herd.csv` (YEAR, ITEM, VALUE, UNIT = head, 2005-2025) and `abs_beef_cattle_herd.png`.
- Used in step 1 of `PROCESSED/Feedlot_gain_share/` (the denominator of the on-feed share).

### `script_3_ABS_livestock_products.py`: Beef and veal produced, by year

`script_3_ABS_livestock_products.py` sums the quarterly ABS series by calendar year (CY: Mar, Jun, Sep and Dec
quarters of the year) and financial year (FY t: Sep and Dec of t-1, Mar and Jun of t). Only complete years are written.

| Item | Series | Unit |
|---|---|---|
| beef produced (cattle excl. calves) | A117733801R | t carcass weight |
| veal produced (calves) | A117733887R | t carcass weight |
| beef and veal produced | the sum of the two | t carcass weight |
| cattle slaughtered (excl. calves) | Table 3 | head |
| calves slaughtered | Table 4 | head |

- Output: (in `PROCESSED/ABS_livestock_products_Sep2026/`) `abs_beef_veal_production.csv` (YEAR, BASIS, ITEM, VALUE, UNIT) and `abs_beef_veal_production.png`.
- Used in step 5 of `PROCESSED/Feedlot_gain_share/`: CY2010 beef and veal is 2,128,598 t.

### `script_4_DOF_turnoff_charts.py`: Turnoff by days on feed: digitised

`script_4_DOF_turnoff_charts.py` runs the two digitisers on the RAW images:
- `tools/digitise_mla_slide.py` (MLA slide, Sep-14 to Mar-25);
- `tools/digitise_alfa_chart.py` (ALFA chart, Mar-15 to Sep-26).

Both were written by Denethor for the review and are used unchanged; their docstrings give the method in full.

**Method.**
- The plot box and the y scale (0-100 %) are found from the axis labels, and the quarter positions from the year
  labels.
- Each quarter's column is read 3 px wide; each band's height is the run of pixels nearest its legend colour. The
  thin '<60' band is found by colour unmixing where it has no pure pixels.
- The precision is about +-1 percentage point.

**Checks** (`check_digitised.txt`, `check_digitised_alfa.txt`; the overlays show every boundary read):
- the slide's last quarter against its own pie 'Turnoff - Q1 2025' (20.0 / 66.2 / 5.1 / 8.7 %);
- the ALFA chart's Sep-26 quarter against the release text (11.5 / 72.8 / 15.7 %);
- the two charts against each other over Mar-15 to Mar-25: RMS 0.22 pp at zero lag, and 2.8 pp at one quarter off,
  which confirms the date alignment.

| File | Content |
|---|---|
| `dof_turnoff_digitised_mla_slide.csv`, `dof_turnoff_digitised_alfa_chart.csv` | year, quarter, band, share of turnoff (%), the pixels read, the source file, sha256 and URL. The ALFA table also has the band '<100' = <60 + 60-99 |
| `overlay_*.png`, `check_*.txt` | the visual and numerical checks |

The values are identical to the review's digitised tables.

Used in step 3 of `PROCESSED/Feedlot_gain_share/`: the annual mean of the quarters, ALFA for 2015-2025 and MLA for
2014.

### `script_5_Dressing_coefficients.py`: Carcass gain per kg of liveweight gain

`script_5_Dressing_coefficients.py` transcribes the measured datasets (entry LW, exit LW, HSCW, with table and page)
and derives the per-band coefficients.

**Definitions** (hot standard carcass weight HSCW, full liveweight LW):
- whole-animal dressing DP_exit = HSCW / exit LW;
- carcass gain per kg LW gain r = (HSCW - DP_entry x entry LW) / (exit LW - entry LW).

A feedlot adds liveweight gain, so r converts it to carcass. **DP_entry is assumed, not measured** in any open
source: r is given at 51 / 52.5 / 54 %, the NSW DPI Primefact 340 range for young cattle at fat score 2 (via
FutureBeef Table 2).

**Defaults** (user decision, 2026-12-16):

| Band | r | Derivation |
|---|---|---|
| <100 | **0.55** | the one measured short-fed dataset, B.FLT.1022 domestic heifers: r 0.50-0.59 over DP_entry 54-51 % (0.544 at 52.5 %); the mid-point, rounded |
| 100-199, 200-299, 300+ | **0.62** | median of the eight export / long-fed datasets at DP_entry 52.5 % (0.6215); range 0.55-0.70 over 51-54 %, 0.58-0.68 at 52.5 % |

**Excluded.** The MLA B.FLT.5008 benchmark values are assumptions (pers. comm.), so they are left out. B.FLT.4020
(long-fed Angus, 56.7 % at exit) has no day-0 weight, so it corroborates DP_exit only.

**Whole-animal dressing measured.**
- B.FLT.1022 Table 2: 53.0 / 56.1 / 57.8 % (domestic, short-fed export, long-fed Wagyu).
- Also B.FLT.4017 54.6 %, B.FLT.4020 56.7 %, M.112 57.3 %, M.112B 55.9 %, Herd 2011 58.4 %.
- Uniform 0.5 (the PR's LW_DW) is below all of them. It is kept only as the reproduction switch.

| File | Content |
|---|---|
| `dressing_datasets.csv` | each dataset: market, days, n, entry / exit LW, HSCW, DP_exit, r at the three DP_entry, source |
| `dressing_coefficients.csv` | DOF_BAND, DRESSING ('per band 0.55/0.62' or 'uniform 0.5 (PR / demand model LW_DW)'), VALUE, UNIT, SOURCE |

### `script_6_Feedlot_band_parameters.py`: Feedlot performance per days-on-feed band

`script_6_Feedlot_band_parameters.py` writes (in `PROCESSED/Feedlot_band_parameters/`) `feedlot_band_parameters.csv`: one row per band and parameter, with the
source (paper, table, page).

| Band | Days | ADG kg/head/day | Mortality | Source |
|---|---|---|---|---|
| <100 | 69 | 1.754 = (468 - 347) / 69 | 0.008 | Wiedemann et al. 2017 Table 1 p.1151, domestic short-fed (n = 5) |
| 100-199 | 125 | 1.848 = (652 - 421) / 125 | 0.007 | same, export mid-fed (n = 4) |
| 200-299 | 265 (**assumed**) | 1.079 = (709.4 - 438.5) / 251 | 0.014 (**placeholder**) | Herd et al. 2011 Table 1 p.75, Angus 251 d, n-weighted over 68 / 72 / 68 head; days and mortality not from a source |
| 300+ | 346 | 0.991 = (784 - 441) / 346 | 0.021 | Wiedemann et al. 2017 Table 1, export long-fed (n = 1) |

ADG is computed from each table's own weights. Wiedemann's Table 1 prints 1.75 / 1.84 / 0.99.

Wiedemann et al. 2017 is closed access: its values are transcribed here from a copy the user obtained. Herd et al.
2011 is open: `RAW/Feedlot_performance_papers/Herd_08.pdf`.

### `script_7_Feedlot_gain_share.py`: Feedlot share of beef, g(t)

`script_7_Feedlot_gain_share.py` runs steps 1-7 of the method in the Method section and writes:

| File | Content |
|---|---|
| `feedlot_gain_share.csv` | **the LUTO table**: YEAR 2010-2100, SCENARIO (Low, Medium, High), ITEM 'beef meat', VALUE = g, UNIT |
| `feedlot_gain_share.png` | g(t) by scenario, with the observed A(t) / beef and veal of the year as dots |
| `history_2010_2025.csv` | steps 1-5 by year: on feed, herd, s, turnoff and stock mix, mix days vs survey days, liveweight and carcass gain per head per day, A(t), beef and veal, A / beef and veal |
| `mix_days_vs_survey_days.csv` | step 3's mix days against the survey's implied days (step 2), by year: equal by construction in 2010-2013; the check from 2014 (within 4 d in 2014-2016, 2018, 2020; 7 d short in 2017, 11 d in 2019; 10-33 d short in 2021-2025) |
| `options.csv` | g at selected years for both settings of START and DRESSING |
| `reproduction_check.txt` | START '2025 observed' with uniform 0.5 against the review's numbers (all OK) |

The settings `START` and `DRESSING` are at the top of the script. The defaults, '2023-2025 mean' and
'per band 0.55/0.62', are final.

### `script_8_Feedlot_feed_and_GHG.py`: Feed and emissions per tonne of feedlot carcass gain

LUTO moves (g(t) - g_base) / (1 - g_base) of beef meat demand off the land. That beef is feedlot carcass gain, and
step 8 gives, for each tonne of it, the extra crop feed and the feedlot-stage emissions.

- **Ration.** Wiedemann et al. (2017) Table 5 gives kg of each ingredient per tonne of ration as fed, and Table 1 gives
  the dry matter intake (9.0, 10.7 and 10.1 kg per head per day). The two are put on one basis with the dry matter of
  each ingredient, the 'Dry matter, % as fed' average of the
  [Feedipedia](https://www.feedipedia.org) tables (INRAE, CIRAD, AFZ and FAO, read 2026-12-16; the table of each
  value is named in the script). Hay, straw and silage take the mean of the crops listed in the footnotes of Table 5
  that Feedipedia tabulates (hay 89.70 %, straw 92.33 %, silage 30.47 %). The ration dry matter of each class is the
  share-weighted mean of its ingredients (80.67 %, 82.29 % and 74.91 %), and the as-fed intake is the dry matter
  intake divided by it (11.16, 13.00 and 13.48 kg per head per day). Oil and the supplements, 0.2-6.6 % of a ration,
  take the ration dry matter of the other ingredients because Feedipedia has no table for them. The bands take the
  class of their days on feed, short-fed for <100 d, mid-fed for 100-199 d and long-fed for 200 d and over.
- **LUTO commodities.** Grains count in full as winter or summer cereals. Hay counts in full as hay, and straw and
  silage count as hay by their dry matter relative to hay (1.0293 and 0.3397 t per t). Oil counts as winter oilseeds
  at 1 / 0.45 t per t, the FAOSTAT technical conversion factor for rapeseed oil that the food demand model uses (CF of
  `Feed_rations_AUS.xlsx`). By-products of crops grown for another product (canola meal, cottonseed meal, whole
  cottonseed, cotton hulls, molasses) and the supplements count 0.
- **Per tonne of carcass gain.** The feed per head per day and the carcass gain per head per day of step 4 are each
  weighted by the stock share of the band, and the first is divided by the second. Years from 2026 use the 2022-2025
  mean stock share, as step 7 uses the 2022-2025 mean gain rate.
- **Extra feed.** The beef feed per tonne of dressed weight that the food demand model already counts (feed split x
  FCR x Crop_fraction / LW_DW of Beef in `Feed_rations_AUS.xlsx`) is taken off the ration, on the demand model's path
  from FCR_BAU in 2010 to FCR_High in the CONVERGENCE year under FEED_EFFICIENCY High. A negative value (cotton,
  winter legumes) is beef feed of the demand model that feedlot cattle do not eat.
- **Emissions.** Table 9 gives 4.6, 5.2 and 9.5 kg CO2-e per kg liveweight gain for the three classes, excluding land
  use change. The gain-weighted value per kg of carcass gain is split by the subsystem shares on p.1155, 48 % enteric
  methane and 23 % manure. Ration production (26 %) is left out because LUTO counts it on the crop land that grows the
  extra feed, and feedlot operations (3 %) are left out as for the other off-land commodities.

| File | Content |
|---|---|
| `feedlot_feed_ghg.csv` | **the LUTO table**: extra feed per commodity and the two emission sources, per tonne of feedlot carcass gain |
| `summary.csv` | ration per tonne of carcass gain and emissions per kg of carcass gain in 2010, 2025, 2026 and 2050 |

## Assumptions and open points

- 2010-2013 mix: moved to match the survey's days (no published mix before Sep 2014).
- Days for the 200-299 band, 265, are assumed. Its mortality, 0.014, is a placeholder (the mean of the neighbouring
  bands).
- The digitised mix's days against the survey's implied days (`PROCESSED/Feedlot_gain_share/mix_days_vs_survey_days.csv`):
  - within 4 days in 2014-2016, 2018 and 2020;
  - 7 days short in 2017 and 11 days short in 2019;
  - 10-33 days short in 2021-2025.
  Longer-fed cattle missing from the charts would lower the mix's daily gain slightly. The review's estimate of the
  effect is about 0.7 %; it is not corrected here.
- Wiedemann et al. 2017 (Table 1) is closed access: its values are transcribed with the citation, and only its
  Crossref record is downloaded.
- Step 8: the 200-299 d band takes the ration, intake and emissions of the long-fed class, the only class above
  200 d.
- The food demand feed rations come from the private au.food.demand repository. They are copied from a local clone and
  checked by sha256, not downloaded.
- LUTO side: luto-2.0's feedlot module (pull request 255) reads `feedlot_gain_share.csv` and `feedlot_feed_ghg.csv`
  and computes (g(t) - g_base) / (1 - g_base) for the run's base year.
