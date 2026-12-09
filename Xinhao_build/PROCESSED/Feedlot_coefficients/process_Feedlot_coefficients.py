"""Feedlot coefficients for LUTO2: Layer 5, a table that is not spatial.

Run from the repository root after the five RAW folders are filled (see Xinhao_build/README.md):

    python Xinhao_build/PROCESSED/Feedlot_coefficients/process_Feedlot_coefficients.py

Writes feedlot_coefficients.csv (long format) and feedlot_coefficients.png next to this script.

Steps
1. Feedlot share. The share of the national beef cattle herd on feed (2005-2024) is projected to 2100 with
   ETS(A,Ad,N). Low is the lower bound of the 95 % prediction interval, Medium the mean forecast, High the upper
   bound of the 80 % interval and Very_High the upper bound of the 95 % interval. A projected share is not allowed to
   fall below the observed 2010 share (only Low reaches it, from 2039).
2. Meat share by system. Head on feed is split into short-, mid- and long-fed cattle; each system's share of beef is
   its head share times its meat yield per head.
3. Ratios. For GHG, water, cost and revenue, the beef-weighted mean intensity over the four systems is divided by
   the grass-finished intensity. The grass-finished cost and revenue per kg meat come from the LUTO2 2010-base
   livestock layers, averaged over every cell of natural and modified pasture.
4. Feed. Each system's crop feed per tonne of beef (the backgrounding on pasture plus the feedlot ration) is weighted
   by its meat share. The food demand model already counts its own beef feed per tonne, so the extra feed is the
   weighted feed minus the demand model's beef feed. Under FEED_EFFICIENCY 'High' the demand model's beef feed falls
   linearly from the BAU value in 2010 to its High value in the CONVERGENCE year.
5. Base year. LUTO's base-year beef data are observed, so they already contain the cattle on feed in that year.
   Every ratio is divided by its base-year value (1 in the base year) and the extra feed has its base-year value
   subtracted (0 in the base year). Both 2010 and 2021 are written (column BASE_YEAR).
"""
import os
import warnings

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.exponential_smoothing.ets import ETSModel

warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', '..', 'RAW')
YEARS = list(range(2010, 2101))
BASE_YEARS = [2010, 2021]
LEVELS = ['Low', 'Medium', 'High', 'Very_High']
FEEDLOT = ['short', 'mid', 'long']
BEEF_LANDUSES = ['Beef - modified land', 'Beef - natural land']
FEED_SETTINGS = [('BAU', 2050), ('BAU', 2100), ('High', 2050), ('High', 2100)]
# LUTO commodities that can carry feed demand. Summer legumes and summer oilseeds are imported for feed in the
# demand model, so extra feed of them does not change domestic production.
DEMAND_COMMODITIES = ['cotton', 'hay', 'summer cereals', 'winter cereals', 'winter legumes', 'winter oilseeds',
                      'sugar', 'nuts', 'vegetables']

# ---------------------------------------------------------------------------- inputs
share_obs = pd.read_csv(os.path.join(RAW, 'Feedlot_cattle_share', 'feedlot_cattle_share.csv'))
share_obs = share_obs.dropna(subset=['share_of_national_herd_pct']).set_index('year')['share_of_national_herd_pct']
share_obs = share_obs.loc[2005:2024]
rations = pd.read_csv(os.path.join(RAW, 'Feedlot_rations', 'feedlot_rations.csv'))
coef = pd.read_csv(os.path.join(RAW, 'Cattle_system_coefficients', 'cattle_system_coefficients.csv'))
coef = coef.set_index(['parameter', 'system'])['value']
FEED_XLSX = os.path.join(RAW, 'FoodDemand_feed_rations', 'Feed_rations_AUS.xlsx')
LUTO = os.path.join(RAW, 'LUTO_2010_livestock_inputs')

# ---------------------------------------------------------------------------- 1. feedlot share
fit = ETSModel(share_obs, error='add', trend='add', seasonal=None, damped_trend=True).fit(disp=False)
n = 2100 - 2024
pred = fit.get_prediction(start=len(share_obs), end=len(share_obs) + n - 1)
pi95, pi80 = pred.summary_frame(alpha=0.05), pred.summary_frame(alpha=0.20)
proj = pd.DataFrame({'Low': pi95['pi_lower'].values, 'Medium': fit.forecast(n).values,
                     'High': pi80['pi_upper'].values, 'Very_High': pi95['pi_upper'].values},
                    index=range(2025, 2101))
