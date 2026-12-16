"""Step 8: crop feed and feedlot-stage emissions per tonne of feedlot carcass gain, 2010-2100.

    python script_8_Feedlot_feed_and_GHG.py

Reads PROCESSED/Feedlot_gain_share/history_2010_2025.csv (script_7), PROCESSED/Feedlot_band_parameters/ (script_6),
PROCESSED/Dressing_coefficients/ (script_5) and RAW/FoodDemand_feed_rations/Feed_rations_AUS.xlsx. Writes
PROCESSED/Feedlot_feed_and_GHG/feedlot_feed_ghg.csv.

LUTO moves (g(t) - g_base) / (1 - g_base) of beef meat demand off the land (script_7). That beef is feedlot carcass gain.
For each tonne of it this step gives
- the extra crop feed: the feedlot ration per tonne of carcass gain less the beef feed per tonne that the food demand
  model already counts, on the demand model's FEED_EFFICIENCY path;
- the feedlot-stage emissions: enteric methane and manure. Ration production is counted by LUTO on the crop land that
  grows the extra feed, and feedlot operations (3 %) are left out.

Every band value is weighted by the stock share of the band (script_7, step 3) and by its carcass gain per head per day.
For 2026 on, the 2022-2025 mean stock share is used, as script_7 uses the 2022-2025 mean gain rate.

Values transcribed from Wiedemann et al. (2017), Animal Production Science 57, 1149-1162, doi:10.1071/AN15454
(closed access; read from a copy the user obtained, as in script_6):
- RATION_PER_T: Table 5 p.1152, commodity purchases per tonne of ration (as-fed), kg, averaged over 2 years.
- DMI: Table 1 p.1151, dry matter intake, kg per head per day.
- GHG_PER_KG_LWG: Table 9 p.1155, global warming excluding land use change, kg CO2-e per kg liveweight gain.
- SUBSYSTEM_SHARE: p.1155, 'GHG emissions - feedlot gate-to-gate': 48 % from livestock enteric methane and 23 % from
  manure emission sources.

ASSUMED, marked where used:
- The 200-299 d band takes the ration, intake and emissions of the long-fed class (346 d), the only class above 200 d.
- The as-fed shares of Table 5 are applied to the dry matter intake of Table 1. The paper does not report the ration
  moisture, so the as-fed tonnage of each ingredient is not recovered.
- FEED_COMMODITY maps each ingredient to a LUTO commodity grown for feed, at the fraction given. By-products (meals,
  cottonseed, hulls, molasses) and supplements count 0. Silage counts as hay by its dry
  matter, 0.325 t per t, the 32.5% dry matter (as fed) of maize silage in Feedipedia (INRAE, CIRAD, AFZ and FAO,
  https://www.feedipedia.org/node/12871).
"""
from pathlib import Path

import numpy as np
import pandas as pd

from script_7_Feedlot_gain_share import BANDS, DRESSING, END

ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / 'PROCESSED'
OUT = PROCESSED / 'Feedlot_feed_and_GHG'
FEED_XLSX = ROOT / 'RAW' / 'FoodDemand_feed_rations' / 'Feed_rations_AUS.xlsx'

WIEDEMANN = 'Wiedemann et al. 2017, Anim. Prod. Sci. 57:1149-1162, doi:10.1071/AN15454'
CLASS_OF_BAND = {'<100': 'short', '100-199': 'mid', '200-299': 'long', '300+': 'long'}   # 200-299: ASSUMED

# Table 5 p.1152, kg per tonne of ration (as-fed): short-fed domestic, mid-fed export, long-fed export
RATION_PER_T = {
    'barley':                 (75.7, 94.7, 136.7),
    'maize':                  (68.7, 0.0, 0.0),
    'sorghum':                (311.2, 289.4, 157.3),
    'wheat':                  (225.6, 295.8, 309.3),
    'canola meal':            (0.7, 0.9, 1.3),
    'cottonseed meal':        (20.1, 23.9, 0.0),
    'white fluffy cottonseed': (61.8, 63.4, 0.0),
    'hay':                    (26.1, 33.6, 2.9),
    'straw':                  (10.6, 3.2, 89.0),
    'silage':                 (111.7, 85.1, 199.0),
    'cotton hulls':           (4.3, 17.2, 0.0),
    'oil':                    (7.2, 12.2, 1.6),
    'molasses':               (25.1, 21.9, 71.2),
    'dry supplement':         (0.0, 0.0, 31.7),
    'wet supplement':         (51.2, 58.7, 0.0),
}
DMI = {'short': 9.0, 'mid': 10.7, 'long': 10.1}                  # Table 1 p.1151, kg DM per head per day
GHG_PER_KG_LWG = {'short': 4.6, 'mid': 5.2, 'long': 9.5}         # Table 9 p.1155, kg CO2-e per kg LWG
SUBSYSTEM_SHARE = {'Enteric fermentation (CH4)': 0.48, 'Manure (CH4 and N2O)': 0.23}   # p.1155 text

