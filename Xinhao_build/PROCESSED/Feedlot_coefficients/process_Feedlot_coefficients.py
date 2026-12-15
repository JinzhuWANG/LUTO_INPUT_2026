"""Feedlot coefficients for LUTO2: Layer 5, a table that is not spatial.

Run after the five RAW folders are filled (see Xinhao_build/README.md), from any folder:

    python Xinhao_build/PROCESSED/Feedlot_coefficients/process_Feedlot_coefficients.py

Writes feedlot_coefficients.csv (long format) and feedlot_coefficients.png next to this script.

The weight that cattle gain in feedlots is grown on feed bought off the farm, not on the beef land uses of LUTO2. The
table therefore gives, for every year, the part of beef meat demand that this feedlot weight gain supplies, the crop
feed it takes, and the emissions of the feedlot stage. All tonnes of beef are dressed (carcass) weight, the basis of
the demand model.

Steps
1. Feedlot share. The share of the national beef cattle herd on feed at one time (2005-2024) is projected to 2100 with
   ETS(A,Ad,N). Low is the lower bound of the 95 % prediction interval, Medium the mean forecast, High the upper bound
   of the 80 % interval and Very_High the upper bound of the 95 % interval.
2. Annual turnoff. Cattle on feed at one time are a standing stock. A feedlot place turns over 365 / days on feed times
   a year, and a grazing herd turns off F1 head per head a year (LUTO2 livestock layers), so the annual turnoff of each
   system is computed per head of herd. Feeder cattle come out of the grazing turnoff.
3. Feedlot weight-gain share. The feedlot weight gain, in dressed weight, divided by all beef finished in the year (grass
   finished plus feedlot finished) is the share g of beef meat grown on feedlot feed.
4. Off-land share. LUTO's base-year beef yields are observed and already contain the feedlot gain of the base year, so
   only the change is moved off the land: the off-land share of beef meat demand is (g - g_base) / (1 - g_base), 0 in
   the base year and before it. A level is not allowed to fall below its base-year share, so the off-land share is
   never negative.
5. Feed. Off-land beef eats the feedlot ration instead of the grass-system feed that the demand model counts for it, so
   the extra crop feed per tonne of off-land beef is the ration per tonne of dressed weight gain minus the demand model's
   beef feed per tonne, on the demand model's FEED_EFFICIENCY path.
6. Emissions. The feedlot stage emits enteric methane and manure emissions per kg of liveweight gain (Wiedemann et al.
   2017, Table 9 and the subsystem shares in the text). Ration production is left out because LUTO counts it on the
   crop land that grows the extra feed.
"""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.exponential_smoothing.ets import ETSModel

HERE = Path(__file__).resolve().parent
RAW = HERE.parent.parent / 'RAW'
LUTO = RAW / 'LUTO_2010_livestock_inputs'
BASE_YEARS = [2010, 2021]
LEVELS = ['Low', 'Medium', 'High', 'Very_High']
FEEDLOT = ['short', 'mid', 'long']
FEED_SETTINGS = [('BAU', 2050), ('BAU', 2100), ('High', 2050), ('High', 2100)]
# LUTO commodities that can carry feed demand. Summer legumes and summer oilseeds are imported for feed in the
# demand model, so extra feed of them does not change domestic production.
DEMAND_COMMODITIES = ['cotton', 'hay', 'summer cereals', 'winter cereals', 'winter legumes', 'winter oilseeds',
                      'sugar', 'nuts', 'vegetables']

# ---------------------------------------------------------------------------- inputs
share_observed = (pd.read_csv(RAW / 'Feedlot_cattle_share' / 'feedlot_cattle_share.csv')
                  .dropna(subset=['share_of_national_herd_pct'])
                  .set_index('year')['share_of_national_herd_pct']
                  .loc[2005:2024] / 100)
rations = pd.read_csv(RAW / 'Feedlot_rations' / 'feedlot_rations.csv')
coef = (pd.read_csv(RAW / 'Cattle_system_coefficients' / 'cattle_system_coefficients.csv')
        .set_index(['parameter', 'system'])['value'])
feed_xlsx = RAW / 'FoodDemand_feed_rations' / 'Feed_rations_AUS.xlsx'

