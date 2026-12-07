"""Pasture productivity of every LUTO cell (kg dry matter / ha / year): the mean AussieGRASS total pasture growth,
FY2016 to FY2025.

Reads the ten annual grids in RAW/Landuse_1_AussieGRASS_pasture_growth/ (downloaded by
RAW/Landuse_1_AussieGRASS_pasture_growth.py) and the grid from PROCESSED/base_1_NLUM_2010-2011.tif.

Replaces the layer of Nick's `input/Nick_build/scripts/pasture_productivity.py` (its `layer()`): the same data and the
same method, built here step by step and checked against his output (`pasture_kg_dm_ha.nc`), so that his script can be
retired.

Built so far (item 10, walked step by step):
  1. the ten annual grids;
  2. their mean, and the pixels that cannot be used;
  3. onto the LUTO cells: bilinear at each cell centre over the valid pixels;
  4. the fill: a cell with no valid pixel around it takes the nearest valid pixel; every cell of the mask is checked;
  5. the outputs: PROCESSED/landuse_1_pasture_kg_dm_ha.nc (over `cell`), .tif (2D), .png (map), in float32.

Rule: the script that first brings a dataset onto the grid resolves its missing values, so that every cell of the
script_BASE mask has a valid value and no later script (e.g. the livestock map, which reads this layer) meets a NaN.

Run from the root of LUTO_2.0_input_data_2026: python script_LUMAP_1_pasture_productivity.py
"""
import matplotlib.pyplot as plt
import numpy as np
import pyproj
import rioxarray as rxr
import xarray as xr
from scipy.spatial import cKDTree


# ------------ The ten annual grids --------------

# AussieGRASS total pasture growth, July to June (kg DM / ha), FY2016 to FY2025; 0.05 degree, 840 x 680.
# Values: growth (> 0), no growth (0, also the sea: the grid has no land mask), lake (-2)
grids = []
for year in range(2016, 2026):
    with rxr.open_rasterio(f'/vsizip/RAW/Landuse_1_AussieGRASS_pasture_growth/{year}06.12months.growth.tot.aus.img.zip/{year}06y.growth.tot.aus.img') as src:
        grids.append(src.squeeze('band', drop=True).load())
# Read as float64, so the ten-year mean carries no float32 rounding (as Nick's)
growth = xr.concat(grids, dim='year').assign_coords(year=list(range(2016, 2026))).astype('float64')


# ------------ Ten-year mean, and the pixels that cannot be used --------------

# Invalid pixel: a lake (-2) in any year, or no growth (0) in every year (the sea, bare ground), on land or not
mean_growth = growth.mean('year')
invalid = (growth == -2).any('year') | (growth == 0).all('year')

print(f'pixels: {mean_growth.size:,}; invalid: {int(invalid.sum()):,} '
      f'(lake in any year {int((growth == -2).any("year").sum()):,}, no growth in every year {int((growth == 0).all("year").sum()):,}); '
      f'valid: {int((~invalid).sum()):,}')
print(f'mean growth on valid pixels: min {float(mean_growth.where(~invalid).min()):.1f}, '
      f'median {float(mean_growth.where(~invalid).median()):.1f}, max {float(mean_growth.where(~invalid).max()):.1f} kg DM/ha/yr')


# ------------ Onto the LUTO cells: bilinear at each cell centre --------------

# The cell centres of the LUTO grid (x, y in the grid's CRS, from script_BASE's mask in its 1D form), as longitude and
# latitude in the AussieGRASS grid's own coordinates: only the points are transformed, the grids stay as they are
cells = xr.load_dataset('PROCESSED/base_1_NLUM_2010-2011.nc')
lon, lat = pyproj.Transformer.from_crs(cells.attrs['crs'], mean_growth.rio.crs, always_xy=True).transform(cells['x'].values, cells['y'].values)

# Each centre's place among the pixel centres, in pixel units (0 = the centre of the first row / column)
transform = mean_growth.rio.transform()
row_position = (lat - transform.f) / transform.e - 0.5
col_position = (lon - transform.c) / transform.a - 0.5
row_above, col_left = np.floor(row_position).astype(int), np.floor(col_position).astype(int)

# Weights of the four pixels around the centre; a weight within 1e-9 of 0 or 1 is set to 0 or 1 (float noise)
weight_down = np.clip(np.where(row_position - row_above < 1e-9, 0, row_position - row_above), 0, 1)
weight_down = np.where(weight_down > 1 - 1e-9, 1, weight_down)
weight_right = np.clip(np.where(col_position - col_left < 1e-9, 0, col_position - col_left), 0, 1)
weight_right = np.where(weight_right > 1 - 1e-9, 1, weight_right)
corners = [(0, 0, (1 - weight_down) * (1 - weight_right)), (0, 1, (1 - weight_down) * weight_right),
           (1, 0, weight_down * (1 - weight_right)), (1, 1, weight_down * weight_right)]

# Weighted mean over the valid corners only (an invalid corner's weight is dropped and the others rescaled)
growth_values, valid_values = mean_growth.values, ~invalid.values
weighted_sum, weight_sum = np.zeros(lon.size), np.zeros(lon.size)
for row_step, col_step, weight in corners:
    rows = np.clip(row_above + row_step, 0, growth_values.shape[0] - 1)
    cols = np.clip(col_left + col_step, 0, growth_values.shape[1] - 1)
    usable = valid_values[rows, cols] & (weight > 0)
    weighted_sum += np.where(usable, growth_values[rows, cols] * weight, 0)
    weight_sum += np.where(usable, weight, 0)
