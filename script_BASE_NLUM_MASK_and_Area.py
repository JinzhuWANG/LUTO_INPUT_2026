"""The LUTO grid, stage 1: LUTO's 2010 grid and mask (ABARES Land Use of Australia 2010-11), the area of every cell, and
the valid fraction and the study area (LUMASK) of every cell from the 2020-21 land-use map.

Stage 1 (decided 2026-12-02): every 2020-21 input is built on LUTO's 2010 grid and mask (0.01 degree, GDA94, 6,956,407
cells, LUTO's cell numbering), so each one can replace its 2010 version in LUTO's input/ on its own and its effect be
measured run by run. Stage 2, last, moves to the 1 km grid of the 2020-21 map (EPSG:3577) as one change: a new
script_BASE (drafted in Move_base_to_2020/script/stage2/) and a rerun of every script, which read the grid from the files
written here.

Reads RAW/Base_1_NLUM_2010-2011/nlum_2010-11_geographic_grid.zip (the grid and the mask; RAW/Base_1_NLUM_2010-2011.py)
and RAW/Base_2_NLUM_2020-2021/NLUM_v7_1_250m_ALUMV8_2020_21_alb_20260814.zip (the 250 m land-use map of 2020-21,
EPSG:3577, for the valid fraction; RAW/Base_2_NLUM_2020-2021.py), and writes to PROCESSED/, on one grid (4071 x 3364 at
0.01 degree, GDA94; the 2010-11 map trimmed of its empty rows and columns):
  - base_1_NLUM_2010-2011.tif: the mask, 1 on the map's valid pixels, 0 elsewhere (2D GeoTIFF).
  - base_1_NLUM_2010-2011.nc: the same mask in LUTO's 1D form: one entry per cell (6,956,407), numbered row by row
    (np.nonzero), holding the cell's row and column in the GeoTIFF.
  - base_1_NLUM_2010-2011.png: the mask drawn as a map, to look at.
  - base_2_real_area_ha.tif / .nc / .png: the area of every cell in hectares (the exact area of a 0.01 degree cell on the
    GRS80 ellipsoid); 0 (nodata) off the mask in the .tif.
  - base_3_LUMASK.tif / .nc / .png: the study area, 1 on the cells with at least one 2020-21 pixel in the study area, 0
    on the other cells of the mask: the cells LUTO models (its LUMASK).
  - base_4_valid_fraction.tif / .nc / .png: the share of the cell's 250 m pixels of 2020-21 that lie in the LUTO study
    area (study-area pixels / all pixels with their centre in the cell, "No data/offshore" included; a 0.01 degree cell
    holds 14 to 20 of them), in [0, 1]. The upper bound of agricultural and non-agricultural land use in a cell will be
    valid fraction x real area (decided 2026-12-02).
The study area is the 2010 build's rule by ALUM v8 class (decided 2026-12-02): out are nature conservation, managed
resource protection (with traditional Indigenous uses), defence land, production native forests, plantation forestry,
intensive uses and water; everything else is in (see the section below).
Every .nc is on dimension `cell`, with coordinates `cell`, `x`, `y` (the cell centre in the grid's CRS: here longitude
and latitude, degrees GDA94) and the grid (`crs`, `transform`, `shape`) in its attributes, so it can be put back on the
map on its own.

Run from the root of LUTO_2.0_input_data_2026: python script_BASE_NLUM_MASK_and_Area.py
"""
import tempfile
import zipfile
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyproj
import rasterio
import rioxarray as rxr
import xarray as xr
from affine import Affine


# ------------ The grid and the mask: Land Use of Australia 2010-11 --------------

# Load the ABARES land-use grid from the downloaded zip
with zipfile.ZipFile('RAW/Base_1_NLUM_2010-2011/nlum_2010-11_geographic_grid.zip') as zip_file, tempfile.TemporaryDirectory() as tmp_dir:
    zip_file.extractall(tmp_dir)
    with rxr.open_rasterio(f'{tmp_dir}/luav5g9abll20160704a02egigeo___/lu10v5ug') as src:   # closed before tmp_dir goes
        arr = src.squeeze('band', drop=True).load()

# Trim to remove the empty border (2 rows top, 35 bottom, 42 columns left, 37 right): keeps LUTO's 4071 x 3364 grid
valid = arr != arr.rio.nodata
rows, cols = np.flatnonzero(valid.any('x')), np.flatnonzero(valid.any('y'))
arr = arr.isel(y=slice(rows[0], rows[-1] + 1), x=slice(cols[0], cols[-1] + 1))   # first to last row / column with data