proj = proj.clip(lower=share_obs.loc[2010])
share = pd.concat([pd.DataFrame({lv: share_obs for lv in LEVELS}), proj]).loc[2010:2100] / 100

# ---------------------------------------------------------------------------- 2. meat share by system
mf = coef[('meat_per_kg_liveweight', 'feedlot')]
meat_yield = {'grass': coef[('meat_yield', 'grass')]}
for s in FEEDLOT:
    meat_yield[s] = coef[('final_liveweight', s)] * mf * (1 - coef[('mortality', s)])
rows = []
for lv in LEVELS:
    for yr, p in share[lv].items():
        head = {'grass': 1 - p, **{s: p * coef[('share_of_cattle_on_feed', s)] for s in FEEDLOT}}
        meat = {s: head[s] * meat_yield[s] for s in head}
        tot = sum(meat.values())
        rows += [(lv, yr, s, meat[s] / tot) for s in meat]
meat_share = pd.DataFrame(rows, columns=['LEVEL', 'YEAR', 'system', 'meat_share'])

# ---------------------------------------------------------------------------- 3. ratios
agec = pd.read_hdf(os.path.join(LUTO, 'agec_lvstk.h5'))
feed_req = pd.read_hdf(os.path.join(LUTO, 'feed_req.h5')).to_numpy()
pasture = pd.read_hdf(os.path.join(LUTO, 'pasture_kg_dm_ha.h5')).to_numpy()
pur = {k: pd.read_hdf(os.path.join(LUTO, f'safe_pur_{k}.h5')).to_numpy() for k in ['natl', 'modl']}
water_price = np.nan_to_num(pd.read_hdf(os.path.join(LUTO, 'water_delivery_price.h5')).to_numpy())
B = {k: agec[(k, 'BEEF')].to_numpy() for k in ['QC', 'AC', 'FLC', 'FOC', 'FDC', 'WR_DRN', 'F1', 'Q1', 'P1', 'F3', 'Q3', 'P3']}
print(f"mean LUTO Q1 for beef {np.nanmean(B['Q1']) * 1000:.2f} kg per head, table value {meat_yield['grass']}")

def cost_per_kg_meat(yield_pot):
    """Grass-finished cost per kg meat in one cell (head per ha cancels from LUTO's per-ha cost formula)."""
    cost_ha = B['QC'] * yield_pot + B['AC'] + B['FLC'] + B['FOC'] + B['FDC'] + B['WR_DRN'] * yield_pot * water_price
    meat_kg = yield_pot * B['F1'] * B['Q1'] * 1000
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.where(meat_kg > 0, cost_ha / meat_kg, np.nan)

denom = 365 * coef[('dse_per_head', 'grass')] * coef[('grassfed_factor', 'grass')]
yield_pot = {k: feed_req * pasture / denom * pur[k] for k in pur}
grass_cost = np.nanmean(np.concatenate([cost_per_kg_meat(yield_pot['natl']), cost_per_kg_meat(yield_pot['modl'])]))
with np.errstate(divide='ignore', invalid='ignore'):
    rev_cell = np.where(B['F1'] * B['Q1'] > 0,
                        (B['F1'] * B['Q1'] * B['P1'] + B['F3'] * B['Q3'] * B['P3']) / (B['F1'] * B['Q1'] * 1000), np.nan)
grass_rev = np.nanmean(rev_cell)
by = coef[('boneless_meat_yield', 'feedlot')]
intensity = {
    'ghg': {s: coef[('ghg', s)] for s in ['grass'] + FEEDLOT},
    'water': {s: coef[('water', s)] for s in ['grass'] + FEEDLOT},
    'cost': {'grass': grass_cost, **{s: coef[('cost_per_kg_carcass', s)] / by for s in FEEDLOT}},
    'revenue': {'grass': grass_rev, **{s: coef[('revenue_per_kg_carcass', s)] / by for s in FEEDLOT}},
}
print(f'grass-finished cost {grass_cost:.4f} and revenue {grass_rev:.4f} AUD per kg meat')
ratio_rows = []
for t, cr in intensity.items():
    r = meat_share.assign(v=meat_share.meat_share * meat_share.system.map(cr))
    r = r.groupby(['LEVEL', 'YEAR'], as_index=False).v.sum()
    ratio_rows.append(r.assign(TYPE=t, VALUE=r.v / cr['grass']).drop(columns='v'))