# ---------------------------------------------------------------------------- 1. feedlot share
annual = pd.Series(share_observed.to_numpy(), index=pd.period_range(str(share_observed.index[0]), periods=len(share_observed), freq='Y'))
ets = ETSModel(annual, error='add', trend='add', seasonal=None, damped_trend=True).fit(disp=False)
horizon = 2100 - 2024
prediction = ets.get_prediction(start=len(share_observed), end=len(share_observed) + horizon - 1)
interval_95 = prediction.summary_frame(alpha=0.05)
interval_80 = prediction.summary_frame(alpha=0.20)
projected = pd.DataFrame(
    {
        'Low': interval_95['pi_lower'].to_numpy(),
        'Medium': ets.forecast(horizon).to_numpy(),
        'High': interval_80['pi_upper'].to_numpy(),
        'Very_High': interval_95['pi_upper'].to_numpy(),
    },
    index=range(2025, 2101),
)
share_on_feed = pd.concat([pd.DataFrame({level: share_observed for level in LEVELS}), projected]).loc[2010:2100]

# ---------------------------------------------------------------------------- 2. annual turnoff per head of herd
livestock = pd.read_hdf(LUTO / 'agec_lvstk.h5')
feed_req = pd.read_hdf(LUTO / 'feed_req.h5').to_numpy()
pasture = pd.read_hdf(LUTO / 'pasture_kg_dm_ha.h5').to_numpy()
pasture_use = {kind: pd.read_hdf(LUTO / f'safe_pur_{kind}.h5').to_numpy() for kind in ['natl', 'modl']}
turnoff_rate = livestock[('F1', 'BEEF')].to_numpy()                  # head turned off per head of herd a year
meat_per_head = livestock[('Q1', 'BEEF')].to_numpy() * 1000           # kg dressed weight per head turned off
head_per_ha = feed_req * pasture / (365 * coef[('dse_per_head', 'grass')] * coef[('grassfed_factor', 'grass')])
herd = np.concatenate([head_per_ha * pasture_use['natl'], head_per_ha * pasture_use['modl']])
turnoff_rate, meat_per_head = np.tile(turnoff_rate, 2), np.tile(meat_per_head, 2)
valid = np.isfinite(herd) & np.isfinite(turnoff_rate) & np.isfinite(meat_per_head) & (herd > 0)
herd, turnoff_rate, meat_per_head = herd[valid], turnoff_rate[valid], meat_per_head[valid]
grass_turnoff_rate = (herd * turnoff_rate).sum() / herd.sum()                                  # herd-weighted F1
grass_meat_per_head = (herd * turnoff_rate * meat_per_head).sum() / (herd * turnoff_rate).sum()  # turnoff-weighted Q1

fcr_table = pd.read_excel(feed_xlsx, sheet_name='FCR').assign(Livestock=lambda d: d.Livestock.str.strip())
beef_fcr = fcr_table.set_index('Livestock').loc['Beef']
dressed_per_live = beef_fcr['LW_DW']                                   # kg dressed weight per kg liveweight, demand model

turns = {s: 365 / coef[('days_on_feed', s)] * (1 - coef[('mortality', s)]) for s in FEEDLOT}   # head out per place a year
gain_dressed = {s: (coef[('final_liveweight', s)] - coef[('entry_liveweight', s)]) * dressed_per_live for s in FEEDLOT}
finish_dressed = {s: coef[('final_liveweight', s)] * dressed_per_live for s in FEEDLOT}
system_share = {s: coef[('share_of_cattle_on_feed', s)] for s in FEEDLOT}

rows = []
for level in LEVELS:
    for year, on_feed in share_on_feed[level].items():
        feedlot_turnoff = {s: on_feed * system_share[s] * turns[s] for s in FEEDLOT}     # head per head of herd a year
        feeder_intake = sum(on_feed * system_share[s] * 365 / coef[('days_on_feed', s)] for s in FEEDLOT)
        grass_finished = (1 - on_feed) * grass_turnoff_rate - feeder_intake
        feedlot_meat = sum(feedlot_turnoff[s] * finish_dressed[s] for s in FEEDLOT)
        feedlot_gain = sum(feedlot_turnoff[s] * gain_dressed[s] for s in FEEDLOT)
        total_meat = grass_finished * grass_meat_per_head + feedlot_meat
        rows.append((level, year, on_feed, feedlot_meat / total_meat, feedlot_gain / total_meat))
shares = pd.DataFrame(rows, columns=['LEVEL', 'YEAR', 'on_feed', 'feedlot_meat_share', 'feedlot_gain_share'])
print(f"grazing turnoff {grass_turnoff_rate:.4f} head per head a year, {grass_meat_per_head:.1f} kg dressed weight per head")
print(shares[shares.LEVEL == 'Medium'].set_index('YEAR').loc[[2010, 2021, 2024, 2050, 2100]].round(4).to_string())