# Round the transform: the source header carries float noise (top edge -9.995000000000005); the grid's edges sit on
# whole thousandths of a degree
transform = arr.rio.transform()
transform = Affine(transform.a, 0, round(transform.c, 3), 0, transform.e, round(transform.f, 3))
height, width = arr.shape
x_centre = transform.c + transform.a * (np.arange(width) + 0.5)     # longitude, degrees
y_centre = transform.f + transform.e * (np.arange(height) + 0.5)    # latitude, degrees

# Mask = 1 on valid pixels, 0 elsewhere; save as a compressed GeoTIFF
arr.data = (arr != arr.rio.nodata).values.astype(np.uint8)
arr = arr.drop_vars(['x', 'y']).rio.write_nodata(0).rio.write_transform(transform)   # without x / y, rioxarray writes this transform
arr.rio.to_raster('PROCESSED/base_1_NLUM_2010-2011.tif', compress='lzw')

# LUTO's 1D form, shared by every .nc: the cells in row-by-row order, each with its centre; the grid in the attributes
cell_row, cell_col = np.nonzero(arr.values)
cell_coords = {'cell': np.arange(cell_row.size), 'x': ('cell', x_centre[cell_col]), 'y': ('cell', y_centre[cell_row])}
grid_attrs = {'crs': 'EPSG:4283', 'transform': list(transform)[:6], 'shape': list(arr.shape)}

# The mask in 1D: where each cell sits in the GeoTIFF
mask_1d = xr.Dataset({'row': ('cell', cell_row.astype(np.int32)), 'col': ('cell', cell_col.astype(np.int32))},
                     coords=cell_coords, attrs=grid_attrs)
mask_1d.to_netcdf('PROCESSED/base_1_NLUM_2010-2011.nc', encoding={name: {'zlib': True} for name in mask_1d.variables})


def draw(layer, path, title, **imshow):
    """Draw a 2D layer of the grid (NaN off the mask) as a map in the grid's coordinates (degrees, GDA94)."""
    plot = xr.DataArray(layer, dims=('y', 'x'), coords={'x': x_centre, 'y': y_centre}).plot.imshow(figsize=(10, 8.5), **imshow)
    plot.axes.set(title=title, xlabel='Longitude (degree, GDA94)', ylabel='Latitude (degree, GDA94)', aspect='equal')
    plot.figure.savefig(path, dpi=150, bbox_inches='tight')
    plt.close(plot.figure)


draw(np.where(arr.values == 1, 1.0, np.nan), 'PROCESSED/base_1_NLUM_2010-2011.png',
     f'LUTO cells: the ABARES Land Use of Australia 2010-11 mask ({cell_row.size:,} cells at 0.01 degree)',
     cmap='Greys', vmin=0, vmax=1.5, add_colorbar=False)


# ------------ The area of every cell --------------

# A cell is a 0.01 x 0.01 degree rectangle on the GRS80 ellipsoid (GDA94), so its area depends only on its latitude:
# the exact area of each row's latitude band, laid on the row's valid pixels.

# The GRS80 ellipsoid
semi_major_axis = 6378137.0
flattening = 1 / 298.257222101
eccentricity_sq = flattening * (2 - flattening)
eccentricity = np.sqrt(eccentricity_sq)

def authalic_term(latitude_deg):
    """The ellipsoid's area function: the area between the equator and a latitude, up to a constant factor."""
    sin_lat = np.sin(np.radians(latitude_deg))
    return (sin_lat / (1 - eccentricity_sq * sin_lat**2)
            + np.log((1 + eccentricity * sin_lat) / (1 - eccentricity * sin_lat)) / (2 * eccentricity))

# Area of one cell in each row, from the row's northern and southern edges
row_north = transform.f + transform.e * np.arange(height)
row_south = row_north + transform.e
row_area_ha = (np.radians(transform.a) * semi_major_axis**2 * (1 - eccentricity_sq) / 2
               * np.abs(authalic_term(row_north) - authalic_term(row_south))) / 1e4

# Lay the row areas on the valid pixels (0 elsewhere); save as a compressed GeoTIFF on the same grid as the mask
area = arr.copy(data=np.where(arr.values == 1, row_area_ha[:, None], 0).astype(np.float32))
area.rio.to_raster('PROCESSED/base_2_real_area_ha.tif', compress='lzw')