ratios = pd.concat(ratio_rows, ignore_index=True)

# ---------------------------------------------------------------------------- 4. feed
fcrs = pd.read_excel(FEED_XLSX, sheet_name='FCR').assign(Livestock=lambda d: d.Livestock.str.strip())
comp = pd.read_excel(FEED_XLSX, sheet_name='Composition').rename(columns=str.strip)
cols = list(comp.columns[comp.columns.get_loc('Eggs'):comp.columns.get_loc('SoyMilk') + 1])
c = comp.copy()
c[cols] = c[cols].div(c['CF'], axis=0)
c = c.groupby('SPREAD')[cols].sum(min_count=0)
c = (c / c.sum()).drop(columns='Microbial').reset_index().melt(id_vars='SPREAD', var_name='Livestock', value_name='Ratio')
dm = c.merge(fcrs)
dm = dm[dm.Livestock == 'Beef']
# Beef crop feed per tonne of beef in the demand model (au.food.demand Feed_module/Food+feed_estimation_function.R)
dm_bau = (dm.Ratio * dm.FCR_BAU * dm.Crop_fraction / dm.LW_DW).set_axis(dm.SPREAD)
dm_high = (dm.Ratio * dm.FCR_High * dm.Crop_fraction / dm.LW_DW).set_axis(dm.SPREAD)

spread = {s.lower(): s for s in dm_bau.index}
missing = set(rations.luto_commodity.str.lower()) - set(spread)
assert not missing, f'ration commodities with no SPREAD group in the demand model: {missing}'
rations['SPREAD'] = rations.luto_commodity.str.lower().map(spread)
stage_fcr = {'grass': dm_bau}
for s in FEEDLOT:
    entry = coef[('entry_liveweight', s)] * mf * (1 - coef[('mortality', s)]) / 1000      # t meat per head
    close = meat_yield[s] / 1000                                                          # t meat per head
    on_pasture = dm_bau * entry
    in_feedlot = (rations[f'{s}_fed'] * coef[('days_on_feed', s)] * rations.multiplier / 1000).groupby(rations.SPREAD).sum()
    stage_fcr[s] = on_pasture.add(in_feedlot, fill_value=0) / close
stage_fcr = pd.DataFrame(stage_fcr).fillna(0)
merged = []
for (lv, yr), g in meat_share.groupby(['LEVEL', 'YEAR']):
    w = g.set_index('system').meat_share
    merged.append((stage_fcr[w.index] * w).sum(axis=1).rename('fcr').reset_index().assign(LEVEL=lv, YEAR=yr))
merged = pd.concat(merged, ignore_index=True)
feed = []
for fe, conv in FEED_SETTINGS:
    wgt = ((merged.YEAR - 2010) / (conv - 2010)).clip(0, 1) if fe == 'High' else 0.0
    dm_fcr = merged.SPREAD.map(dm_bau) + (merged.SPREAD.map(dm_high) - merged.SPREAD.map(dm_bau)) * wgt
    feed.append(merged.assign(FEED_EFFICIENCY=fe, CONVERGENCE=conv, VALUE=merged.fcr - dm_fcr))
feed = pd.concat(feed, ignore_index=True)
feed['ITEM'] = feed.SPREAD.str.lower()
feed = feed[feed.ITEM.isin(DEMAND_COMMODITIES)]
nonzero = feed.groupby('ITEM').VALUE.apply(lambda v: v.abs().max() > 1e-12)
feed = feed[feed.ITEM.isin(nonzero[nonzero].index)].assign(TYPE='feed')

