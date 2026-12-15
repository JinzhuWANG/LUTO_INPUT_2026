"""Write the hand-compiled feedlot finishing rations to feedlot_rations.csv, next to this script.

Each value is kg per tonne of ration (as fed) in Table 5 of Wiedemann et al. (2017) times the mean dry matter
intake in their Table 1 (9.0, 10.7 and 10.1 kg per head per day), divided by 1,000.

One row per feed ingredient. short_fed, mid_fed and long_fed are kg of the ingredient per head per day on feed.
multiplier is the fraction of the ingredient that is a LUTO commodity grown for feed (0 for by-products, 0.325 for
silage). The sources are in README.md.
"""
from pathlib import Path
import pandas as pd

COLS = ['luto_commodity', 'ingredient', 'multiplier', 'byproduct', 'short_fed', 'mid_fed', 'long_fed']
ROWS = [
    ('Winter cereals', 'barley', 1.000, 0, 0.6813, 1.01329, 1.38067),
    ('Winter cereals', 'wheat', 1.000, 0, 2.0304, 3.16506, 3.12393),
    ('Summer cereals', 'maize', 1.000, 0, 0.6183, 0.00000, 0.00000),
    ('Summer cereals', 'sorghum', 1.000, 0, 2.8008, 3.09658, 1.58873),
    ('Sugar', 'molasses', 0.000, 1, 0.0000, 0.00000, 0.00000),
    ('Cotton', 'cottonseed meal', 0.000, 1, 0.0000, 0.00000, 0.00000),
    ('Cotton', 'white fluffy cottonseed', 0.000, 1, 0.0000, 0.00000, 0.00000),
    ('Cotton', 'cotton hulls', 0.000, 1, 0.0000, 0.00000, 0.00000),
    ('Winter oilseeds', 'canola meal', 0.000, 1, 0.0000, 0.00000, 0.00000),
    ('Winter oilseeds', 'oil', 1.000, 0, 0.0648, 0.13054, 0.01616),
    ('Hay', 'hay', 1.000, 0, 0.2349, 0.35952, 0.02929),
    ('Hay', 'straw', 1.000, 0, 0.0954, 0.03424, 0.89890),
    ('Hay', 'silage', 0.325, 0, 1.0053, 0.91057, 2.00990),
]
df = pd.DataFrame(ROWS, columns=COLS)
df.to_csv(Path(__file__).resolve().parent / "feedlot_rations.csv", index=False)
print(df.to_string(index=False))