# ---------------------------------------------------------------------------- 3-4. off-land share of beef meat demand
offland = []
for base in BASE_YEARS:
    for level, group in shares.groupby('LEVEL'):
        gain = group.set_index('YEAR')['feedlot_gain_share']
        gain = gain.clip(lower=gain.loc[base])          # a level does not fall below its base-year share
        value = (gain - gain.loc[base]) / (1 - gain.loc[base])
        value[value.index < base] = 0.0                 # LUTO starts in the base year; earlier years are not used
        offland.append(pd.DataFrame({'BASE_YEAR': base, 'LEVEL': level, 'YEAR': gain.index, 'VALUE': value.to_numpy()}))
offland = pd.concat(offland, ignore_index=True).assign(TYPE='beef_offland', ITEM='beef meat',
                                                       UNIT='fraction of beef meat demand')

# ---------------------------------------------------------------------------- 5. feed per tonne of off-land beef
composition = pd.read_excel(feed_xlsx, sheet_name='Composition').rename(columns=str.strip)
livestock_cols = list(composition.columns[composition.columns.get_loc('Eggs'):composition.columns.get_loc('SoyMilk') + 1])
composition[livestock_cols] = composition[livestock_cols].div(composition['CF'], axis=0)
by_group = composition.groupby('SPREAD')[livestock_cols].sum(min_count=0)
feed_ratio = (by_group / by_group.sum())['Beef']
# Beef crop feed per tonne of dressed weight in the demand model (au.food.demand Feed_module/Food+feed_estimation_function.R)
demand_feed_bau = feed_ratio * beef_fcr['FCR_BAU'] * beef_fcr['Crop_fraction'] / dressed_per_live
demand_feed_high = feed_ratio * beef_fcr['FCR_High'] * beef_fcr['Crop_fraction'] / dressed_per_live

spread_name = {group.lower(): group for group in demand_feed_bau.index}
missing = set(rations.luto_commodity.str.lower()) - set(spread_name)
assert not missing, f'ration commodities with no SPREAD group in the demand model: {missing}'
rations['SPREAD'] = rations.luto_commodity.str.lower().map(spread_name)
ration_t = sum(                                      # t of each feed per head of herd a year, over the three systems
    (rations[f'{s}_fed'] * coef[('days_on_feed', s)] * rations.multiplier / 1000).groupby(rations.SPREAD).sum()
    * system_share[s] * turns[s]
    for s in FEEDLOT
)
gain_t = sum(system_share[s] * turns[s] * gain_dressed[s] / 1000 for s in FEEDLOT)
ration_per_t_gain = (ration_t / gain_t).reindex(demand_feed_bau.index, fill_value=0.0)

feed = []
years = np.arange(2010, 2101)
for efficiency, convergence in FEED_SETTINGS:
    weight = np.clip((years - 2010) / (convergence - 2010), 0, 1) if efficiency == 'High' else np.zeros(len(years))
    for group in demand_feed_bau.index:
        demand_feed = demand_feed_bau[group] + (demand_feed_high[group] - demand_feed_bau[group]) * weight
        feed.append(pd.DataFrame({'FEED_EFFICIENCY': efficiency, 'CONVERGENCE': convergence, 'YEAR': years,
                                  'ITEM': group.lower(), 'VALUE': ration_per_t_gain[group] - demand_feed}))
feed = pd.concat(feed, ignore_index=True)
feed = feed[feed.ITEM.isin(DEMAND_COMMODITIES)]
carries_feed = feed.groupby('ITEM').VALUE.apply(lambda v: v.abs().max() > 1e-12)
feed = feed[feed.ITEM.isin(carries_feed[carries_feed].index)].assign(TYPE='feed', UNIT='t per t off-land beef')

# ---------------------------------------------------------------------------- 6. feedlot-stage emissions
# Wiedemann et al. (2017): GHG per kg liveweight gain excluding land use (Table 9), of which 48 % is enteric methane
# and 23 % manure (text, emissions by subsystem); ration production (26 %) and feedlot operations (3 %) are left out.
weight_by_gain = {s: system_share[s] * turns[s] * gain_dressed[s] for s in FEEDLOT}
ghg_per_kg_gain = sum(weight_by_gain[s] * coef[('ghg_feedlot_stage', s)] for s in FEEDLOT) / sum(weight_by_gain.values())
ghg = pd.DataFrame({
    'ITEM': ['Enteric fermentation (CH4)', 'Manure (CH4 and N2O)'],
    'VALUE': [ghg_per_kg_gain * coef[('ghg_share_enteric', 'feedlot')] / dressed_per_live,
              ghg_per_kg_gain * coef[('ghg_share_manure', 'feedlot')] / dressed_per_live],
}).assign(TYPE='ghg', UNIT='kg CO2e per kg off-land beef')
print(ghg.to_string(index=False))