# The areas in 1D: one per cell; every cell of the mask must have a positive area
cell_ha = area.values[cell_row, cell_col]
assert np.isfinite(cell_ha).all() and (cell_ha > 0).all(), 'a cell of the mask has no area'
area_1d = xr.Dataset({'area_ha': ('cell', cell_ha, {'units': 'ha'})}, coords=cell_coords, attrs=grid_attrs)
area_1d.to_netcdf('PROCESSED/base_2_real_area_ha.nc', encoding={name: {'zlib': True} for name in area_1d.variables})

draw(np.where(arr.values == 1, area.values, np.nan), 'PROCESSED/base_2_real_area_ha.png',
     'Area of every LUTO cell (exact, GRS80 ellipsoid)', cmap='viridis', cbar_kwargs={'label': 'Cell area (ha)', 'shrink': 0.75})


# ------------ The study area: the 2020-21 classes LUTO models --------------

# ALUM v8 tertiary classes of the 2020-21 map, as in the map's class table (Value 111 = class 1.1.1). Outside the study
# area, as in the 2010 build (old script 2: its "Non-agricultural land", the NLUM 2010-11 classes whose COMMODITIES is
# -1, and plantation forestry) (decided 2026-12-02):
#   1.1 nature conservation; 1.2 managed resource protection, incl. traditional Indigenous uses (1.2.5); 1.3.1 defence
#   land; 2.2 production native forests; 3.1 / 4.1 plantation forestry (dryland and irrigated); 5 intensive uses
#   (urban, industry, mines, ...); 6 water.
# Inside: 1.3.0 other minimal use, 1.3.2 stock route, 1.3.3 residual native cover, 1.3.4 rehabilitation, 2.1 grazing
# native vegetation, 3.2-3.6 and 4.2-4.6 dryland and irrigated pasture, crops and horticulture. The 2010 build kept part
# of residual native cover (by a per-pixel COMMODITIES attribute that the 2020-21 map does not have): here it is in whole.
alum_zip = 'RAW/Base_2_NLUM_2020-2021/NLUM_v7_1_250m_ALUMV8_2020_21_alb_20260814.zip'
with zipfile.ZipFile(alum_zip) as zip_file, zip_file.open('NLUM_v7_1_250m_ALUMV8_2020_21_alb.csv') as table:
    alum_classes = pd.read_csv(table)
outside_study_area = ('1.1.', '1.2.', '1.3.1', '2.2.', '3.1.', '4.1.', '5.', '6.')
alum_classes['class'] = alum_classes['TERTV8'].str.split(' ').str[0]
alum_classes['in_study_area'] = (alum_classes['Value'] != 0) & ~alum_classes['class'].str.startswith(outside_study_area)
in_study_area_of_value = np.zeros(alum_classes['Value'].max() + 1, dtype=bool)
in_study_area_of_value[alum_classes['Value']] = alum_classes['in_study_area']


# ------------ The 2020-21 map's 250 m pixels in each cell --------------

# Every 250 m pixel goes to the 0.01 degree cell holding its centre: the centre from EPSG:3577 to EPSG:4283 (both GDA94,
# no datum shift), then the row and column of the grid (Nick's pixel -> cell rule in nlum_map.py). Each cell counts all
# its pixels ("No data/offshore", value 0, included), those with a land-use class, and those in the study area. Read in
# blocks of rows.
alum_2020_21 = f'/vsizip/{alum_zip}/NLUM_v7_1_250m_ALUMV8_2020_21_alb.tif'
to_geographic = pyproj.Transformer.from_crs(3577, 4283, always_xy=True)
all_pixel_count = np.zeros(height * width, np.int64)        # all pixels
class_pixel_count = np.zeros(height * width, np.int64)      # pixels with a land-use class
study_pixel_count = np.zeros(height * width, np.int64)      # pixels in the study area
with rasterio.open(alum_2020_21) as src:
    land_use, alum_transform = src.read(1), src.transform
for row_start in range(0, land_use.shape[0], 500):
    block = land_use[row_start:row_start + 500]
    pixel_rows, pixel_cols = (index.ravel() for index in np.indices(block.shape))
    lon, lat = to_geographic.transform(alum_transform.c + (pixel_cols + 0.5) * alum_transform.a,
                                       alum_transform.f + (row_start + pixel_rows + 0.5) * alum_transform.e)
    grid_col = np.floor((lon - transform.c) / transform.a).astype(np.int64)
    grid_row = np.floor((lat - transform.f) / transform.e).astype(np.int64)
    on_grid = (grid_col >= 0) & (grid_col < width) & (grid_row >= 0) & (grid_row < height)
    flat_cell = (grid_row * width + grid_col)[on_grid]
    values = block.ravel()[on_grid]
    all_pixel_count += np.bincount(flat_cell, minlength=height * width)
    class_pixel_count += np.bincount(flat_cell[values != 0], minlength=height * width)
    study_pixel_count += np.bincount(flat_cell[in_study_area_of_value[values]], minlength=height * width)
