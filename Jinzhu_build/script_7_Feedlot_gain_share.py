"""Share of Australian beef (carcass weight) that is liveweight gain made in feedlots, g(t), 2010-2100, for three
scenarios of cattle on feed. Reads the other PROCESSED folders; writes the LUTO table feedlot_gain_share.csv.

    python script_7_Feedlot_gain_share.py

Settings (top of the script):
    START     where the scenarios start in 2026: '2023-2025 mean' (default) or '2025 observed' (reproduction only)
    DRESSING  carcass gain per kg liveweight gain: 'per band 0.55/0.62' (default) or
              'uniform 0.5 (PR / demand model LW_DW)' (reproduction only)

Steps (every year t is a calendar year, CY):
 1. On-feed share s(t), 2010-2025 = mean of the four quarter-end counts of cattle on feed (MLA/ALFA survey,
    PROCESSED/MLA_ALFA_feedlot_survey/) / beef cattle herd at 30 June (ABS, PROCESSED/ABS_cattle_herd_2024-25/).
 2. Implied days on feed D(t) = 365 x mean on feed / CY turnoff (same survey table). Used to set the 2010-2013 mix (3)
    and printed beside the mix's own days as a check.
 3. Days-on-feed mix. Turnoff shares per band (<100, 100-199, 200-299, 300+) = the year's mean of the digitised
    quarterly shares (PROCESSED/DOF_turnoff_charts/): ALFA chart for 2015-2025, MLA slide for 2014 (Sep and Dec quarters).
    2010-2013 have no published mix: the 2014-2015 mean mix, with share moved between <100 and 100-199 so that the
    mix's days equal D(t) (ASSUMPTION). Stock share per band = turnoff share x band days, normalised.
    Band days, daily gain ADG and mortality: PROCESSED/Feedlot_band_parameters/.
 4. Carcass gain made in feedlots, A(t) = mean on feed x 365 x C(t), with
    C(t) = sum over bands of stock share x ADG x (1 - mortality) x dressing (PROCESSED/Dressing_coefficients/).
 5. g_2010 = A(2010) / ABS beef and veal produced, CY2010 (PROCESSED/ABS_livestock_products_Sep2026/). g(t) for 2011-2025 is
    printed as a check only (A(t) / beef and veal of year t).
 6. On-feed scenarios, 2026-2100, held flat after 2050. b = OLS slope of s(t) on t over 2010-2025; L = the START level.
        Low     s = L
        Medium  damped trend (Gardner & McKenzie 1985): s(2026) = L + b phi, s(t) = s(t-1) + b phi^(t-2025), phi 0.9
        High    linear trend: s(t) = L + b (t - 2025), to 2050
 7. g(t) = g_2010 x s(t) / s(2010) x C(t) / C(2010), 2010-2100. Observed C(t) for 2010-2025; C for 2026+ = the
    2022-2025 mean. That is: carcass gain made in feedlots per head of the beef herd, relative to 2010, and beef per head
    of herd held at its 2010 level (ABS 2010-2025: 71-105 kg per head, mean 83, 2010 80).

Output (long format, Rule 3): feedlot_gain_share.csv, columns YEAR, SCENARIO (Low, Medium, High), ITEM ('beef meat'),
VALUE (= g), UNIT. LUTO's feedlot module computes the off-land share itself, (g(t) - g_base) / (1 - g_base).
Also writes history_2010_2025.csv (steps 1-5 by year), mix_days_vs_survey_days.csv (the days of the step-3 mix
against the survey's implied days: equal by construction in 2010-2013, a check from 2014), feedlot_gain_share.png,
options.csv (g for both START and both
DRESSING settings), and reproduction_check.txt (START '2025 observed', DRESSING uniform 0.5 must give the numbers of
the review, 2026-12-16: s 2010 2.83 %, 2025 5.63 %; A 2010 220,810 t; g_2010 0.1037; g 2050 Low 20.1 %,
Medium 25.3 %, High 35.7 %).
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use('Agg')
import matplotlib.pyplot as plt

START = '2023-2025 mean'
DRESSING = 'per band 0.55/0.62'
PHI = 0.9
HOLD_FROM = 2050
END = 2100
BANDS = ['<100', '100-199', '200-299', '300+']
UNIT = 'fraction of beef (carcass weight) that is feedlot liveweight gain'

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'PROCESSED' / 'Feedlot_gain_share'               # this step's outputs
OUT.mkdir(parents=True, exist_ok=True)
PROCESSED = ROOT / 'PROCESSED'


def inputs():
    """Every input as one dict, read from the other PROCESSED folders."""
    survey = pd.read_csv(PROCESSED / 'MLA_ALFA_feedlot_survey' / 'mla_feedlot_annual.csv')
    survey = survey[survey.period_type == 'CY'].astype({'period': int}).set_index('period')
    herd = pd.read_csv(PROCESSED / 'ABS_cattle_herd_2024-25' / 'abs_beef_cattle_herd.csv').set_index('YEAR').VALUE
    production = pd.read_csv(PROCESSED / 'ABS_livestock_products_Sep2026' / 'abs_beef_veal_production.csv')
    beef_veal = production[(production.BASIS == 'CY') & (production.ITEM == 'beef and veal produced')].set_index('YEAR').VALUE
    band = pd.read_csv(PROCESSED / 'Feedlot_band_parameters' / 'feedlot_band_parameters.csv').pivot(index='DOF_BAND', columns='PARAMETER', values='VALUE')
    dressing = pd.read_csv(PROCESSED / 'Dressing_coefficients' / 'dressing_coefficients.csv')

    def annual_mix(file, years):
        """Turnoff share per band: the year's mean of the digitised quarters, normalised to 1."""
        quarters = pd.read_csv(PROCESSED / 'DOF_turnoff_charts' / file)
        quarters = quarters[quarters.dof_band.isin(BANDS) & quarters.year.isin(years)]
        mean = quarters.groupby(['year', 'dof_band']).share_of_turnoff_pct_approx.mean().unstack()[BANDS]
        return mean.div(mean.sum(axis=1), axis=0)

    mix = pd.concat([annual_mix('dof_turnoff_digitised_mla_slide.csv', [2014]),
                     annual_mix('dof_turnoff_digitised_alfa_chart.csv', range(2015, 2026))])
    return {
        'mean_on_feed': survey.mean_cattle_on_feed_head.loc[2010:2025],
        'implied_days': survey.implied_days_on_feed.loc[2010:2025],
        'herd': herd.loc[2010:2025],
        'beef_veal': beef_veal.loc[2010:2025],
        'days': band['days on feed'][BANDS],
        'adg': band['liveweight daily gain'][BANDS],
        'mortality': band['mortality'][BANDS],
        'dressing_options': {name: group.set_index('DOF_BAND').VALUE[BANDS] for name, group in dressing.groupby('DRESSING')},
        'mix_2014_2025': mix,
    }