# ---------------------------------------------------------------------------- output
keys = pd.DataFrame(FEED_SETTINGS, columns=['FEED_EFFICIENCY', 'CONVERGENCE'])
offland_rows = offland.merge(keys, how='cross')
feed_rows = feed.merge(offland[['BASE_YEAR', 'LEVEL']].drop_duplicates(), how='cross')
ghg_rows = ghg.merge(offland[['BASE_YEAR', 'LEVEL', 'YEAR']], how='cross').merge(keys, how='cross')
COLS = ['BASE_YEAR', 'LEVEL', 'FEED_EFFICIENCY', 'CONVERGENCE', 'YEAR', 'TYPE', 'ITEM', 'VALUE', 'UNIT']
level_order = {level: i for i, level in enumerate(LEVELS)}
table = (pd.concat([offland_rows, feed_rows, ghg_rows], ignore_index=True)[COLS]
         .sort_values(['BASE_YEAR', 'LEVEL', 'FEED_EFFICIENCY', 'CONVERGENCE', 'TYPE', 'ITEM', 'YEAR'],
                      key=lambda s: s.map(level_order) if s.name == 'LEVEL' else s)
         .reset_index(drop=True))
assert not table.VALUE.isna().any()
assert not table.duplicated(COLS[:7]).any()
for base in BASE_YEARS:
    at_base = table[(table.BASE_YEAR == base) & (table.TYPE == 'beef_offland') & (table.YEAR <= base)]
    assert np.allclose(at_base.VALUE, 0), 'no beef is moved off the land in or before the base year'
assert (table[table.TYPE == 'beef_offland'].VALUE >= 0).all()
table.to_csv(HERE / 'feedlot_coefficients.csv', index=False)
print(len(table), 'rows;', table.groupby('TYPE').ITEM.unique().to_dict())

# ---------------------------------------------------------------------------- plot
colours = {'Low': '#4477AA', 'Medium': '#EE8833', 'High': '#228833', 'Very_High': '#CC3333'}
fig, axes = plt.subplots(1, 4, figsize=(6.69, 1.9))
for level in LEVELS:
    part = shares[shares.LEVEL == level]
    axes[0].plot(part.YEAR, part.on_feed * 100, color=colours[level], lw=0.9, label=level.replace('_', ' '))
    axes[1].plot(part.YEAR, part.feedlot_meat_share * 100, color=colours[level], lw=0.9)
    for base, style in zip(BASE_YEARS, ['-', ':']):
        part = offland[(offland.LEVEL == level) & (offland.BASE_YEAR == base)]
        axes[2].plot(part.YEAR, part.VALUE * 100, color=colours[level], lw=0.9, ls=style)
        part = feed_rows[(feed_rows.LEVEL == level) & (feed_rows.BASE_YEAR == base) & (feed_rows.FEED_EFFICIENCY == 'BAU')
                         & (feed_rows.CONVERGENCE == 2050) & (feed_rows.ITEM == 'summer cereals')]
        merged = part.merge(offland[(offland.LEVEL == level) & (offland.BASE_YEAR == base)][['YEAR', 'VALUE']],
                            on='YEAR', suffixes=('', '_offland'))
        axes[3].plot(merged.YEAR, merged.VALUE * merged.VALUE_offland, color=colours[level], lw=0.9, ls=style)
axes[0].plot(share_observed.index, share_observed.to_numpy() * 100, 'k.', ms=2)
titles = ['Herd on feed at one time (%)', 'Feedlot-finished beef (%)', 'Beef demand met off the land (%)',
          'Extra summer cereals (t per t beef)']
for ax, title in zip(axes, titles):
    ax.set_title(title, fontsize=6)
    ax.tick_params(labelsize=5)
axes[0].legend(fontsize=5, frameon=False)
fig.text(0.5, 0.005, 'Solid lines base year 2010, dotted lines base year 2021 (FEED_EFFICIENCY BAU, CONVERGENCE 2050)',
         ha='center', fontsize=5)
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(HERE / 'feedlot_coefficients.png', dpi=200)
