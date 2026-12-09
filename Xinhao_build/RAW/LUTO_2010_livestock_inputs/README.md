# LUTO2 2010-base livestock layers

Six layers of the LUTO2 2010-base input data. The processing script uses them for the cost and revenue per kg of meat
of grass-finished beef, averaged over every cell of natural and modified pasture.

## How it was obtained (copied from the LUTO2 input folder)

The 2010-base input data are not public. The copy used is the input folder of the Ag2050 runs on NCI Gadi, copied to the
Deakin HPC on 2026-12-08 (files dated 2026-11-12).

| File | Bytes | sha256 |
|---|---|---|
| `agec_lvstk.h5` | 248,640,403 | `4ecebb315c5e6694cb67d4f12dfc99954356d866482808e1a95cb2595a610eed` |
| `feed_req.h5` | 535,512 | `7bd173c169ffbc3f3cfa0389528fd3eb11916ea805d8a7816b9642bd3b9a95c1` |
| `pasture_kg_dm_ha.h5` | 8,072,279 | `c825aa92e001a9984367bcbc38a4e9b7e849861d23b6e2e5f5f0a38e926fc424` |
| `safe_pur_natl.h5` | 441,611 | `f3cdb17957ead038f35d69ecacf4771485a44da93a1d569b368717f6e4bb42c5` |
| `safe_pur_modl.h5` | 459,042 | `15bac4ecfab3360c12475e0d4e2458c471bde7f4be29eb3429a7d4cac76a65a2` |
| `water_delivery_price.h5` | 544,642 | `4229a5ed0bb740d351efdae9344f6d5b3d957c694c64d503676fe524f3437d7e` |

Can it be shared? No. These are team input data and are not committed. Run
`python copy_LUTO_2010_livestock_inputs.py /path/to/LUTO2/input`, which checks every sha256.

When this repository builds the 2020-21 livestock economics, the grass-finished baseline will move to those layers.