# ingredient -> (LUTO commodity, t of the commodity per t of the ingredient); ASSUMED, see the docstring
FEED_COMMODITY = {
    'barley': ('winter cereals', 1.0), 'wheat': ('winter cereals', 1.0),
    'maize': ('summer cereals', 1.0), 'sorghum': ('summer cereals', 1.0),
    'oil': ('winter oilseeds', 1.0),
    'hay': ('hay', 1.0), 'straw': ('hay', 1.0), 'silage': ('hay', 0.325),
}
FEED_SETTINGS = [('BAU', 2050), ('BAU', 2100), ('High', 2050), ('High', 2100)]
# LUTO commodities that can carry feed demand (summer legumes and summer oilseeds are imported for feed in the demand
# model, so extra feed of them does not change domestic production)
DEMAND_COMMODITIES = ['cotton', 'hay', 'summer cereals', 'winter cereals', 'winter legumes', 'winter oilseeds',
                      'sugar', 'nuts', 'vegetables']
CHECKS = []


def check(name, value, expected, tolerance):
    ok = abs(value - expected) <= tolerance
    CHECKS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {value:.6g} (expected {expected:.6g} +/- {tolerance:g})")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    years = np.arange(2010, END + 1)

    # stock share per band and year; 2026 on: the 2022-2025 mean
    history = pd.read_csv(PROCESSED / 'Feedlot_gain_share' / 'history_2010_2025.csv').set_index('YEAR')
    stock = history[[f'stock_share_{band}' for band in BANDS]].set_axis(BANDS, axis=1)
    stock = stock.div(stock.sum(axis=1), axis=0)
    future = stock.loc[2022:2025].mean()
    stock = stock.reindex(years)
    stock.loc[2026:] = future.to_numpy()

    band = (pd.read_csv(PROCESSED / 'Feedlot_band_parameters' / 'feedlot_band_parameters.csv')
            .pivot(index='DOF_BAND', columns='PARAMETER', values='VALUE').loc[BANDS])
    dressing = (pd.read_csv(PROCESSED / 'Dressing_coefficients' / 'dressing_coefficients.csv')
                .query('DRESSING == @DRESSING').set_index('DOF_BAND').VALUE[BANDS])
    lwg = band['liveweight daily gain'] * (1 - band['mortality'])            # kg LW per head per day
    carcass = lwg * dressing                                                 # kg carcass weight per head per day

    # feed per head per day by band and commodity (kg), then per tonne of carcass gain
    ration = pd.DataFrame(RATION_PER_T, index=['short', 'mid', 'long']).T
    for cls in ration:
        check(f'Table 5 {cls}-fed ration sums to 1000 kg', ration[cls].sum(), 1000.0, 0.05)
    per_head = pd.DataFrame(0.0, index=BANDS, columns=sorted({c for c, _ in FEED_COMMODITY.values()}))
    for ingredient, (commodity, fraction) in FEED_COMMODITY.items():
        for b in BANDS:
            cls = CLASS_OF_BAND[b]
            per_head.loc[b, commodity] += ration.loc[ingredient, cls] / 1000 * DMI[cls] * fraction
    ration_per_t_gain = (stock @ per_head).div(stock @ carcass, axis=0)       # t feed per t carcass gain, by year

    # demand model beef feed per tonne of dressed weight (au.food.demand Feed_module)
    composition = pd.read_excel(FEED_XLSX, sheet_name='Composition').rename(columns=str.strip)
    livestock = list(composition.columns[composition.columns.get_loc('Eggs'):composition.columns.get_loc('SoyMilk') + 1])
    composition[livestock] = composition[livestock].div(composition['CF'], axis=0)
    by_group = composition.groupby('SPREAD')[livestock].sum(min_count=0)
    feed_ratio = (by_group / by_group.sum())['Beef']
    feed_ratio.index = feed_ratio.index.str.lower()
    fcr = pd.read_excel(FEED_XLSX, sheet_name='FCR').assign(Livestock=lambda d: d.Livestock.str.strip()).set_index('Livestock').loc['Beef']
    demand_bau = feed_ratio * fcr['FCR_BAU'] * fcr['Crop_fraction'] / fcr['LW_DW']
    demand_high = feed_ratio * fcr['FCR_High'] * fcr['Crop_fraction'] / fcr['LW_DW']
    missing = set(per_head.columns) - set(feed_ratio.index)
    assert not missing, f'feed commodities with no SPREAD group in the demand model: {missing}'

    rows = []
    for efficiency, convergence in FEED_SETTINGS:
        weight = np.clip((years - 2010) / (convergence - 2010), 0, 1) if efficiency == 'High' else np.zeros(len(years))
        for commodity in DEMAND_COMMODITIES:
            if commodity not in feed_ratio.index:
                continue
            ration_t = ration_per_t_gain[commodity].to_numpy() if commodity in ration_per_t_gain else np.zeros(len(years))
            demand_t = demand_bau[commodity] + (demand_high[commodity] - demand_bau[commodity]) * weight
            value = ration_t - demand_t
            if np.abs(value).max() > 1e-12:
                rows.append(pd.DataFrame({'FEED_EFFICIENCY': efficiency, 'CONVERGENCE': convergence, 'YEAR': years,
                                          'TYPE': 'feed', 'ITEM': commodity, 'VALUE': value,
                                          'UNIT': 't per t of feedlot carcass gain'}))

    # feedlot-stage emissions per kg carcass gain: gain-weighted GHG per kg LWG over the carcass per kg LWG
    ghg_lwg = pd.Series({b: GHG_PER_KG_LWG[CLASS_OF_BAND[b]] for b in BANDS})
    ghg_per_kg_carcass = (stock @ (lwg * ghg_lwg)) / (stock @ carcass)
    for efficiency, convergence in FEED_SETTINGS:
        for item, share in SUBSYSTEM_SHARE.items():
            rows.append(pd.DataFrame({'FEED_EFFICIENCY': efficiency, 'CONVERGENCE': convergence, 'YEAR': years,
                                      'TYPE': 'ghg', 'ITEM': item, 'VALUE': (ghg_per_kg_carcass * share).to_numpy(),
                                      'UNIT': 'kg CO2e per kg of feedlot carcass gain'}))

    table = pd.concat(rows, ignore_index=True)
    assert not table.VALUE.isna().any()
    assert not table.duplicated(['FEED_EFFICIENCY', 'CONVERGENCE', 'YEAR', 'TYPE', 'ITEM']).any()
    table.round(6).to_csv(OUT / 'feedlot_feed_ghg.csv', index=False, lineterminator='\n')

    summary = pd.DataFrame({'ration_t_per_t_gain_' + c: ration_per_t_gain[c] for c in ration_per_t_gain}
                           | {'ghg_kg_per_kg_carcass_gain': ghg_per_kg_carcass}).loc[[2010, 2025, 2026, 2050]]
    summary.round(4).to_csv(OUT / 'summary.csv', lineterminator='\n')
    print(summary.round(4).to_string())
    print('demand model beef feed, t per t dressed weight (BAU / High):')
    print(pd.DataFrame({'BAU': demand_bau, 'High': demand_high}).round(4).to_string())

    # checks
    check('stock shares sum to 1 in every year', float((stock.sum(axis=1) - 1).abs().max()), 0.0, 1e-9)
    check('feed and ghg rows (4 settings x 91 years x 8 items)', len(table), 2912, 0)
    feed_2010 = table.query("TYPE == 'feed' and YEAR == 2010 and FEED_EFFICIENCY == 'BAU' and CONVERGENCE == 2050")
    check('BAU and High feed equal in 2010', float((feed_2010.set_index('ITEM').VALUE - table.query(
        "TYPE == 'feed' and YEAR == 2010 and FEED_EFFICIENCY == 'High' and CONVERGENCE == 2050").set_index('ITEM').VALUE).abs().max()), 0.0, 1e-12)
    # expected values of the build of 2026-12-16
    check('ghg kg CO2e per kg carcass gain, 2010', float(ghg_per_kg_carcass[2010]), 9.4632, 0.0005)
    check('ghg kg CO2e per kg carcass gain, 2026 on', float(ghg_per_kg_carcass[2050]), 9.7579, 0.0005)
    check('ration winter cereals t per t carcass gain, 2010', float(ration_per_t_gain.loc[2010, 'winter cereals']), 3.9068, 0.0005)
    check('ration summer cereals t per t carcass gain, 2026 on', float(ration_per_t_gain.loc[2050, 'summer cereals']), 2.7616, 0.0005)
    check('demand model beef feed, winter cereals, BAU t per t', float(demand_bau['winter cereals']), 0.9697, 0.0005)
    for year in (2026, 2100):
        check(f'emissions constant after 2025 ({year} = 2026)', float(ghg_per_kg_carcass[year] - ghg_per_kg_carcass[2026]), 0.0, 1e-12)
    print(f'{sum(CHECKS)} PASS, {len(CHECKS) - sum(CHECKS)} FAIL')
    if not all(CHECKS):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