def build(data, start, dressing_name):
    """Steps 1-7 for one START and one DRESSING setting: the 2010-2025 history table and the g(t) table."""
    days, adg, mortality = data['days'], data['adg'], data['mortality']
    dressing = data['dressing_options'][dressing_name]

    # 1, 2. On-feed share and implied days on feed
    share = data['mean_on_feed'] / data['herd'] * 100

    # 3. Days-on-feed mix; 2010-2013 from the 2014-2015 mean, moved between <100 and 100-199 to the MLA days
    mix = data['mix_2014_2025'].copy()
    base_mix = mix.loc[[2014, 2015]].mean()
    for year in range(2010, 2014):
        moved = ((base_mix * days).sum() - data['implied_days'][year]) / (days['100-199'] - days['<100'])
        mix.loc[year] = base_mix + pd.Series({'<100': moved, '100-199': -moved, '200-299': 0.0, '300+': 0.0})
    mix = mix.sort_index()
    stock = (mix * days).div((mix * days).sum(axis=1), axis=0)

    # 4. Carcass gain made in feedlots per head on feed per day, C(t), and per year, A(t)
    carcass_gain_rate = (stock * adg * (1 - mortality) * dressing).sum(axis=1)
    liveweight_gain_rate = (stock * adg * (1 - mortality)).sum(axis=1)
    feedlot_carcass_gain = data['mean_on_feed'] * 365 * carcass_gain_rate / 1000

    # 5. g in 2010; g(t) = A(t) / beef and veal of year t, a check only
    g_2010 = feedlot_carcass_gain[2010] / data['beef_veal'][2010]
    history = pd.DataFrame({
        'mean_on_feed_head': data['mean_on_feed'], 'beef_herd_head': data['herd'], 'on_feed_share_pct': share.round(4),
        **{f'turnoff_share_{band}': mix[band].round(4) for band in BANDS},
        **{f'stock_share_{band}': stock[band].round(4) for band in BANDS},
        'mix_days': (mix * days).sum(axis=1).round(1), 'survey_implied_days': data['implied_days'],
        'liveweight_gain_kg_per_head_day': liveweight_gain_rate.round(4), 'carcass_gain_kg_per_head_day': carcass_gain_rate.round(4),
        'feedlot_carcass_gain_t': feedlot_carcass_gain.round(0), 'beef_veal_produced_t': data['beef_veal'],
        'g_check_A_over_beef_veal': (feedlot_carcass_gain / data['beef_veal']).round(4),
        'mix_source': ['2014-2015 mix moved to the survey days (assumption)' if year < 2014 else
                       'MLA slide, Sep and Dec quarters' if year == 2014 else 'ALFA chart, four quarters' for year in share.index],
    })
    history.index.name = 'YEAR'

    # 6. On-feed scenarios
    years = np.array(share.index, dtype=float)
    slope = np.polyfit(years, share.values, 1)[0]
    level = {'2023-2025 mean': share.loc[2023:2025].mean(), '2025 observed': share[2025]}[start]
    future_share = {}
    for scenario in ('Low', 'Medium', 'High'):
        value, step = level, slope
        for year in range(2026, END + 1):
            if year <= HOLD_FROM:
                if scenario == 'Medium':
                    step *= PHI
                    value += step
                elif scenario == 'High':
                    value += slope
            future_share[(scenario, year)] = value

    # 7. g(t)
    future_rate = carcass_gain_rate.loc[2022:2025].mean()
    rows = []
    for scenario in ('Low', 'Medium', 'High'):
        for year in range(2010, END + 1):
            s, rate = (share[year], carcass_gain_rate[year]) if year <= 2025 else (future_share[(scenario, year)], future_rate)
            rows.append({'YEAR': year, 'SCENARIO': scenario, 'ITEM': 'beef meat',
                         'VALUE': round(g_2010 * s / share[2010] * rate / carcass_gain_rate[2010], 6), 'UNIT': UNIT,
                         'on_feed_share_pct': round(s, 4)})
    g = pd.DataFrame(rows)
    return history, g, {'g_2010': g_2010, 'slope': slope, 'start_level': level, 'future_rate': future_rate}


