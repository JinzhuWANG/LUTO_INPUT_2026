# Jinzhu_build: share of Australian beef that is feedlot liveweight gain, 2010-2100

Builds g(t), the share of Australian beef (carcass weight) that is liveweight gain made in feedlots, for three
scenarios of cattle on feed (Low, Medium, High), 2010-2100. It is the input the feedlot module of luto-2.0
(pull request 255) reads in place of Xinhao_build's feedlot cattle share; LUTO turns it into the off-land share of
beef itself, (g(t) - g_base) / (1 - g_base). Built 2026-12-16 for the review of that pull request (#135).

## LUTO layer supplied (Rule 4)

| Output | Goes under | LUTO input |
|---|---|---|
| `PROCESSED/Feedlot_gain_share/feedlot_gain_share.csv` | **Layer 5. Tables that are not spatial** | new table for the feedlot module (ITEM 'beef meat'); replaces the feedlot cattle share series of Xinhao_build |

Columns: YEAR (2010-2100), SCENARIO (Low, Medium, High), ITEM ('beef meat'), VALUE (g, a fraction), UNIT.

## Rebuild

From the repository root, on Linux, macOS or Windows (conda or mamba):

```
conda env create -f Jinzhu_build/environment.yml      # python 3.12, requests, pandas, numpy, openpyxl, pillow,
conda activate jinzhu_build                           # matplotlib, and poppler 26.12 for pdftotext
python Jinzhu_build/run_all.py                        # download, process, check
```

`run_all.py` runs, each in its own folder:
1. the six `RAW/<Dataset>/download_<Dataset>.py`;
2. the seven `PROCESSED/<Dataset>/process_<Dataset>.py`, in this order: MLA_ALFA_feedlot_survey,
   ABS_cattle_herd_2024-25, ABS_livestock_products_Sep2026, DOF_turnoff_charts, Feedlot_band_parameters,
   Dressing_coefficients, Feedlot_gain_share;
3. `PROCESSED/Feedlot_gain_share/check_outputs.py`.

It stops at the first step that fails and names it.

- `--skip-download` reuses the files already in `RAW/`.
- `--check-only` runs only the check.

The downloads are about 49 MB; the whole run takes about RUNTIME_PLACEHOLDER.

**Expected result:** `28 of 28 PASS`. `check_outputs.py` compares the rebuilt numbers with the build of 2026-12-16,
each within a stated tolerance:
- the survey's mean on feed and days for 2010 and 2025;
- the ABS herd for 2010 and 2025, and beef and veal produced in CY2010;
- the digitised charts against the shares the publishers print;
- the dressing defaults;
- s 2010 and s 2025, the range of daily gain, A 2010 and g_2010 = 0.1230;
- g for 2030 and 2050 in each scenario;
- the shape of `feedlot_gain_share.csv`;
- the reproduction of the review (`reproduction_check.txt`).

**Download checks.** Each download is checked against the committed `RAW/<Dataset>/sha256sums.tsv`:
- a **data** file (PDF, xlsx, image) that differs is reported as `WARN`, with its file and URL;
- a **context** file (a web page) is fetched but not checked: pages change on every fetch, and no process script
  reads them.

**Tested:** REBUILD_TESTED_PLACEHOLDER

**No data is committed**, raw or processed (`Jinzhu_build/.gitignore`). git keeps only the scripts, the READMEs,
the RAW download records (`sha256sums.tsv`) and `PROCESSED/MLA_ALFA_feedlot_survey/header_fixes.tsv` (an input of
the parser). Running the steps above rebuilds every output; the key numbers are quoted in this README. This is
stricter than the repository's top-level `.gitignore`, which commits tabular PROCESSED outputs.

Every RAW script has one `SOURCES` dict (key = source, release or report, table/page; value = the download URL),
downloads with `requests` (three tries, a browser-like User-Agent), and checks against `sha256sums.tsv` (key, URL,
file, role, size, sha256, access time of the first download, 2026-12-16); a rerun writes its own record to
`download_record.tsv`.

## Datasets

| RAW / PROCESSED folder | What | Used in |
|---|---|---|
| `MLA_ALFA_feedlot_survey` | 80 MLA Lot Feeding Briefs and ALFA/MLA survey releases, 2007-Q3 to 2026-Q3: cattle on feed at quarter end, quarterly turnoff, capacity | steps 1-2 |
| `ABS_cattle_herd_2024-25` | ABS beef cattle herd at 30 June, 2005-2025 (Australian Agriculture: Livestock 2024-25) | step 1 |
| `ABS_livestock_products_Sep2026` | ABS 7215.0 beef and veal produced (t carcass weight), cattle and calves slaughtered | step 5 |
| `DOF_turnoff_charts` | the MLA slide (Sep-14 to Mar-25) and ALFA chart (Mar-15 to Sep-26) of turnoff by days on feed, pixel-digitised | step 3 |
| `Feedlot_performance_papers` / `PROCESSED/Feedlot_band_parameters` | days on feed, daily gain, mortality per band (Wiedemann et al. 2017 Table 1; Herd et al. 2011 Table 1) | steps 3-4 |
| `Dressing_coefficients` | carcass gain per kg liveweight gain (MLA B.FLT.1022, B.FLT.4017, B.FLT.4020, P.PSH.1353, Herd 2011, MRC M.112, M.112B, DAQ.065; entry dressing from Primefact 340 via FutureBeef) | step 4 |
| `PROCESSED/Feedlot_gain_share` | steps 1-7 and the output table | output |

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

### Settings (top of `PROCESSED/Feedlot_gain_share/process_Feedlot_gain_share.py`)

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

Details and the per-dataset table: `PROCESSED/Dressing_coefficients/`.

### Capacity: is High plausible? (context; not an input of this build)

- National feedlot capacity rose from 1.28 M head (2010) to 1.72 M (2025), and utilisation from about 59 % to 90 %
  (survey).
- High reaches 9.99 % in 2050 under START '2025 observed', about 2.76 M head at the 2025 herd. That needs capacity to
  grow about 2.2-2.3 % a year at 90-93 % utilisation, between the 2010-2025 rate (2.0 % a year) and the 2015-2025
  rate (3.7-3.9 % a year).
- ALFA's president (July 2026) expects 2-2.5 M head on feed by 2035.
- In the US, cattle on feed are 16-19.5 % of non-dairy cattle.
- So High is plausible, not extreme. Under the default START it reaches 9.39 %, about 2.59 M head.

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
- Not in scope yet (TODO):
  - feed per tonne of feedlot gain, and feedlot GHG per tonne (step 7), each to be added as its own PROCESSED folder;
  - a converter to the layout of Xinhao_build's `feedlot_coefficients.csv` (off-land share for BASE_YEAR 2010 and
    2021, feed and emissions). It follows with step 7, because those columns need it.
- LUTO side: luto-2.0's feedlot module (pull request 255) reads `feedlot_coefficients.csv`. Reading this g(t) table
  instead needs a change in its `data.py`, where (g(t) - g_base) / (1 - g_base) would be computed for the run's base
  year. That change is not part of this build.