pasture = np.where(weight_sum > 0, weighted_sum / np.where(weight_sum > 0, weight_sum, 1), np.nan)

print(f'cells: {lon.size:,}; valued by bilinear: {int((weight_sum > 0).sum()):,}; '
      f'no valid pixel around them (left for the fill): {int((weight_sum == 0).sum()):,}')


# ------------ The fill: the nearest valid pixel --------------

# 43,988 cells have no valid pixel around them: lake shores (WA and SA salt lakes) and the coast. They take the mean
# growth of the nearest valid pixel centre (distance in degrees), not 0: about 545 of them carry livestock, which a 0
# would leave with no feed. When several valid pixels are equally near (within 1e-9 degree), the one first in row order
# is taken, so the result does not depend on how the nearest-neighbour search breaks ties.
empty = np.isnan(pasture)
valid_rows, valid_cols = np.nonzero(valid_values)                                    # valid pixels, in row order
valid_centres = np.c_[transform.c + transform.a * (valid_cols + 0.5), transform.f + transform.e * (valid_rows + 0.5)]
distance, candidate = cKDTree(valid_centres).query(np.c_[lon[empty], lat[empty]], k=16)
tied = distance <= distance[:, :1] + 1e-9
assert not tied[:, -1].any(), 'more than 15 valid pixels at the same distance: raise k'
nearest = np.where(tied, candidate, np.iinfo(np.int64).max).min(axis=1)              # the first in row order among the tied
pasture[empty] = growth_values[valid_rows[nearest], valid_cols[nearest]]

# Every cell of the mask must now have a valid value
assert np.isfinite(pasture).all() and (pasture >= 0).all(), 'a cell of the mask has no valid pasture value'
print(f'filled from the nearest valid pixel: {int(empty.sum()):,} cells '
      f'(median distance {np.median(distance[:, 0]) * 100:.0f} km, max {distance[:, 0].max() * 100:.0f} km); '
      f'cells with a tie: {int((tied.sum(axis=1) > 1).sum())}; every cell valid: True')


# ------------ The outputs: .nc over cell, .tif, .png --------------

# float32, not rounded (continuous data); the cell axis, x, y and the grid attributes as in script_BASE
pasture_1d = xr.Dataset({'pasture_kg_dm_ha': ('cell', pasture.astype(np.float32))},
                        coords={'cell': cells['cell'].values, 'x': ('cell', cells['x'].values), 'y': ('cell', cells['y'].values)},
                        attrs=cells.attrs)
pasture_1d['pasture_kg_dm_ha'].attrs = {'units': 'kg dry matter / ha / year',
                                        'long_name': 'mean AussieGRASS total pasture growth, FY2016 to FY2025'}
pasture_1d.to_netcdf('PROCESSED/landuse_1_pasture_kg_dm_ha.nc', encoding={var: {'zlib': True} for var in pasture_1d.variables})

# 2D: the cells back at their row and column of the grid; NaN off the mask
shape = cells.attrs['shape']
pasture_2d = np.full(shape, np.nan, dtype=np.float32)
pasture_2d[cells['row'].values, cells['col'].values] = pasture.astype(np.float32)
with rxr.open_rasterio('PROCESSED/base_1_NLUM_2010-2011.tif') as mask_2d:
    grid_transform, grid_crs = mask_2d.rio.transform(), mask_2d.rio.crs
pasture_map = (xr.DataArray(pasture_2d, dims=('y', 'x'))
               .rio.write_crs(grid_crs).rio.write_transform(grid_transform).rio.write_nodata(np.nan))
pasture_map.rio.to_raster('PROCESSED/landuse_1_pasture_kg_dm_ha.tif', compress='lzw')

# Map
# Axes in the grid's units: degrees on a geographic grid (stage 1), km on a projected one (stage 2)
if grid_crs.is_geographic:
    axis_unit, x_label, y_label = 1, f'Longitude (degree, {grid_crs.to_string()})', f'Latitude (degree, {grid_crs.to_string()})'
else:
    axis_unit, x_label, y_label = 1000, f'Easting (km, {grid_crs.to_string()})', f'Northing (km, {grid_crs.to_string()})'
x_centre = grid_transform.c + grid_transform.a * (np.arange(shape[1]) + 0.5)      # in the grid's CRS
y_centre = grid_transform.f + grid_transform.e * (np.arange(shape[0]) + 0.5)
plot = (xr.DataArray(pasture_2d, dims=('y', 'x'), coords={'x': x_centre / axis_unit, 'y': y_centre / axis_unit})
        .plot.imshow(figsize=(10, 8.5), cmap='YlGn', robust=True, cbar_kwargs={'label': 'kg DM / ha / year', 'shrink': 0.75}))
plot.axes.set(title='Pasture productivity: mean AussieGRASS total growth, FY2016-FY2025',
              xlabel=x_label, ylabel=y_label, aspect='equal')
plot.figure.savefig('PROCESSED/landuse_1_pasture_kg_dm_ha.png', dpi=150, bbox_inches='tight')
plt.close(plot.figure)
print('written: PROCESSED/landuse_1_pasture_kg_dm_ha.nc, .tif, .png')
