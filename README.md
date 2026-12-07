# LUTO 2.0 input data (2020-21 base year)

The input data of **LUTO 2.0** on the **2020-21 base year**, self-contained: every input LUTO reads can be rebuilt
from the scripts in this repository, starting from the raw data as published. It replaces the 2010-base input data
master, which stays as it is.

## Contents

- [Quick start](#quick-start)
- [How to contribute: the rules of the script design](#how-to-contribute-the-rules-of-the-script-design)
- [Repository layout](#repository-layout)
- [Build status](#build-status)
- [The base grid: two stages](#the-base-grid-two-stages)
- [The format of every input](#the-format-of-every-input)
- [Files in `PROCESSED/`](#files-in-processed)
- [The inputs, layer by layer](#the-inputs-layer-by-layer)
  - [How to read it](#how-to-read-it)
  - [Layer 0. The grid](#layer-0-the-grid)
  - [Layer 1. Zones and regions](#layer-1-zones-and-regions)
  - [Layer 2. The 2020-21 land use](#layer-2-the-2020-21-land-use)
  - [Layer 3. Biophysical layers](#layer-3-biophysical-layers)
  - [Layer 4. Built on the base-year map](#layer-4-built-on-the-base-year-map)
  - [Layer 5. Tables that are not spatial](#layer-5-tables-that-are-not-spatial)
- [What this tells us, and the walking order](#what-this-tells-us-and-the-walking-order)
- [License](#license)

---

## Quick start

```bash
# 1. The environment (conda env luto_input_2026, the library versions the scripts ran with)
conda env create -f environment.yml
conda activate luto_input_2026

# 2. Download the raw data (run from RAW/)
cd RAW
python Base_1_NLUM_2010-2011.py
python Base_2_NLUM_2020-2021.py
python Zone_download_all.py
python Landuse_1_AussieGRASS_pasture_growth.py
cd ..

# 3. Build the LUTO inputs, in order (run from the repository root; outputs go to PROCESSED/)
python script_BASE_NLUM_MASK_and_Area.py
python script_REGION_zones.py
python script_LUMAP_1_pasture_productivity.py
```

> [!NOTE]
> Raw data and the `.nc` / `.tif` outputs are not in the repository (see `.gitignore`): the download scripts fetch the
> raw data, and the build scripts rebuild the outputs. The `.png` previews in `PROCESSED/` are committed so the
> results can be looked at on GitHub. Sources that are not public (e.g. the CSIRO livestock map) have a `README.md`
> in their `RAW/` folder saying where they came from, but no data.

---

## How to contribute: the rules of the script design

Read this before adding anything. These rules keep every input traceable from the raw download to the file LUTO reads.

### Rule 1. Work in your own folder, never in the existing scripts

Do **not** modify the existing scripts (`script_*.py`, `RAW/*.py`) or their outputs. Create a new folder at the top of
the project named after yourself, `<Name>_build/`, and put all your work in it. If you think an existing script is
wrong, open an issue instead of editing it.

### Rule 2. Use the same layout as the project: `RAW/` and `PROCESSED/`

```
<Name>_build/
├── README.md                         which LUTO layer(s) you supply (rule 4)
├── RAW/
│   ├── <Dataset_A>/
│   │   ├── download_<Dataset_A>.py   the download, and ONLY the download
│   │   ├── README.md                 the source URL(s), licence, and (for hand-copied data) its provenance
│   │   └── <the files as published>  not committed to git (see .gitignore)
│   └── <Dataset_B>/
│       └── ...
└── PROCESSED/
    ├── <Dataset_A>/                  same name as its RAW folder
    │   ├── process_<Dataset_A>.py
    │   └── <outputs>
    └── <Dataset_B>/
        └── ...
```

**`RAW/`: one folder per dataset.** Each folder holds the original download URL(s) and **only the download step**:
no cleaning, reprojecting, clipping or renaming of content. The files stay exactly as published.

- **Preferred:** a standard request script (e.g. Python `requests` / `urllib`) that anyone can rerun to get the same
  files, with the source page and the direct file URLs written in it.
- **If the data cannot be downloaded** (copied by hand from a drive, or sent to you by someone), the folder's
  `README.md` must record:

  | Field | What to write |
  |---|---|
  | **Who sent it** | name, organisation |
  | **Who received it** | name |
  | **When it was received** | date |
  | **The corresponding email** | subject and date, or the email saved as a file next to the data |
  | **Last-modified date** | of each file (and preferably its size and sha256) |
  | **Can it be shared?** | the licence; if it may not be shared publicly, say so clearly |

  Example: [`RAW/Landuse_3_CSIRO_livestock_map_20210910/README.md`](RAW/Landuse_3_CSIRO_livestock_map_20210910/README.md).

Raw data files are **never committed** to this public repository (`.gitignore` keeps only `*.py` and `*.md` under
any `RAW/`); the scripts and notes are enough to get them again.

### Rule 3. `PROCESSED/`: one folder per RAW dataset

Each `PROCESSED/<Dataset>/` matches a `RAW/<Dataset>/` folder and holds the script that turns that raw data into a
LUTO input, plus its outputs.

**Spatial data.** The script must show three clear steps:

1. **Geospatial formatting:** reproject / resample onto the LUTO grid (CRS, transform and cells read from
   `PROCESSED/base_1_NLUM_2010-2011.*`; see [The format of every input](#the-format-of-every-input)).
2. **Missing values filling:** cells the source does not cover (coast, lakes, gaps) are filled, with the method and
   the reason written down (e.g. nearest valid pixel rather than 0, and why).
3. **NaN value resolving:** no NaN left on any cell of the LUTO mask; `assert` it at the end of the script.

**Tabular data.** We prefer the **long format**: one row per observation, one column per variable, e.g.
`region, year, commodity, value, unit`.

**Outputs we would like to see:**

| Data | Output | Why |
|---|---|---|
| Spatial | GeoTIFF (`.tif`) | opens in a GIS app (QGIS / ArcGIS) |
| Spatial | NetCDF (`.nc`) in LUTO's 1D `cell` format | feeds LUTO directly |
| Spatial | PNG (`.png`) map | quick visual check |
| Tabular | long-format CSV (`.csv`) | feeds LUTO, easy to filter and join |
| Tabular | plot (`.png`) | explains the data (e.g. the series by year and region) |

`.nc` and `.tif` outputs are not committed (the scripts rebuild them); `.png`, `.csv`, scripts and READMEs are.

### Rule 4. Say which LUTO layer you supply: `<Name>_build/README.md`

Your folder must have a `README.md` (`<Name>_build/README.md`) listing each dataset you processed and **which layer
of LUTO's inputs it supplies** (the layers in [The inputs, layer by layer](#the-inputs-layer-by-layer)), and the LUTO
input file it would replace or add, if known. For example:

| Your dataset | Goes under |
|---|---|
| a biodiversity importance map | **Layer 3. Biophysical layers** |
| a GHG target series, a demand projection table | **Layer 5. Tables that are not spatial** |

Also give: the source and release used, what the processing does, how missing values were resolved, and anything
still open.

---

## Repository layout

```
README.md                    this file
LICENSE                      MIT (the scripts and docs; each dataset keeps its publisher's licence)
environment.yml              the libraries the scripts use, at the versions they ran with (conda env luto_input_2026)
script_<layer>_<what>.py     the build scripts, by layer (BASE, REGION, LUMAP, ...; numbered within a layer),
                             run from this folder in order: raw data -> LUTO format
RAW/
├── <Name>.py                downloads (or copies) its source into RAW/<Name>/, run from RAW/
├── <Name>/                  the source as published, in its original format (not committed)
└── Zone_download_all.py     one script for all the zone sources, a plain section per zone, into RAW/Zone_<n>_<name>/
PROCESSED/
└── <layer>_<n>_<what>.nc    the LUTO-format inputs (and .tif / .png for single layers)
```

**Rules for the core scripts**

- Every script is standalone: relative paths from where it is run, nothing specific to one machine or to WSL.
- One RAW folder per source dataset (one per region for the zones).
- A build script writes only to `PROCESSED/`.
- The most recent release of every dataset, **unless the year matters** (demand, yield, economics, land use,
  livestock, water use, prices: then the 2020-21 release).

---

## Build status

| Layer | What | Items | Status |
|---|---|---|---|
| 0 | The grid | 1 | ✅ built (`script_BASE_NLUM_MASK_and_Area.py`) |
| 1 | Zones and regions | 2-9 | ✅ built (`script_REGION_zones.py`); item 9 not built (probably dropped) |
| 2 | The 2020-21 land use | 10-12 | 🟡 item 10 built (`script_LUMAP_1_pasture_productivity.py`); 11, 12 to do |
| 3 | Biophysical layers | 13a, 14-24 | ⬜ to do |
| 4 | Built on the base-year map | 13, 18b, 25-39 | ⬜ to do |
| 5 | Tables that are not spatial | 40-48 | ⬜ to do |

---

## The base grid: two stages

*(decided 2026-12-02)* The master is built in two stages, so that the effect of every new input on LUTO can be
measured on its own.

**Stage 1 (now): every 2020-21 input on LUTO's 2010 grid and mask.**

- The grid and mask of ABARES *Land Use of Australia 2010-11* (`base_1_NLUM_2010-2011`: 0.01 degree, GDA94,
  6,956,407 cells, LUTO's cell numbering).
- Each input built here can replace its 2010 version in LUTO's `input/` on its own, so LUTO can be run with 2010 and
  2020-21 inputs mixed, one swap at a time. Only the biophysical inputs are switched; the runs keep LUTO's 2010
  regions, which only aggregate the results, and the 2020-21 regions replace them at the end.
- Every layer can be checked cell by cell against LUTO's 2010 file and the draft 2020-21 build's layer (both on
  this grid).

**Stage 2 (last): the 2020-21 map's own grid and projection.**

- Once every input is 2020-21: the 1 km grid of ABARES *Land Use of Australia 2020-21* (NLUM v7.1, 250 m, EPSG:3577
  GDA94 Australian Albers): its transform with the cell size x 4, each cell a block of 4 x 4 pixels, 100 ha
  (equal-area), 7,720,099 cells with land use.
- A new `script_BASE` (drafted in the project, `Move_base_to_2020/script/stage2/`, tested 2026-12-02) and a rerun of
  every build script: they read the grid (CRS, transform, cells) from the `base_*` files, so none is rewritten. Its
  effect on LUTO is then measured as one change.

**Valid fraction.** Each cell also has a valid fraction (`base_4_valid_fraction`): the share of its 250 m pixels of
2020-21 that lie in the LUTO study area (`base_3_LUMASK`: the cells with any). Stage 1: the 14 to 20 pixels whose
centre is in the 0.01 degree cell; stage 2: pixels / 16.

- The upper bound of land use in a cell = **valid fraction x real area**.
- The 2020-21 land-use map is fractional by the same count (land uses x cell, adding up to the valid fraction).
- The changes this brings to LUTO's side are listed in the project (`Move_base_to_2020/doc/base_change_luto.md`).

**Stage 1 grid**

| Property | Value |
|---|---|
| CRS | EPSG:4283 (GDA94 geographic) |
| Size | 4071 columns x 3364 rows, 0.01 degree (about 1 km) |
| Transform | `Affine(0.01, 0, 112.925, 0, -0.01, -10.015)` |
| Cells | 6,956,407; cell n is the n-th mask cell read row by row (`np.nonzero(mask)`), LUTO's numbering |

---

## The format of every input

- **Every input is a `.nc`** in LUTO's 1D form:
  - its data on dimension `cell` (the 6,956,407 cells, row by row);
  - coordinates `cell`, `x` and `y`: the cell centre in the grid's CRS (degrees GDA94 in stage 1, metres EPSG:3577
    in stage 2; decided 2026-12-02, were `lon`, `lat`);
  - the grid in its attributes: `crs`, `transform` (the 2D grid's affine, 6 numbers) and `shape` (rows, columns);
  - a layer with more dimensions (e.g. land use x cell) keeps `cell` as its **last** dimension.
- **Data types:** `float32` for every continuous value (not rounded); integers only for discrete data (masks, zone
  codes, land-use maps).
- **An input that is a single layer** (one value per cell) also gets a `.tif` (the 2D GeoTIFF on the grid) and a
  `.png` (the layer drawn as a map, with `xarray`'s `.plot`).

---

## Files in `PROCESSED/`

**Layer 0, built by `script_BASE_NLUM_MASK_and_Area.py`**

| File | What |
|---|---|
| `base_1_NLUM_2010-2011.tif` | the mask (stage 1: LUTO's 2010 mask), 2D GeoTIFF: uint8, 1 = LUTO cell, 0 = nodata (sea, outside the map) |
| `base_1_NLUM_2010-2011.nc` | the mask in LUTO's 1D form: dimension `cell` (6,956,407, row-by-row order); `row`, `col` = the cell's place in the GeoTIFF; `x`, `y` = its centre; attributes `crs`, `transform`, `shape` to rebuild the 2D grid |
| `base_1_NLUM_2010-2011.png` | the mask drawn as a map, to look at |
| `base_2_real_area_ha.tif` | the area of every cell in hectares, 2D GeoTIFF (float32, 0 = nodata); the exact area of a 0.01 degree cell on the GRS80 ellipsoid, 89.64 to 121.26 ha, 768.84 Mha in all |
| `base_2_real_area_ha.nc` | the same areas in LUTO's 1D form: `area_ha` (ha) over `cell`, with `x`, `y` and the grid attributes |
| `base_2_real_area_ha.png` | the areas drawn as a map |
| `base_3_LUMASK.*` | the LUTO study area: uint8 `lumask` over `cell`, 1 = the cell holds a 2020-21 study-area pixel (valid fraction > 0), 0 = not; 4,867,971 cells (LUTO 2010: 4,218,733) |
| `base_4_valid_fraction.*` | the share of the cell's 250 m pixels of 2020-21 in the LUTO study area (float32, in [0, 1]; 0 = nodata off the mask in the `.tif`); 4,196,910 cells at 1, 671,061 between, 2,088,436 at 0; the upper bound of land use in a cell = valid fraction x real area |

**Layer 1, built by `script_REGION_zones.py`**

| File | What |
|---|---|
| `zone_1_state_2021.*` | state / territory code (ABS ASGS 2021, 1 to 9) |
| `zone_2_SA2_2021.*` | SA2 code (ASGS 2021); lookup with SA3, SA4, state codes |
| `zone_3_NRM_2023.*` | NRM region code (DCCEEW 2023: LUTO's codes, with 4010 split into 4011 / 4012) |
| `zone_4_IBRA7.1_regions.*`, `zone_5_IBRA7.1_subregions.*` | IBRA 7.1 region / subregion letter code per cell in the `.nc` ('ARP', 'ARP01'); the `.tif` holds numbers 1 to n in code order (`tif_number` in the lookup) |
| `zone_6_drainage_divisions.*`, `zone_7_river_regions.*` | Geofabric V3.3 drainage division (13) / river region (219), coded by BoM's `HydroID` |
| `zone_8_ABARES_AAGIS_regions.*` | ABARES farm survey (AAGIS) region code |
| `zone_9_LGA_2025.*` | Local Government Area code (ABS 2025) |
| `zone_10_irrigation_areas.*` | 1 inside an Australian Irrigation Area (v1A), 2 outside |

Each `zone_*` file comes as:

- `.nc`: `zone` over `cell`, and a lookup over `region` (`name`, other attributes, `n_cells`; regions with no cell
  left out);
- `.tif`: the codes, 0 = nodata;
- `.png`: the map.

Rule: a cell takes the zone holding its centre; a land cell left without one takes the nearest zone.

**Layer 2, built by `script_LUMAP_1_pasture_productivity.py`**

| File | What |
|---|---|
| `landuse_1_pasture_kg_dm_ha.*` | pasture productivity, kg dry matter / ha / year (float32): the mean AussieGRASS total pasture growth FY2016-FY2025, bilinear at each cell centre over the valid pixels; 43,988 cells with no valid pixel around them (salt-lake shores, coast) take the nearest valid pixel; `.nc` over `cell`, `.tif`, `.png` |

---

## The inputs, layer by layer

### How to read it

- **Layers.** Each layer needs only the layers above it. Inside a layer the items are independent and can be walked
  in any order. A build script is named by its layer (`script_<layer>_<what>.py`, numbered within a layer when it has
  several, e.g. `script_LUMAP_1_pasture_productivity.py`); the numbers below are proposals.
- **Per item:** the raw data (where it comes from), what the build does, what it needs from earlier layers, the
  `input/` files LUTO reads it as, and where the method exists today ("Method from"):

  | Code | Meaning |
  |---|---|
  | **N** | one of the draft 2020-21 build's scripts |
  | **O** | the 2010 master's script |
  | **D** | `luto/dataprep.py` (a copy or a reshape of an old-master file) |

- **Base-year dependent** items describe the 2020-21 state (land use, economics, base-year water use); the others are
  biophysical, policy or projection data that do not depend on the base year but still have to come from raw data for
  the master to be self-contained.
- **Grid.** Stage 1: the grid and mask are LUTO's 2010 ones (above); every spatial item is processed onto them.
  Stage 2 moves to the 2020-21 map's 1 km grid (EPSG:3577).
- **Compared with 2010.** For every built item: the source and release the 2010 build used and the file LUTO reads
  today, against this master's item, with the main differences measured when the item is built and checked
  (`check_<script>.py`; "agree" = cells with the same code or name, out of 6,956,407; stage 2 can only pair each cell
  with the 2010 cell under its centre). For items not built yet, this is recorded when they are built.
- **Notes** under each layer keep its issues, assumptions and decisions (open / decided / assumed), kept current as
  the layer is built.

**Rules for every item** *(decided 2026-12-01)*

- **Releases:** the most recent release of every dataset, unless the year matters (demand, yield, economics, land
  use, livestock, water use, prices: then the 2020-21 release).
- **Standalone scripts:** relative paths from where they run, nothing specific to a machine or WSL; a source that
  cannot be downloaded is copied by hand and recorded in the download script's docstring.
- **DCCEEW data** comes from its Find Environmental Data hub (data.gov.au's old dataset pages and API answer 404).
- **Data types:** float32 for continuous values, not rounded; integers only for discrete data (masks, zone codes,
  land-use maps).
- **Valid on every cell:** the script that first brings a dataset onto the grid resolves its missing values (and says
  why, e.g. nearest rather than 0) and asserts that every cell of the script_BASE mask has a valid value, so no later
  script meets a NaN from it.

---

### Layer 0. The grid

✅ **Built** (stage 1) by `script_BASE_NLUM_MASK_and_Area.py`.

#### Item 1. Mask, cell area, valid fraction, study area (LUMASK)

| | |
|---|---|
| **Raw** | Stage 1: ABARES Land Use of Australia 2010-11, geographic ESRI grid (public zip) for the grid and mask; ABARES Land Use of Australia 2020-21 (NLUM v7.1, ALUM v8, 250 m, EPSG:3577; public zip) for the valid fraction and the study area |
| **Build** | trim the empty border; mask; exact cell area on GRS80 per row; every 2020-21 pixel to the cell holding its centre (EPSG:3577 -> 4283, same datum; the draft build's pixel -> cell rule); study area = the 2010 build's rule by ALUM v8 class (out: nature conservation, managed resource protection with traditional Indigenous uses, defence, production native forest, plantation forestry, intensive uses, water); valid fraction = study-area pixels / all pixels of the cell; LUMASK = valid fraction > 0 |
| **Valid on every cell** | mask: valid pixel = not the source's nodata (-32768), by construction; area > 0, valid fraction in [0, 1] and LUMASK = valid fraction > 0 on every cell (`assert` in `script_BASE`) |
| **LUTO reads** | `NLUM_2010-11_mask.tif`, `real_area.nc`; LUMASK is derived today from `lumap.nc` (`lumap != -1`); no valid fraction yet (`base_change_luto.md`) |

<details>
<summary><b>Compared with the 2010 build</b></summary>

- **2010 source:** ABARES Land Use of Australia 2010-11 v5 (released 4 Jul 2016), internal copy ->
  `NLUM_2010-11_mask.tif`; cell area from each cell as a polygon in Albers (EPSG:3577) -> `real_area.nc`; study
  area = `lumap != -1` (old script 2: NLUM 2010-11 COMMODITIES -1 and plantation forestry out), whole cells.
- **Mask:** no difference (the same release, the same 6,956,407 cells and transform).
- **Area:** 98.4 % of cells bit-identical, the rest one float32 step apart (max 7.6e-6 ha).
- **Study area:** 4,867,971 cells, 508.48 Mha (valid fraction x area), against LUTO 2010's 4,218,733 cells,
  465.08 Mha: 85.12 % of cells agree (4,025,767 in both, 842,204 only 2020-21 with 78.88 Mha, 192,966 only 2010),
  most likely residual native cover, in whole here, mostly out in 2010 (not broken down by class yet).
- **Valid fraction:** 4,196,910 cells at 1, 671,061 between, 2,088,436 at 0.

</details>

**Notes**

- **Two stages (decided 2026-12-02):** stage 1 builds every 2020-21 input on LUTO's 2010 grid and mask, so each
  biophysical input can replace its 2010 version in LUTO's `input/` on its own (runs with 2010 and 2020-21 inputs
  mixed; the region layers stay LUTO's 2010 ones in those runs, as they only aggregate the results, and the 2020-21
  regions of Layer 1 replace them at the end) and every layer be checked cell by cell; stage 2, last, moves to the
  1 km grid of the 2020-21 map (EPSG:3577, 4 x 4 pixels of 250 m per cell, 100 ha, 7,720,099 cells) as one change:
  a new `script_BASE` (drafted and tested 2026-12-02, `Move_base_to_2020/script/stage2/`) and a rerun of every build
  script, which read the grid from the `base_*` files.
- **Transform (decided 2026-12-01):** the source header carries float noise (top edge -9.995000000000005): the
  transform is rounded to whole thousandths of a degree, giving the old hand-written transform; the empty border is
  trimmed.
- **Study area (LUMASK) and valid fraction (decided 2026-12-02):** the study area is the 2010 build's rule applied by
  ALUM v8 class (out: 1.1 nature conservation, 1.2 managed resource protection incl. 1.2.5 traditional Indigenous
  uses, 1.3.1 defence, 2.2 production native forests, 3.1 / 4.1 plantation forestry, 5 intensive uses, 6 water; in:
  everything else). The 2010 build kept part of 1.3.3 residual native cover by a per-pixel COMMODITIES attribute that
  the 2020-21 map does not have: here it is in whole. `base_3_LUMASK` = cells with at least one study-area pixel;
  `base_4_valid_fraction` = study-area pixels / all pixels of the cell (so water and towns are not counted). Use: the
  upper bound of agricultural and non-agricultural land use in a cell = valid fraction x real area (later, in LUTO).
  The 2020-21 land-use map (item 11) will be fractional by the same count: land uses x cell, adding up to the valid
  fraction.
- **Cell area** is computed exactly per row on the GRS80 ellipsoid, not from polygons in Albers: 98.4 % of cells
  bit-identical to `real_area.nc`, the rest one float32 step apart.

---

### Layer 1. Zones and regions

✅ **Built** by `script_REGION_zones.py` -> `PROCESSED/zone_1` to `zone_10`. Needs the grid only.

Each zone layer is a polygon set burnt onto the grid (cell = zone at its centre, gaps filled from the nearest zone).
Every cell has a region in every layer. A region of the source with no cell is left out of the layer's lookup and
listed in its `.nc` over `left_out` (`left_out_code`, `left_out_name`, `left_out_reason`), for one of three reasons:

- **merged:** Other Territories, removed on purpose; its cells take the nearest region;
- **off the grid:** no LUTO cell touches it;
- **smaller than a cell:** it touches cells but holds none of their centres; those cells take the region holding
  their centre.

**Summary**

| # | Item | Output (`PROCESSED/`) | Code per cell | Regions with cells | Cells filled from the nearest zone | LUTO reads |
|---|---|---|---|---|---|---|
| 2 | State | `zone_1_state_2021` | ABS state code 1 to 8 | 8 | 3,401 | `region_state.nc` (+ `REGION_STATE_r`) |
| 3 | SA2 | `zone_2_SA2_2021` | ABS SA2 code | 2,436 of 2,454 | 3,401 | (used by every SA2-based build) |
| 4 | NRM regions | `zone_3_NRM_2023` | `NRM_ID` | 57 of 64 | 0 | `region_nrm.nc` |
| 5 | IBRA 7.1 regions, subregions | `zone_4_IBRA7.1_regions`, `zone_5_IBRA7.1_subregions` | IBRA letters | 85 of 89; 410 of 419 | 2,874 | `bio_GBF3_IBRA_Regions.nc`, `bio_GBF3_IBRA_SubRegions.nc` |
| 6 | Drainage divisions, river regions | `zone_6_drainage_divisions`, `zone_7_river_regions` | BoM `HydroID` | 13; 219 | 6,184 | ids in `water_region_draindiv.nc`, `water_region_rivreg.nc` |
| 7 | Regional adoption zones: AAGIS, LGA | `zone_8_ABARES_AAGIS_regions`, `zone_9_LGA_2025` | AAGIS code; ABS LGA code | 32; 544 of 548 | 3,268; 3,401 | `regional_adoption_zones.nc` |
| 8 | Irrigation areas | `zone_10_irrigation_areas` | 1 inside, 2 outside | 2 | none (presence / absence) | (used by eligibility, item 13) |
| 9 | Water stress (Aqueduct 3.0, NWC catchments) | not built | | | | not read by LUTO |

Every built layer asserts in `script_REGION` that every mask cell has a zone. Details per item:

<details>
<summary><b>Item 2. State</b></summary>

| | |
|---|---|
| **Raw** | ABS ASGS Ed. 3 (2021) states |
| **Left out (no cell)** | 1: Other Territories, **merged**: Jervis Bay's 64 cells (63 by centre + 1 filled) go to New South Wales |
| **Missing values** | centre rule, then the nearest zone for cells left without one: 3,401 cells (coast); Other Territories removed before the burn, its cells take the nearest state (NSW) |
| **Method from** | O script 1 (ASGS 2011) |
| **2010 source** | ABS ASGS 2011 states (July 2011) -> `STE_CODE11` |
| **Difference from 2010** | 99.995 % of cells agree: 250 cells move with the 2021 borders (216 NT -> Qld along 138 deg E); Jervis Bay's 64 cells, Other Territories (9) in LUTO, merged into NSW on purpose |

</details>

<details>
<summary><b>Item 3. SA2</b></summary>

| | |
|---|---|
| **Raw** | ABS ASGS Ed. 3 SA2 2021 |
| **Left out (no cell)** | 18: Jervis Bay, **merged** (its cells go to Huskisson - Vincentia 38, St Georges Basin - Erowal Bay 18, Sussex Inlet - Berrara 4, Callala Bay - Currarong 3); **off the grid**: Lord Howe Island, Christmas Island, Cocos (Keeling) Islands, Norfolk Island; **smaller than a cell** (each touches 3 to 10 cells): Chippendale, Sydney (South) - Haymarket, South Coogee, Wiley Park, Rhodes, Parramatta - North, Lilli Pilli - Port Hacking - Dolans Bay, Flemington, Southbank (West) - South Wharf, Richmond - North, Wulagi, Throsby, Braddon |
| **Missing values** | as the state: 3,401 cells from the nearest SA2; Jervis Bay's cells take the nearest NSW SA2s |
| **Method from** | N `nlum_map.py` (`sa2_2021_cells.npy`), O script 1 (SA2 2011) |
| **2010 source** | no SA2: ABS ASGC Statistical Local Area, July 2011 release (internal copy `sla_2010_aus`, labelled 2010) -> `SLA_5DIGIT` in `regional_adoption_zones.nc` |
| **Difference from 2010** | a different unit (the SA2 replaced the SLA from July 2011): not compared cell by cell. Against the draft build's SA2 2021 map: equal but Jervis Bay's 64 cells |

</details>

<details>
<summary><b>Item 4. NRM regions</b></summary>

| | |
|---|---|
| **Raw** | DCCEEW NRM Regions 2023 |
| **Left out (no cell)** | 7, **off the grid**: North Coast - Lord Howe Island, South NRM Region - Macquarie Islands, Ashmore and Cartier Islands, Christmas Island, Cocos Keeling Islands, Heard and McDonald Islands, Marine NRM |
| **Missing values** | no cell needed the fill (the NRM polygons include coastal waters) |
| **Method from** | O script 1 |
| **2010 source** | DCCEEW Natural Resource Management Regions (FED item 265f1709..., (c) 2022; internal copy `nrm_2025_aus`, downloaded 2025-09-01; 63 regions) -> `region_nrm.nc` (56 with cells) |
| **Difference from 2010** | 99.916 % agree: 4010 Adelaide and Mount Lofty Ranges split into 4011 Green Adelaide (1,275 cells) and 4012 Hills and Fleurieu (4,575); 22 border cells; 57 codes with cells. LUTO's NRM targets name 4010 (layer 4) |

</details>

<details>
<summary><b>Item 5. IBRA 7.1 regions and subregions</b></summary>

| | |
|---|---|
| **Raw** | IBRA 7.1 (DCCEEW, 2024) |
| **Code per cell** | IBRA letters ('ARC', 'ARC01'; numbers only in the `.tif`) |
| **Left out (no cell)** | regions 4, **off the grid**: Coral Sea, Indian Tropical Islands, Pacific Subtropical Islands, Subantarctic Islands; subregions 9, **off the grid**: Coral Sea, Christmas Island, Cocos Islands, Timor Sea Coral Islands, Lord Howe Island, Norfolk Island, Heard and McDonald Islands, Macquarie Island, Southern Great Barrier Reef |
| **Missing values** | 2,874 cells from the nearest region / subregion |
| **Method from** | O script 1 |
| **2010 source** | DCCEEW IBRA 7.0 (2012), internal copy `ibra7_2019_aus` -> one-hot `bio_GBF3_IBRA_Regions.nc` (85 regions), `bio_GBF3_IBRA_SubRegions.nc` |
| **Difference from 2010** | regions: 99.993 % agree by name (457 cells, 7.1's boundary updates), every name LUTO uses kept; codes now IBRA letters per cell, not one-hot. Subregions not compared (not read by LUTO) |

</details>

<details>
<summary><b>Item 6. Water regions: drainage divisions, river regions</b></summary>

| | |
|---|---|
| **Raw** | BoM Geofabric V3.3, HR Regions |
| **Left out (no cell)** | none |
| **Missing values** | 6,184 cells from the nearest division / river region |
| **Method from** | O script 1 |
| **2010 source** | BoM Geofabric HR Regions V3.2 (National V3.2.1, 17 Dec 2020) -> `water_region_draindiv.nc` (13, ids 1..13), `water_region_rivreg.nc` (218, ids by sorted name) |
| **Difference from 2010** | divisions: 100 % agree by name. River regions: 99.964 % by name; V3.3 adds JACKY JACKY CREEK (2,489 cells from JARDINE RIVER). Codes now BoM `HydroID`, LUTO's ids not kept: join by `HydroID` or name |

</details>

<details>
<summary><b>Item 7. Regional adoption zones: ABARES regions, LGA (with NRM, IBRA, SA2 above)</b></summary>

| | |
|---|---|
| **Raw** | ABARES AAGIS regions (on ASGS 2016), ABS LGA 2025 |
| **Left out (no cell)** | AAGIS none; LGA 4: Unincorp. Other Territories, **merged** (its cells go to Shoalhaven); **off the grid**: Christmas Island, Cocos (Keeling) Islands, Darwin Waterfront Precinct (outside the NLUM land mask) |
| **Missing values** | AAGIS 3,268, LGA 3,401 cells from the nearest zone (LGA: Other Territories' cells take Shoalhaven) |
| **Method from** | O script 1 |
| **2010 source** | ABARES regions, internal copy `abare_2018_aus` -> `ABARES_AAGIS`; ABS LGA, July 2011 release (internal copy `lga_2010_aus`, labelled 2010) -> `LGA_CODE` (both in `regional_adoption_zones.nc`) |
| **Difference from 2010** | AAGIS: 97.451 % agree (ABARES redrew the regions; old codes 199 and 799 gone). LGA: codes renumbered between editions, not compared cell by cell |

</details>

<details>
<summary><b>Item 8. Irrigation areas</b></summary>

| | |
|---|---|
| **Raw** | ABARES / NLWRA Australian Irrigation Areas v1A (data.gov.au) |
| **Left out (no cell)** | none (presence / absence) |
| **Missing values** | presence / absence, no fill: every cell is 1 (inside) or 2 (outside) |
| **Method from** | O script 1, N `eligibility.py` |
| **2010 source** | ABARES / NLWRA AIA v1A, internal copy `irrv1ac.shp` (read by the eligibility build, not by LUTO) |
| **Difference from 2010** | the same release (the only national one); not compared |

</details>

<details>
<summary><b>Item 9. Water stress (Aqueduct 3.0, NWC catchments): not built</b></summary>

| | |
|---|---|
| **Raw** | WRI Aqueduct 3.0; NWC |
| **Method from** | O script 1 (probably drop) |
| **2010 source** | WRI Aqueduct 3.0; NWC water-stressed catchments (in `cell_zones_df`, not read by LUTO) |

</details>

**Notes**

- **Releases (decided 2026-12-01):** the latest of each: ASGS Edition 3 (2021) states and SA2, NRM 2023, IBRA 7.1
  (2024), Geofabric V3.3 (Dec 2022: V3.2 corrected, not 2022 data; V3.2 is no longer published), LGA 2025, the AAGIS
  regions on ASGS 2016, AIA v1A (the only national release). Downloads: `RAW/Zone_download_all.py`, reruns
  byte-identical.
- **Projections:** DCCEEW's hub exports NRM and IBRA in Web Mercator (EPSG:3857), LGA 2025 is GDA2020: every layer is
  reprojected to the grid's GDA94 before the burn.
- **Burn rule (decided 2026-12-01):** a cell takes the zone holding its centre; a cell left without one takes the
  nearest zone (distance in grid pixels, as in 2010). The fill only gives a code to a cell without one, never changes
  a burnt cell. Cells filled: 3,401 (0.049 %) in the ABS layers, 2,874 in IBRA, 6,184 in Geofabric, 3,268 in AAGIS,
  0 in NRM. The irrigation areas are presence / absence, no fill.
- **Every cell has a region, and no input carries "Other Territories" (decided 2026-12-01).** Other Territories
  (state 9; on the grid only Jervis Bay) is removed from the state, SA2 and LGA layers before the burn, so its cells
  take the nearest region (where they go: the items above). LUTO's special case for Other Territories (`data.py`:
  dropped from the renewable states, sold at NSW electricity prices) has nothing to act on with these layers.
- **Codes are the publisher's ids (decided 2026-12-01):** ABS codes, `NRM_ID`, the AAGIS code, BoM's `HydroID` for
  the water regions (BoM's `DivNumber` and `RivRegNum`, which restarts in each division, kept in the lookups). LUTO's
  water ids (1..13, 1..218 by sorted name) are not kept: join water data by `HydroID` or name, never by the old ids
  (V3.3's new JACKY JACKY CREEK would shift 124 of them). IBRA's only id is letters: the `.nc` holds the letters, and
  only the burn and the `.tif` use numbers 1 to n in code order (`tif_number` in the lookup).
- **Checked against the draft build's SA2 map and for nesting (2026-12-01):** our SA2 layer equals the draft build's
  `sa2_2021_cells.npy` (`nlum_map.py`, the same burn rule) on every cell but Jervis Bay's 64 (merged here). Every
  cell's SA2 and LGA state code equals the state layer (0 cells differ), so layer 2 needs no state-tie fix: the draft
  build's `fix_state_ties` exists only because it checks SA2 2021 against LUTO's 2011 states (250 border cells).
- **SA2 for SLA (decided 2026-12-01):** the SLA of the old ASGC was replaced by the SA2 in ASGS 2011 (checked against
  ABS); LUTO's reader of `SLA_5DIGIT` (`regional_adoption_zones.nc`) will change. ASGS 2021's 'Z' (Outside Australia)
  has no geometry and is dropped.
- **NRM 4010 (to do in layer 4):** NRM 2023 splits 4010 Adelaide and Mount Lofty Ranges into 4011 Green Adelaide and
  4012 Hills and Fleurieu, and renames 4080 Limestone Coast; LUTO's NRM targets name 4010: re-split when the targets
  are rebuilt (item 35).
- **Open:** keep the regional adoption zone set, or drop it until `REGIONAL_ADOPTION_CONSTRAINTS` is used again
  (built for now).
- **Assumed (to confirm):** the AIA v1A file has no projection and is read as GDA94 degrees, as the 2010 build did;
  the AAGIS file on ASGS 2016 is the region set in use for the 2020-21 farm surveys.

---

### Layer 2. The 2020-21 land use

🟡 **In progress.** Needs layers 0 and 1.

| # | Item | Status | LUTO reads | Method from |
|---|---|---|---|---|
| 10 | Pasture productivity | ✅ built (`script_LUMAP_1_pasture_productivity.py`) | `pasture_kg_dm_ha.nc` | N `pasture_productivity.py` |
| 11 | Land-use classes per cell, 2010-11 / 2015-16 / 2020-21 | ⬜ to do | (intermediate) | N `nlum_map.py` |
| 12 | Base-year land-use and land-management maps, livestock typing, stocking calibration | ⬜ to do | `lumap.nc`, `lmmap.nc`, `lvstk_k.nc`, `livestock_dse_ratings.csv`, stubble rate | N `livestock_map.py` |

#### Item 10. Pasture productivity

The pasture input of the 2020-21 livestock map (biophysical, kept here because item 12 needs it and its year matters;
decided 2026-12-01).

| | |
|---|---|
| **Raw** | Qld LongPaddock AussieGRASS total pasture growth, FY2016 to FY2025 (10 grids) |
| **Build** | `script_LUMAP_1`: the ten annual grids (FY2016-FY2025) read as float64 and averaged per pixel; bilinear at each LUTO cell centre over the valid pixels around it (weights of invalid pixels dropped, the rest rescaled); written in float32, not rounded (`PROCESSED/landuse_1_pasture_kg_dm_ha`) |
| **Valid on every cell** | invalid pixel = lake (-2) in any year or no growth (0) in every year: 293,284 of 571,200 (mostly sea). 43,988 cells have no valid pixel around them (salt-lake shores 42,544, coast 1,444): **filled from the nearest valid pixel, not 0** (about 545 carry livestock: 0 would leave them no feed); equal distances go to the first pixel in row order. `assert`: all 6,956,407 mask cells finite and >= 0 |

<details>
<summary><b>Compared with the 2010 build</b></summary>

- **2010 source:** AussieGRASS mean pasture growth (public data), most likely 2005-2015 (11 years: the grid is named
  `avg_growth11`, and the same delivery holds `T_kgDMhayr_AussieGrass_avg_2005_2015_by_pixel.csv`), not downloaded
  from LongPaddock but taken from a 0.05 degree grid CSIRO's team delivered on 20 Jul 2021 (`avg_growth11.tif`; its
  max 17,107.5 kg = the 2010 layer's 17,108); bilinear + fillnodata (old script 2) -> `pasture_kg_dm_ha.nc`.
- **National:** 1,307 -> 1,252 kg DM/ha/yr area-weighted (-4.2 %).
- **By state:** Vic +6.4 %, NSW +1.7 %, Tas +0.5 %, ACT -0.9 %, Qld -3.2 %, SA -7.8 %, NT -10.3 %, WA -10.9 %.
- **Per cell:** correlation 0.987, ratio median 0.94 (5th to 95th percentile 0.56 to 1.27); cells at 0: 68 -> 0.
- **Against the draft build:** equal to its layer within 0.5 kg on every cell (its int16 rounding)
  (`check_script_LUMAP_1_pasture_productivity.py`).

</details>

#### Item 11. Land-use classes per cell, 2010-11 / 2015-16 / 2020-21

| | |
|---|---|
| **Raw** | ABARES NLUM v7.1 250 m (ALUM v8) and its agricultural probability surfaces |
| **Build** | 250 m pixels into cells; one-to-many crop classes split by probability. **Fractional (decided 2026-12-02):** land uses x cell, each the share of the cell's 250 m pixels in that land use (the count of `base_4_valid_fraction`, so a cell's shares add up to its valid fraction; LUTO side: `base_change_luto.md` 2); the draft build instead allots whole cells per SA2 so class areas hold |
| **2010 source** | NLUM 2010-11 classes with their `COMMODITIES` code (crops 5 to 25, grazing 1 to 3) (old script 1) |

#### Item 12. Base-year land-use and land-management maps, livestock typing, stocking calibration

| | |
|---|---|
| **The 2010 way** | livestock cells and types from CSIRO's PROFIT MAP livestock map, natural / modified from the NLUM 2010-11 primary class, stocking by CSIRO's SA2 `FEED_REQ` (record: `doc/L2_2010_livestock_method.md` in Move_base_to_2020) |
| **Raw** | ABS 7121.0 2020-21 head by SA2; NIR 2024 livestock activity table and enteric CH4 (ANGA API); items 10, 11 |
| **Build** | grazing cells typed beef / sheep / dairy; DSE ratings from enteric CH4 per head; k fitted to head counts per SA2 and type |
| **2010 source** | livestock cells and types from CSIRO's PROFIT MAP livestock map (`lmap`, 2021-09-10); natural / modified from the NLUM 2010-11 primary class; stocking by CSIRO's SA2 `FEED_REQ` (old script 2; record `doc/L2_2010_livestock_method.md`). Of 415 Mha NLUM grazing, 157 Mha stocked, 258 Mha unallocated |

<details>
<summary><b>Decided so far, and the draft build's map</b></summary>

- **Decided (2026-12-01):** keep CSIRO's livestock map (footprint and type; finer placement than public data allow),
  2020-21 herd fitted on it; the public rank and fill was tested and not adopted (136.7 Mha, 59 % of CSIRO's stocked
  area coincides; record: `L2_2010_livestock_method.md`).
- **The draft build's map:** livestock 156.9 -> 164.0 Mha (+4.5 %): 139.9 in both, 17.0 only 2010, 24.1 only
  2020-21; Unallocated - modified 11.8 -> 1.5, crops 29.3 -> 42.8.
- **Why so close:** natural grazing is anchored on the 2010 (CSIRO) footprint, modified grazing typed afresh; density
  by `k` per (SA2, type) = ABS head / safe capacity, in place of `FEED_REQ`.
- **Worked example** (100 natural grazing cells of 10 head each, herd 300): 2010 stocks the 30 best cells at
  capacity, 70 Unallocated; the draft build keeps the same 30 at `k` = 1.0; a herd of 600 gives `k` = 2.0 on the
  same 30 (cells added only above 3 x the national median `k`), where a new CSIRO fill would stock 60 cells.

</details>

**Open in this layer**

- The safe pasture utilisation rates (`safe_pur_natl` / `_modl`, constants from old script 2, read by item 12 and by
  LUTO).
- The stubble rate (a raw file of the draft build, no public source).
- The fractional base state from the 250 m map (`docs/FUTURES.md`, 20261130) would change item 11 itself.

---

### Layer 3. Biophysical layers

⬜ **To do.** Not tied to the base year; needs layers 0 and 1. The comparison with 2010 is recorded as each item is
built.

| # | Item | Raw | LUTO reads | Method from | Notes |
|---|---|---|---|---|---|
| 13a | Growing-season rainfall | SILO monthly rain 1961-2020 (public S3) / ANUCLIM | (eligibility) | N `eligibility.py` (SILO), O script 4 (ANUCLIM) | |
| 14 | NVIS pre-1750 and extant MVG / MVS | NVIS v7.0 rasters (DCCEEW) | `bio_GBF3_NVIS_MVG_sparse.nc`, `_MVS_sparse.nc` | O script 5_1 | needed by items 16 and 26 |
| 15 | Soil carbon (top 30 cm), riparian length, fire risk, natural-land carbon stock, planting establishment cost | SLGA SOC; RiverATLAS-derived riparian length; fire/drought risk table; Roxburgh M v2 (ERF); establishment-cost rasters | `soil_carbon_t_ha.nc`, `stream_length_m_cell.nc`, `fire_risk.nc`, `natural_land_t_co2_ha.nc`, `plantings_est_cost_ha.nc` | O script 4 | several raws have no recorded producer or URL; the FullCAM `ep_block_AGB_BGB.npy` script 4 reads is missing |
| 16 | Water yield: historical baselines and SSP projections 2010-2100 | WorldClim 2.1 CMIP6 (8 GCMs x 4 SSPs, processed in-house to 1 km); SLGA soil / regolith depth, AWC (TERN); item 14 (deep-rooted share) | `water_yield_baselines.nc`, `water_yield_ssp*_2010_2100_ml_ha.nc` | O script 6 | bug in old script 6: the baseline uses the leftover loop variable, so it equals the shallow-rooted yield; SLGA depth file missing |
| 17 | Carbon sequestration curves (EP, CP, HIR; block, belt, riparian) | FullCAM REST API runs, 2025 (in-house) | `tCO2_ha_*.nc` | O script 9 | HIR `.npy` files missing from the referenced folder |
| 18 | Climate impact on yield (GAEZ) | a collaborator's SA2 table, 20 Aug 2021 (not public) | `climate_change_impacts_*.nc` | O script 3; N `cci_fill.py` fills gaps on the 2021 map | SA2 2011 based; the draft build's fill needs layer 2; no public source |
| 19 | Savanna burning eligibility | `cell_savanna_burning.h5` (no producer in the pipeline) | `cell_savanna_burning.nc` | D copy | raw source to find |
| 20 | BECCS | CSIRO 2021 grid table (pickle) | `cell_BECCS.nc` | D | 2010 dollars |
| 21 | Habitat condition (HCAS v3.1), connectivity (NCI) | CSIRO HCAS v3.1 (public) | `bio_OVERALL_PRIORITY_RANK_AND_AREA_CONNECTIVITY.nc` (connectivity) | O script 4 | the contribution table by land use is in layer 4 (needs the map) |
| 22 | Species suitability (GBF8), SNES, ECNES | a collaborator's 5 km suitability snapshots (Deakin, not public); DCCEEW SNES (6 Mar 2025) and ECNES (4 Sep 2024) public GDBs | `bio_GBF8_*_EnviroSuit*.nc`, `bio_GBF4_SNES_sparse.nc`, `bio_GBF4_ECNES_sparse.nc` | O script 5_1 | |
| 23 | Relative Habitat Importance | DCCEEW RHI (public) | `bio_RHI_Zonation.nc` (with its curve, layer 4) | O scripts 5_3, 5_4 | |
| 24 | Renewable energy layers: capacity factors, capex, opex, transmission loss; QLD EPBC MNES priority | AEMO / ANU / CSIRO scenario rasters; QLD priority raster | `renewable_energy_layers_1D.nc`, `renewable_QLD_EPBC_MNES_prioritization*.{nc,csv}` | O script 10_3 | old script uses `lumap.tif` only as the grid template |

---

### Layer 4. Built on the base-year map

⬜ **To do.** Needs layer 2, and layers 1 and 3 as listed under "Needs". The comparison with 2010 is recorded as each
item is built.

| # | Item | Raw | Needs | LUTO reads | Method from |
|---|---|---|---|---|---|
| 13 | Eligibility: where each land use may go | NLUM v7.1 2020-21 occurrence by SA2; SILO (13a); irrigation areas (8) | 3, 8, 11, 12, 13a | `x_mrj.nc` | N `eligibility.py` |
| 25 | Agricultural GHG factors: livestock per head, irrigated pasture, crops (fertiliser, residues, burning, rice CH4) | ANGA API by state, FY2020-21; NIR 2024 livestock and fertiliser tables; NIR Vol 2 table (hand-entered) | 3, 11, 12, 13 | `agGHG_lvstk.nc`, `agGHG_irrpast.nc`, `agGHG_crops.nc` (with item 27) | N `ghg_factors.py`; energy and lifecycle fields interim |
| 26 | Land-clearing emissions | NIR 2024 LULUCF activity table; NVIS (14) | 2, 14 | not read by LUTO yet | N `clearing_layer.py` |
| 27 | Crop economics | ABS 7121 / 7503 / Australian Agriculture cubes FY2016-25, ABS 4618 water use, ABARES crop report and Farm Data Portal, ABS CPI | 3, 11, 12, 13, 25 | `agec_crops.nc`, `agGHG_crops.nc` | N `crop_economics.py`; costs of 13 crops, WP, energy fields interim (2010 ratios) |
| 28 | Livestock economics, water delivery price, yield trend | ABS 7215 / 7503, ABARES commodities, DAFF live exports, AWI, Dairy Australia, ABS 4618, CPI | 3, 10, 12 | `agec_lvstk.nc`, `water_delivery_price.nc`, `yieldincreases_bau2022.csv` | N `livestock_economics.py`; WP interim |
| 18b | Climate impact filled on the 2021 map | item 18 | 3, 12, 13 | `climate_change_impacts_*.nc` | N `cci_fill.py` |
| 29 | Water licence price | Ricardo 2020-21, QLD, Tasmanian Irrigation, NSW 71Q (by hand), CPI | 2, 6 | `water_licence_price.nc` | N `water_licence_price.py` |
| 30 | Domestic water use by water region | ABS 4610.0 Water Account 2020-21 | 2, 6 | `Water_Use_Domestic.csv` | N `water_domestic.py` (scales the 2010-11 pattern) |
| 31 | Water outside LUTO and on natural land, per region | items 6, 16 and the map | 6, 12, 16 | `OUTSIDE_LUTO_*`, `NATURAL_LAND_ML` in `water_region_*.nc` | D |
| 32 | Existing HIR projects, observed adoption caps | CER ACCU register and CEA files (pinned copy only), ABS 4627.0 | 1, 12 | `hir_project_cells.csv`, caps file | N `ag_mgt_caps.py` |
| 33 | HIR regrowth rate | CER register; items 4, 32 | 2, 4, 32 | `hir_rate_layer_gross.nc` | N `hir_layer.py` |
| 34 | Biodiversity contribution by land use (HCAS percentiles per land use) | HCAS (21) on the map | 12, 21 | `bio_OVERALL_CONTRIBUTION_OF_LANDUSES.csv` | O script 4, D rescale |
| 35 | Biodiversity scores and targets: GBF2 priority cells, GBF3 NVIS, GBF4 SNES / ECNES, GBF8 | items 14, 21, 22 on the map; NECMA / GBCMA contract targets (hand-typed) | 2, 4, 5, 12, 14, 21, 22 | `BIODIVERSITY_GBF*_*.csv/.xlsx` | O scripts 5_1, 5_2; D (GBF2) |
| 36 | Zonation priority (NES, RHI) and performance curves | Zonation 5 runs; items 22, 23; out-of-LUTO mask from the map | 12, 22, 23 | `bio_NES_Zonation.nc`, `Biodiversity_conserve_performance.xlsx`, `bio_RHI_Zonation.nc` | O scripts 5_3, 5_4 |
| 37 | Existing renewable capacity | Network Map Renewables Jan 2026; commission years (by hand) | 0 | `renewable_existing_capacity_*_1D.nc` | O script 10_2 |
| 38 | Regional adoption base shares | item 7 on the map | 7, 12 | `regional_adoption_zones.xlsx` | D |
| 39 | Stubble rate, cleaned | item 12 | 12, 25, 28 | `stubble_dse_ha.nc` | N `stubble_dse.py` |

---

### Layer 5. Tables that are not spatial

⬜ **To do.** Needs nothing, or only the land-use list. The comparison with 2010 is recorded as each item is built.

| # | Item | Raw | LUTO reads | Method from | Notes |
|---|---|---|---|---|---|
| 40 | Land-use list | `ag_landuses.csv` (hand-made) | `ag_landuses.csv` | D copy | base year: none |
| 41 | GHG target series | ANGA API (NIR 2024), DCCEEW projections 2025, scope matrix (hand-made) | `ghg_targets/*.csv` | N `ghg_targets.py` | read on both paths |
| 42 | Off-land livestock GHG | GLEAM 3 results (FAO), 2024 | `agGHG_lvstk_off_land.csv` | D | |
| 43 | Demand projections | a collaborator's demand model (new run from 2020 to come) | `demand_projections.nc` | D (source csv no longer on the team drive) | built on 2010; waiting on the new model run |
| 44 | Demand elasticity, AusTIMES multipliers, price and cost multipliers, carbon prices | hand-assembled workbooks in `1D_Parameter_Timeseries` | `demand_elasticity.csv`, `AusTIMES_demand_multiplier.xlsx`, `ag_price_multipliers.xlsx`, `cost_multipliers.xlsx`, `carbon_prices.xlsx` | D copy | price years to check |
| 45 | Ag-management bundles (MR, AgTech NE / EI, Ecograze, BC) and renewables bundle | hand-assembled workbooks | `20260317_Bundle_*.xlsx`, `20231107_ECOGRAZE_Bundle.xlsx`, `20260401_Bundle_BC.xlsx`, `renewable_energy_bundle.csv` | D copy, O script 10_1 | |
| 46 | Transition costs | `transitions_costs_20251002.xlsx`, `tmatrix-cat2lus.csv` (fdh-archive) | `ag_tmatrix.npy`, `ag_to_ep_tmatrix.npy`, `ep_to_ag_tmatrix.npy`, `ag_to_destock_tmatrix.npy`, `transition_cost_clearing_forest.npz` | D | price year assumed 2010 |
| 47 | Yield trend (non-BAU) | AG 2050 workbook | `yieldincreases_ag_2050.xlsx` | D copy | |
| 48 | Renewable targets and prices | AEMO ISP / Gladstone scenarios, price forecasts (hand-assembled) | `renewable_targets.csv`, `renewable_price_AUD_MWh_*.csv` | O script 10_1 | |

---

## What this tells us, and the walking order

1. **The real order is grid -> zones -> base-year map -> everything built on the map.** The draft build's scripts
   already follow it for the base-year items; the old master's numbering does not (old script 6 needs 5_1's NVIS;
   old 4 needs 2's map).
2. **Not public, or not reproducible from what is on the team drive:** the GAEZ climate impact (18) and demand (43);
   the suitability snapshots (22) and Zonation rankmaps; the CSIRO livestock map and PROFIT MAP tables (2010
   economics only, replaced by 27 / 28); FullCAM outputs (15, 17; some missing); the CER register as pinned (32, 33);
   the NSW 71Q table (29); the stubble rate (12, 39); the hand-assembled workbooks (layer 5). For these, `RAW/` holds
   the file as received, with a note on where it came from, instead of a download script.
3. **Known bugs or gaps in the old scripts** that a rebuild must decide on: the water-yield baseline variable (16);
   the missing FullCAM and HIR arrays (15, 17); old script 7 (land-use sieve) is dead (dead paths, missing inputs,
   output absent) and LUTO does not read its output; old script 8 (yield gap) output is absent and LUTO does not read
   it.
4. **Interim items in the draft builds** (WP, 13 crop costs, energy and lifecycle fields, wool trend): each needs a
   decision when its item is walked.

**Proposed walking order**

```
Layer 1 (2 to 8)
  -> Layer 2 (10, 11, 12)
  -> Layer 4 items LUTO needs to run a 2020-21 year (13, 25, 27, 28, 18b, 29, 30, 31)
  -> Layer 3 and the rest of Layer 4 (biodiversity, water yield, carbon, renewables, HIR)
  -> Layer 5
```

The first two groups give a complete 2020-21 base on raw data; the rest replace inputs that are read the same way on
both paths.

---

## License

The scripts and documentation are released under the [MIT License](LICENSE). The datasets they download keep their
publishers' licences (recorded in each download script); data that is not public is not included in this repository.