# ---------------------------------------------------------------------------- 5. base year and output
grid = pd.DataFrame(FEED_SETTINGS, columns=['FEED_EFFICIENCY', 'CONVERGENCE'])
ratios = pd.concat([ratios.merge(grid, how='cross').assign(ITEM=lu) for lu in BEEF_LANDUSES], ignore_index=True)
raw = pd.concat([ratios, feed], ignore_index=True)
raw.to_csv(os.path.join(HERE, 'feedlot_coefficients_not_anchored.csv'), index=False,
           columns=['LEVEL', 'FEED_EFFICIENCY', 'CONVERGENCE', 'YEAR', 'TYPE', 'ITEM', 'VALUE'])
key = ['LEVEL', 'FEED_EFFICIENCY', 'CONVERGENCE', 'TYPE', 'ITEM']
out = []
for base in BASE_YEARS:
    b = raw[raw.YEAR == base].set_index(key).VALUE
    x = raw.join(b.rename('BASE_VALUE'), on=key)
    is_ratio = x.TYPE != 'feed'
    x['VALUE'] = np.where(is_ratio, x.VALUE / x.BASE_VALUE, x.VALUE - x.BASE_VALUE)
    out.append(x.assign(BASE_YEAR=base))
out = pd.concat(out, ignore_index=True)
out['UNIT'] = np.where(out.TYPE == 'feed', 't per t beef', 'ratio to base year')
order = {lv: i for i, lv in enumerate(LEVELS)}
out = out.sort_values(['BASE_YEAR', 'LEVEL', 'FEED_EFFICIENCY', 'CONVERGENCE', 'TYPE', 'ITEM', 'YEAR'],
                      key=lambda s: s.map(order) if s.name == 'LEVEL' else s)
COLS = ['BASE_YEAR', 'LEVEL', 'FEED_EFFICIENCY', 'CONVERGENCE', 'YEAR', 'TYPE', 'ITEM', 'VALUE', 'UNIT']
out = out[COLS].reset_index(drop=True)
assert not out.VALUE.isna().any()
for base in BASE_YEARS:
    at = out[(out.BASE_YEAR == base) & (out.YEAR == base)]
    assert np.allclose(at[at.TYPE != 'feed'].VALUE, 1) and np.allclose(at[at.TYPE == 'feed'].VALUE, 0)
out.to_csv(os.path.join(HERE, 'feedlot_coefficients.csv'), index=False)
print(len(out), 'rows;', out.groupby(['TYPE']).ITEM.unique().to_dict())

# ---------------------------------------------------------------------------- plot
colours = {'Low': '#4477AA', 'Medium': '#EE8833', 'High': '#228833', 'Very_High': '#CC3333'}
panels = [('share', None), ('ghg', 'Beef - modified land'), ('water', 'Beef - modified land'),
          ('cost', 'Beef - modified land'), ('revenue', 'Beef - modified land'),
          ('feed', 'summer cereals'), ('feed', 'winter cereals'), ('feed', 'hay')]
fig, axes = plt.subplots(2, 4, figsize=(6.69, 3.4), sharex=True)
sel = out[(out.FEED_EFFICIENCY == 'BAU') & (out.CONVERGENCE == 2050)]
for ax, (t, item) in zip(axes.flat, panels):
    for lv in LEVELS:
        if t == 'share':
            ax.plot(share.index, share[lv] * 100, color=colours[lv], lw=0.9, label=lv.replace('_', ' '))
        else:
            for base, ls in zip(BASE_YEARS, ['-', ':']):
                d = sel[(sel.BASE_YEAR == base) & (sel.LEVEL == lv) & (sel.TYPE == t) & (sel.ITEM == item)]
                ax.plot(d.YEAR, d.VALUE, color=colours[lv], lw=0.9, ls=ls)
    ax.plot(share_obs.index, share_obs.values, 'k.', ms=2) if t == 'share' else None
    title = {'share': 'Share of herd on feed (%)', 'feed': f'Extra {item} (t per t beef)'}.get(t, f"{'GHG' if t == 'ghg' else t.capitalize()} ratio")
    ax.set_title(title, fontsize=6)
    ax.tick_params(labelsize=5)
axes.flat[0].legend(fontsize=5, frameon=False)
fig.text(0.5, 0.005, 'Solid lines base year 2010, dotted lines base year 2021 (FEED_EFFICIENCY BAU, CONVERGENCE 2050)',
         ha='center', fontsize=5)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(os.path.join(HERE, 'feedlot_coefficients.png'), dpi=200)