all_pixel_count = all_pixel_count.reshape(height, width)
class_pixel_count = class_pixel_count.reshape(height, width)
study_pixel_count = study_pixel_count.reshape(height, width)
del land_use
assert (all_pixel_count[arr.values == 1] > 0).all(), 'a cell of the mask holds no 250 m pixel'


# ------------ LUMASK: the cells of the study area --------------

# 1 on the mask cells with at least one study-area pixel, 0 on the other mask cells; 0 (nodata) off the mask in the .tif.
# The cells LUTO models (its LUMASK, today `lumap != -1`).
lumask = arr.copy(data=np.where(arr.values == 1, study_pixel_count > 0, 0).astype(np.uint8))
lumask.rio.to_raster('PROCESSED/base_3_LUMASK.tif', compress='lzw')

cell_lumask = lumask.values[cell_row, cell_col]
lumask_1d = xr.Dataset({'lumask': ('cell', cell_lumask, {
                            'long_name': '1 = in the LUTO study area (holds a 2020-21 study-area pixel), 0 = not'})},
                       coords=cell_coords, attrs=grid_attrs)
lumask_1d.to_netcdf('PROCESSED/base_3_LUMASK.nc', encoding={name: {'zlib': True} for name in lumask_1d.variables})

draw(np.where(arr.values == 1, lumask.values, np.nan).astype(float), 'PROCESSED/base_3_LUMASK.png',
     f'LUTO study area: {int(cell_lumask.sum()):,} cells with 2020-21 study-area land use', cmap='Greens', vmin=-0.5, vmax=1.2,
     add_colorbar=False)

# ------------ The valid fraction: the share of the cell in the study area --------------

# Study-area pixels / all pixels of the cell: in (0, 1] on the LUMASK cells, 0 on the other mask cells; 0 (nodata) off the mask
fraction = arr.copy(data=np.where(arr.values == 1, study_pixel_count / np.maximum(all_pixel_count, 1), 0).astype(np.float32))
fraction.rio.to_raster('PROCESSED/base_4_valid_fraction.tif', compress='lzw')

cell_fraction = fraction.values[cell_row, cell_col]
assert ((cell_fraction >= 0) & (cell_fraction <= 1)).all(), 'a cell of the mask has no valid fraction in [0, 1]'
assert np.array_equal(cell_lumask == 1, cell_fraction > 0), 'LUMASK and the valid fraction disagree'
fraction_1d = xr.Dataset({'valid_fraction': ('cell', cell_fraction, {
                              'units': '1', 'long_name': 'share of the cell\'s 250 m pixels of 2020-21 (NLUM v7.1) in the LUTO study area'})},
                         coords=cell_coords, attrs=grid_attrs)
fraction_1d.to_netcdf('PROCESSED/base_4_valid_fraction.nc', encoding={name: {'zlib': True} for name in fraction_1d.variables})

draw(np.where(arr.values == 1, fraction.values, np.nan), 'PROCESSED/base_4_valid_fraction.png',
     'Share of every LUTO cell in the study area (2020-21, 250 m pixels)', cmap='viridis', vmin=0, vmax=1,
     cbar_kwargs={'label': 'Valid fraction', 'shrink': 0.75})


# Report
print(f'mask: {width} x {height}, {cell_ha.size:,} cells; cell area {cell_ha.min():.2f} to {cell_ha.max():.2f} ha, '
      f'total {cell_ha.sum(dtype=np.float64) / 1e6:.2f} Mha')
print(f'study area: {int(cell_lumask.sum()):,} cells (LUMASK), {(cell_fraction * cell_ha).sum(dtype=np.float64) / 1e6:.2f} Mha '
      f'(valid fraction x area); valid fraction {(cell_fraction == 1).sum():,} cells at 1, '
      f'{((cell_fraction > 0) & (cell_fraction < 1)).sum():,} between 0 and 1, {(cell_fraction == 0).sum():,} at 0; '
      f'2020-21 study-area pixels outside the mask: {int(study_pixel_count[arr.values == 0].sum()):,}')
