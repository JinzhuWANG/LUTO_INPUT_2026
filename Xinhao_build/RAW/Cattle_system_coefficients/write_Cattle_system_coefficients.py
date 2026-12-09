"""Write the per-system cattle coefficients to cattle_system_coefficients.csv (run from this folder).

One row per (parameter, system). Systems are grass (grass-finished), short (about 90 days on feed), mid (about 150 days)
and long (about 300 days). The source of each row is in its own column and in README.md.
"""
import pandas as pd

WIED = 'Wiedemann et al. 2017, Animal Production Science 57, 1149-1162'
COLS = ['parameter', 'system', 'value', 'unit', 'source']
ROWS = [
    ('final_liveweight', 'short', 468, 'kg LW per head', WIED),
    ('final_liveweight', 'mid', 652, 'kg LW per head', WIED),
    ('final_liveweight', 'long', 784, 'kg LW per head', WIED),
    ('entry_liveweight', 'short', 347, 'kg LW per head', WIED),
    ('entry_liveweight', 'mid', 421, 'kg LW per head', WIED),
    ('entry_liveweight', 'long', 441, 'kg LW per head', WIED),
    ('mortality', 'short', 0.008, 'fraction over the feeding period', WIED),
    ('mortality', 'mid', 0.007, 'fraction over the feeding period', WIED),
    ('mortality', 'long', 0.021, 'fraction over the feeding period', WIED),
    ('days_on_feed', 'short', 69, 'days', WIED),
    ('days_on_feed', 'mid', 125, 'days', WIED),
    ('days_on_feed', 'long', 346, 'days', WIED),
    ('share_of_cattle_on_feed', 'short', 0.200, 'fraction of head on feed', 'Condon 2025, Beef Central, segmented days-on-feed data'),
    ('share_of_cattle_on_feed', 'mid', 0.662, 'fraction of head on feed', 'Condon 2025, Beef Central, segmented days-on-feed data'),
    ('share_of_cattle_on_feed', 'long', 0.138, 'fraction of head on feed', 'Condon 2025, Beef Central, segmented days-on-feed data'),
    ('meat_per_kg_liveweight', 'feedlot', 0.6817, 'kg retail boneless meat per kg LW', 'Paper 3 (Pan et al.) Supplementary Section 2.3'),
    ('meat_yield', 'grass', 233.24, 'kg meat per head', 'mean of LUTO 2010 input Q1 for beef (agec_lvstk.h5)'),
    ('ghg', 'grass', 12.0, 'kg CO2e per kg LW', WIED + ', back-calculated from the grass-finished comparison in the Discussion'),
    ('ghg', 'short', 9.9, 'kg CO2e per kg LW', WIED),
    ('ghg', 'mid', 9.4, 'kg CO2e per kg LW', WIED),
    ('ghg', 'long', 10.6, 'kg CO2e per kg LW', WIED),
    ('water', 'grass', 0.200, 'ML per t LW', WIED + ', back-calculated from the grass-finished comparison in the Discussion'),
    ('water', 'short', 0.296, 'ML per t LW', WIED),
    ('water', 'mid', 0.308, 'ML per t LW', WIED),
    ('water', 'long', 0.206, 'ML per t LW', WIED),
    ('cost_per_kg_carcass', 'short', 7.03, 'AUD per kg carcass weight', 'Beef Central 19 Jun 2025, grainfed trading budget breakeven'),
    ('cost_per_kg_carcass', 'mid', 6.73, 'AUD per kg carcass weight', 'Beef Central 5 Jun 2024, 100-day trading budget'),
    ('cost_per_kg_carcass', 'long', 6.73, 'AUD per kg carcass weight', 'Beef Central 5 Jun 2024, 100-day trading budget (no long-fed figure)'),
    ('revenue_per_kg_carcass', 'short', 9.05, 'AUD per kg carcass weight', 'Beef Central 10 Feb 2022, 100-day grainfed contract price 900-910 c/kg'),
    ('revenue_per_kg_carcass', 'mid', 11.00, 'AUD per kg carcass weight', 'Beef Central 16 Nov 2022, 150-day grainfed program 1100 c/kg'),
    ('revenue_per_kg_carcass', 'long', 16.00, 'AUD per kg carcass weight', 'Beef Central 13 Mar 2025, Wagyu F1 carcase 16 AUD/kg'),
    ('boneless_meat_yield', 'feedlot', 0.684, 'kg boneless meat per kg carcass weight', 'MLA final report B.CCH.2072'),
    ('dse_per_head', 'grass', 8, 'DSE per head', 'LUTO2 luto/economics/agricultural/quantity.py, get_yield_pot'),
    ('grassfed_factor', 'grass', 0.85, 'fraction', 'LUTO2 luto/economics/agricultural/quantity.py, get_yield_pot'),
]
df = pd.DataFrame(ROWS, columns=COLS)
df.to_csv('cattle_system_coefficients.csv', index=False)
print(df.drop(columns='source').to_string(index=False))
