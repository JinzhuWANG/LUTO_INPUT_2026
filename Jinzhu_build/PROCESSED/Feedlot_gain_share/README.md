# Feedlot share of beef, g(t)

`process_Feedlot_gain_share.py` runs steps 1-7 of the method in `../../README.md` and writes:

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
