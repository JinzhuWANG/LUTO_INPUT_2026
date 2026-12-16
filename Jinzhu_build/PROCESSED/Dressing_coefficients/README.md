# Carcass gain per kg of liveweight gain

`process_Dressing_coefficients.py` transcribes the measured datasets (entry LW, exit LW, HSCW, with table and page)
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
