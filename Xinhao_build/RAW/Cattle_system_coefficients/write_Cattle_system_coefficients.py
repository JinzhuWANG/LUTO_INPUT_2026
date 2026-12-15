"""Write the per-system cattle coefficients to cattle_system_coefficients.csv, next to this script.

One row per (parameter, system). Systems are short- (about 70 days on feed), mid- (about 125 days) and long-fed
(about 350 days) feedlot cattle; `feedlot` marks a value shared by the three, and `grass` a LUTO2 grazing constant.
The source of each row is in its own column and in README.md.
"""
from pathlib import Path

import pandas as pd

WIED = 'Wiedemann et al. 2017, Animal Production Science 57, 1149-1162'
COLS = ['parameter', 'system', 'value', 'unit', 'source']
ROWS = [
    ('final_liveweight', 'short', 468, 'kg LW per head', WIED + ', Table 1'),
    ('final_liveweight', 'mid', 652, 'kg LW per head', WIED + ', Table 1'),
    ('final_liveweight', 'long', 784, 'kg LW per head', WIED + ', Table 1'),
    ('entry_liveweight', 'short', 347, 'kg LW per head', WIED + ', Table 1'),
    ('entry_liveweight', 'mid', 421, 'kg LW per head', WIED + ', Table 1'),
    ('entry_liveweight', 'long', 441, 'kg LW per head', WIED + ', Table 1'),
    ('mortality', 'short', 0.008, 'fraction over the feeding period', WIED + ', Table 1'),
    ('mortality', 'mid', 0.007, 'fraction over the feeding period', WIED + ', Table 1'),
    ('mortality', 'long', 0.021, 'fraction over the feeding period', WIED + ', Table 1'),
    ('days_on_feed', 'short', 69, 'days', WIED + ', Table 1'),
    ('days_on_feed', 'mid', 125, 'days', WIED + ', Table 1'),
    ('days_on_feed', 'long', 346, 'days', WIED + ', Table 1'),
    ('ghg_feedlot_stage', 'short', 4.6, 'kg CO2e per kg LW gain, feedlot gate-to-gate, excluding land use', WIED + ', Table 9'),
    ('ghg_feedlot_stage', 'mid', 5.2, 'kg CO2e per kg LW gain, feedlot gate-to-gate, excluding land use', WIED + ', Table 9'),
    ('ghg_feedlot_stage', 'long', 9.5, 'kg CO2e per kg LW gain, feedlot gate-to-gate, excluding land use', WIED + ', Table 9'),
    ('ghg_share_enteric', 'feedlot', 0.48, 'fraction of feedlot-stage GHG', WIED + ', Results, GHG emissions by subsystem'),
    ('ghg_share_manure', 'feedlot', 0.23, 'fraction of feedlot-stage GHG', WIED + ', Results, GHG emissions by subsystem'),
    ('share_of_cattle_on_feed', 'short', 0.200, 'fraction of head on feed', 'Condon 2025, Beef Central, segmented days-on-feed data'),
    ('share_of_cattle_on_feed', 'mid', 0.662, 'fraction of head on feed', 'Condon 2025, Beef Central, segmented days-on-feed data'),
    ('share_of_cattle_on_feed', 'long', 0.138, 'fraction of head on feed', 'Condon 2025, Beef Central, segmented days-on-feed data'),
    ('dse_per_head', 'grass', 8, 'DSE per head', 'LUTO2 luto/economics/agricultural/quantity.py, get_yield_pot'),
    ('grassfed_factor', 'grass', 0.85, 'fraction', 'LUTO2 luto/economics/agricultural/quantity.py, get_yield_pot'),
]

if __name__ == '__main__':
    table = pd.DataFrame(ROWS, columns=COLS)
    table.to_csv(Path(__file__).resolve().parent / 'cattle_system_coefficients.csv', index=False)
    print(table.drop(columns='source').to_string(index=False))