if __name__ == '__main__':
    data = inputs()
    history, g, facts = build(data, START, DRESSING)
    history.to_csv(OUT / 'history_2010_2025.csv', lineterminator='\n')
    mix_days = pd.DataFrame({'MIX_DAYS': history.mix_days, 'SURVEY_IMPLIED_DAYS': history.survey_implied_days,
                             'DIFFERENCE_DAYS': (history.mix_days - history.survey_implied_days).round(1), 'MIX_SOURCE': history.mix_source})
    mix_days.to_csv(OUT / 'mix_days_vs_survey_days.csv', lineterminator='\n')
    g.drop(columns='on_feed_share_pct').to_csv(OUT / 'feedlot_gain_share.csv', index=False, lineterminator='\n')

    # g at selected years for both settings of START and DRESSING
    options = []
    for start in ('2023-2025 mean', '2025 observed'):
        for dressing_name in data['dressing_options']:
            _, g_option, facts_option = build(data, start, dressing_name)
            for _, row in g_option[g_option.YEAR.isin([2010, 2021, 2025, 2026, 2030, 2040, 2050, 2100])].iterrows():
                options.append({'START': start, 'DRESSING': dressing_name, 'YEAR': row.YEAR, 'SCENARIO': row.SCENARIO,
                                'on_feed_share_pct': row.on_feed_share_pct, 'g': row.VALUE})
    options = pd.DataFrame(options)
    options.to_csv(OUT / 'options.csv', index=False, lineterminator='\n')

    # Reproduction of the review's numbers (START '2025 observed', uniform 0.5)
    history_r, g_r, facts_r = build(data, '2025 observed', 'uniform 0.5 (PR / demand model LW_DW)')
    g_2050 = g_r[g_r.YEAR == 2050].set_index('SCENARIO').VALUE
    checks = [
        ('s 2010 (%)', history_r.on_feed_share_pct[2010], 2.83, 0.005),
        ('s 2025 (%)', history_r.on_feed_share_pct[2025], 5.63, 0.005),
        ('A 2010 (t)', history_r.feedlot_carcass_gain_t[2010], 220810, 50),
        ('g_2010', facts_r['g_2010'], 0.1037, 0.00005),
        ('g 2050 Low', g_2050['Low'], 0.201, 0.0005),
        ('g 2050 Medium', g_2050['Medium'], 0.253, 0.0005),
        ('g 2050 High', g_2050['High'], 0.357, 0.0005),
    ]
    report = ['Reproduction check: START = 2025 observed, DRESSING = uniform 0.5 (PR / demand model LW_DW)']
    for name, value, expected, tolerance in checks:
        report.append(f'{"PASS" if abs(value - expected) <= tolerance else "FAIL"}  reproduction {name:14s} {value:12.4f}  expected {expected:10.4f} +- {tolerance:g}')
    (OUT / 'reproduction_check.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')

    figure, axis = plt.subplots(figsize=(8, 4))
    colours = {'Low': '#7a9cc6', 'Medium': '#2f5d8a', 'High': '#c96b3b'}
    for scenario, group in g.groupby('SCENARIO'):
        axis.plot(group.YEAR, group.VALUE * 100, color=colours[scenario], label=scenario, lw=2)
    axis.plot(history.index, history.g_check_A_over_beef_veal * 100, 'k.', label='A(t) / beef and veal of year t (check)')
    axis.axvline(2025.5, color='grey', lw=0.8, ls=':')
    axis.set_ylabel('g, % of beef (carcass weight)'); axis.set_xlim(2010, END); axis.grid(alpha=0.3); axis.legend(frameon=False)
    axis.set_title(f'Feedlot share of beef, g(t): START {START}, dressing {DRESSING}')
    figure.tight_layout(); figure.savefig(OUT / 'feedlot_gain_share.png', dpi=150)

    print(f"\nDefaults: START {START}, DRESSING {DRESSING}: g_2010 = {facts['g_2010']:.4f}, OLS slope {facts['slope']:.4f} pp/yr, "
          f"start level {facts['start_level']:.3f} %, future C {facts['future_rate']:.4f} kg/head/day")
    print(g[g.YEAR.isin([2010, 2025, 2026, 2030, 2040, 2050, 2100])].pivot(index='YEAR', columns='SCENARIO', values='VALUE').round(4).to_string())
    print(history[['on_feed_share_pct', 'mix_days', 'survey_implied_days', 'liveweight_gain_kg_per_head_day',
                   'carcass_gain_kg_per_head_day', 'feedlot_carcass_gain_t', 'g_check_A_over_beef_veal']].to_string())

    # Check against the build of 2026-12-16 (README, Rebuild): PASS / FAIL per item, exit code 1 on any FAIL
    checks = [
        ('s 2010 (% of beef herd on feed)', history.on_feed_share_pct[2010], 2.8327, 0.0005),
        ('s 2025 (% of beef herd on feed)', history.on_feed_share_pct[2025], 5.6256, 0.0005),
        ('liveweight gain net of mortality, min 2010-2025', history.liveweight_gain_kg_per_head_day.min(), 1.5434, 0.001),
        ('liveweight gain net of mortality, max 2010-2025', history.liveweight_gain_kg_per_head_day.max(), 1.6559, 0.001),
        ('A 2010 (t carcass gain made in feedlots)', history.feedlot_carcass_gain_t[2010], 261824, 262),
        ('g_2010 = A 2010 / beef and veal CY2010', facts['g_2010'], 0.1230, 0.0005),
    ]
    for year, expected in ((2030, {'Low': 0.2202, 'Medium': 0.2485, 'High': 0.2585}), (2050, {'Low': 0.2202, 'Medium': 0.2842, 'High': 0.4116})):
        for scenario, value in expected.items():
            checks.append((f'g {year} {scenario}', g[(g.YEAR == year) & (g.SCENARIO == scenario)].VALUE.iloc[0], value, 0.0005))
    checks.append(('feedlot_gain_share.csv rows (91 years x 3 scenarios)', len(g), 273, 0))
    shape_ok = (all(sorted(group.YEAR) == list(range(2010, END + 1)) for _, group in g.groupby('SCENARIO'))
                and g.VALUE.notna().all() and g.VALUE.between(0, 1).all())
    checks.append(('feedlot_gain_share.csv: years 2010-2100 each, VALUE in [0, 1] (1 = yes)', float(shape_ok), 1, 0))
    print()
    print('\n'.join(report[1:]))
    failed = sum(line.startswith('FAIL') for line in report[1:])
    for name, value, expected, tolerance in checks:
        passed = abs(value - expected) <= tolerance
        failed += not passed
        print(f'{"PASS" if passed else "FAIL"}  {name:55s} {value:>14,.4f}  expected {expected:>14,.4f} +- {tolerance:g}')
    sys.exit(1 if failed else 0)
