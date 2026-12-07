"""The zones and regions of every LUTO cell: one code per cell for each zone layer, from the boundaries in RAW/Zone_*.

Reads the grid from PROCESSED/base_1_NLUM_2010-2011.tif (written by script_BASE_NLUM_MASK_and_Area.py) and the
boundary files in RAW/Zone_1_State_2021 ... RAW/Zone_10_Irrigation_areas_AIA (downloaded by RAW/Zone_download_all.py). Writes, for each zone, to PROCESSED/:
  - zone_<n>_<name>.nc: the zone's code of every cell over `cell` (with `x`, `y`, the grid in the attributes), and a
    lookup over `region`: each code's name (and other attributes of the region) and its number of cells; and, over
    `left_out`, every region of the source that has no cell, with the reason (`left_out_code`, `left_out_name`,
    `left_out_reason`). Every cell has a region; a region with no cell is not in the lookup.
  - zone_<n>_<name>.tif: the codes as a 2D GeoTIFF on the grid (0 = nodata).
  - zone_<n>_<name>.png: the zones drawn as a map.

Codes are the publisher's own ids (ABS codes, NRM_ID, AAGIS code, Geofabric HydroID, IBRA letters), never a number made
here (IBRA's letters are numbered only for the burn and the .tif).

Other Territories (state 9; on the grid only Jervis Bay) is removed from the state, SA2 and LGA layers before
the burn: its cells take the nearest region (in New South Wales), so no input carries "Other Territories".

The rule, the same for every zone: a cell takes the zone whose boundary contains the cell's centre; a land cell whose
centre falls in no polygon (the boundaries' coastlines differ from the grid's) takes the nearest zone, so every cell has
one. The number of cells filled that way is printed per zone. The irrigation areas are presence / absence: no fill.

Run from the root of LUTO_2.0_input_data_2026: python script_REGION_zones.py
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import rioxarray as rxr
import xarray as xr
from rasterio import features
from scipy import ndimage


# ------------ The grid --------------

# The mask written by script_BASE: every zone layer is burnt onto this grid
mask_2d = rxr.open_rasterio('PROCESSED/base_1_NLUM_2010-2011.tif').squeeze('band', drop=True).load()
transform, grid_crs = mask_2d.rio.transform(), mask_2d.rio.crs      # stage 1: EPSG:4283, 0.01 degree
is_cell = mask_2d.values == 1

# LUTO's 1D form, as in script_BASE: the cells row by row, each with its centre; the grid in the attributes
cell_row, cell_col = np.nonzero(is_cell)
x_centre = transform.c + transform.a * (np.arange(is_cell.shape[1]) + 0.5)       # in the grid's CRS
y_centre = transform.f + transform.e * (np.arange(is_cell.shape[0]) + 0.5)
cell_coords = {'cell': np.arange(cell_row.size), 'x': ('cell', x_centre[cell_col]), 'y': ('cell', y_centre[cell_row])}
grid_attrs = {'crs': grid_crs.to_string(), 'transform': list(transform)[:6], 'shape': list(is_cell.shape)}

# Map axes in the grid's units: degrees on a geographic grid (stage 1), km on a projected one (stage 2)
if grid_crs.is_geographic:
    axis_unit, x_label, y_label = 1, f'Longitude (degree, {grid_crs.to_string()})', f'Latitude (degree, {grid_crs.to_string()})'
else:
    axis_unit, x_label, y_label = 1000, f'Easting (km, {grid_crs.to_string()})', f'Northing (km, {grid_crs.to_string()})'


def burn(gdf, code_column, fill_nearest=True):
    """Burn a layer's polygons onto the grid: a pixel takes the code of the polygon holding its centre. The boundaries
    are reprojected to the grid's CRS first (the sources come in GDA94, GDA2020 or Web Mercator). With fill_nearest,
    a cell left without a code (its centre outside every polygon) takes the nearest burnt code."""
    gdf = gdf.to_crs(grid_crs)
    burnt = features.rasterize(
        zip(gdf.geometry, gdf[code_column]), 
        out_shape=is_cell.shape, 
        transform=transform, 
        fill=0, 
        dtype='int32'
    )
    
    if not fill_nearest:
        return np.where(is_cell, burnt, 0), 0
    # Nearest-zone fill: every pixel looks up the nearest pixel that has a code (distance in grid pixels)
    nearest_row, nearest_col = ndimage.distance_transform_edt(
        burnt == 0, 
        return_distances=False, 
        return_indices=True
    )
    n_filled = int(((burnt == 0) & is_cell).sum())
    return np.where(is_cell, burnt[nearest_row, nearest_col], 0), n_filled


def why_left_out(gdf, burn_column, code_column, name_column, zone_2d, removed=None):
    """The regions of the source that have no cell on the grid, and why. `removed` flags the features taken out before
    the burn (Other Territories): their cells went to the nearest region. Any other region with no cell either touches
    no LUTO cell (off the grid) or touches some but holds none of their centres (smaller than a cell)."""
    removed = pd.Series(False, index=gdf.index) if removed is None else removed
    name_of_burn_code = gdf.drop_duplicates(burn_column).set_index(burn_column)[name_column]
    rows = []
    for burn_code in sorted(set(gdf[burn_column]) - set(np.unique(zone_2d[is_cell]))):
        region = gdf[gdf[burn_column] == burn_code].to_crs(grid_crs)
        centre_inside = (features.rasterize(region.geometry, out_shape=is_cell.shape, transform=transform, fill=0) == 1) & is_cell
        if removed[region.index].any() and centre_inside.any():
            went_to = pd.Series(zone_2d[centre_inside]).map(name_of_burn_code).value_counts()
            reason = (f'Other Territories, removed before the burn: the {int(centre_inside.sum())} cells with their centre in it take the nearest region ('
                      + ', '.join(f'{to} {n}' for to, n in went_to.items()) + ')')
        else:
            touched = (features.rasterize(region.geometry, out_shape=is_cell.shape, transform=transform, fill=0, all_touched=True) == 1) & is_cell
            reason = ('off the grid: no LUTO cell touches it' if touched.sum() == 0 else
                      f'smaller than a cell: touches {int(touched.sum())} cells but holds none of their centres; they take the region holding their centre')
        rows.append({'code': region[code_column].iloc[0], 'name': region[name_column].iloc[0], 'reason': reason})
    return pd.DataFrame(rows, columns=['code', 'name', 'reason'])


def save_zone(name, zone_2d, lookup, title, left_out):
    """Write a zone as .nc (1D over cell, with the lookup over region and the regions left out over left_out), .tif (2D)
    and .png (map). `lookup` is indexed by the zone code; its columns become variables over `region`."""
    zone_1d = zone_2d[cell_row, cell_col]
    # Every cell of the mask must have a zone (the nearest fill leaves none without one)
    assert (zone_1d > 0).all(), f'{name}: a cell of the mask has no zone'
    # Letter codes (IBRA): the .nc holds the letters; the burn and the .tif use the numbers in the lookup's `tif_number`
    if 'tif_number' in lookup.columns:
        zone_1d = pd.Series(lookup.index.to_numpy(dtype=str), index=lookup['tif_number'].values).reindex(zone_1d).to_numpy(dtype=str)
    n_cells = pd.Series(zone_1d).value_counts().reindex(lookup.index, fill_value=0)
    # Regions with no cell are dropped from the lookup (they are listed over `left_out`, with the reason)
    lookup, n_cells = lookup[n_cells > 0], n_cells[n_cells > 0]

    ds = xr.Dataset({'zone': ('cell', zone_1d)}, coords=cell_coords, attrs=grid_attrs)
    region_codes = lookup.index.to_numpy() if pd.api.types.is_numeric_dtype(lookup.index) else lookup.index.to_numpy(dtype=str)
    ds = ds.assign_coords(region=region_codes)
    for column in lookup.columns:
        values = lookup[column]
        ds[column] = ('region', values.to_numpy() if pd.api.types.is_numeric_dtype(values) else values.to_numpy(dtype=str))
    ds['n_cells'] = ('region', n_cells.values)
    ds['left_out_code'] = ('left_out', left_out['code'].to_numpy(dtype=ds['region'].dtype))
    ds['left_out_name'] = ('left_out', left_out['name'].to_numpy(dtype=str))
    ds['left_out_reason'] = ('left_out', left_out['reason'].to_numpy(dtype=str))
    encoding = {var: {'zlib': True} for var in ds.variables if ds[var].dtype.kind != 'U'}
    if ds['zone'].dtype.kind == 'U':
        encoding['zone'] = {'zlib': True, 'dtype': 'S1'}     # letter codes as a compressed char array (read back as str)
    ds.to_netcdf(f'PROCESSED/{name}.nc', encoding=encoding)

    # 2D: written with the grid's transform (no x / y coordinates, so rioxarray keeps it, as in script_BASE)
    zone_map = (xr.DataArray(zone_2d.astype(np.int32), dims=('y', 'x'))
                .rio.write_crs(grid_crs).rio.write_transform(transform).rio.write_nodata(0))
    zone_map.rio.to_raster(f'PROCESSED/{name}.tif', compress='lzw')

    # Map: each zone a colour, given in a shuffled order so that neighbouring zones differ
    colour_of_code = pd.Series(np.random.default_rng(0).permutation(len(lookup)) % 20, index=lookup.index)
    colours = np.full(is_cell.shape, np.nan)
    colours[cell_row, cell_col] = colour_of_code.reindex(zone_1d).values
    plot = (xr.DataArray(colours, dims=('y', 'x'), coords={'x': x_centre / axis_unit, 'y': y_centre / axis_unit})
            .plot.imshow(figsize=(10, 8.5), cmap='tab20', vmin=0, vmax=19, add_colorbar=False))
    plot.axes.set(title=title, xlabel=x_label, ylabel=y_label, aspect='equal')
    plot.figure.savefig(f'PROCESSED/{name}.png', dpi=150, bbox_inches='tight')


def report(name, zone_2d, n_filled, lookup, left_out):
    zone_1d = zone_2d[cell_row, cell_col]
    print(f'{name}: {len(lookup)} zones in the source, {np.unique(zone_1d).size} on the grid; '
          f'{n_filled:,} cells ({n_filled / zone_1d.size:.3%}) filled from the nearest zone; '
          f'cells without a zone: {int((zone_1d == 0).sum())}; left out: {len(left_out)}')
    for row in left_out.itertuples():
        print(f'    {row.code} {row.name}: {row.reason}')


# ------------ 1. State (ABS ASGS 2021) --------------

# 'Z' (Outside Australia) has no geometry; the codes 1 to 8 are the same as in ASGS 2011. Other Territories (9) is
# removed before the burn: its cells (Jervis Bay) take the nearest state
states = gpd.read_file('/vsizip/RAW/Zone_1_State_2021/STE_2021_AUST_SHP_GDA94.zip/STE_2021_AUST_GDA94.shp')
states = states[states.geometry.notna()].assign(code=lambda df: df['STE_CODE21'].astype(int))
other_territories = states['STE_CODE21'] == '9'
zone, n_filled = burn(states[~other_territories], 'code')
lookup = states.set_index('code')[['STE_NAME21']].rename(columns={'STE_NAME21': 'name'})
left_out = why_left_out(states, 'code', 'code', 'STE_NAME21', zone, other_territories)
save_zone('zone_1_state_2021', zone, lookup, 'States and territories (ABS ASGS 2021)', left_out)
report('zone_1_state_2021', zone, n_filled, lookup, left_out)


# ------------ 2. SA2 (ABS ASGS 2021) --------------

# SA2 replaced the SLA of the old ASGC in 2011; each SA2 carries its SA3, SA4 and state
sa2 = gpd.read_file('/vsizip/RAW/Zone_2_SA2_2021/SA2_2021_AUST_SHP_GDA94.zip/SA2_2021_AUST_GDA94.shp')
sa2 = sa2[sa2.geometry.notna()].assign(code=lambda df: df['SA2_CODE21'].astype(int))
# The SA2s of Other Territories are removed before the burn: Jervis Bay's cells take the nearest SA2
other_territories = sa2['STE_CODE21'] == '9'
zone, n_filled = burn(sa2[~other_territories], 'code')
lookup = (sa2.set_index('code')[['SA2_NAME21', 'SA3_CODE21', 'SA4_CODE21', 'STE_CODE21']]
          .rename(columns={'SA2_NAME21': 'name', 'SA3_CODE21': 'SA3_code', 'SA4_CODE21': 'SA4_code', 'STE_CODE21': 'state_code'})
          .astype({'SA3_code': int, 'SA4_code': int, 'state_code': int}))
left_out = why_left_out(sa2, 'code', 'code', 'SA2_NAME21', zone, other_territories)
save_zone('zone_2_SA2_2021', zone, lookup, 'Statistical Areas Level 2 (ABS ASGS 2021)', left_out)
report('zone_2_SA2_2021', zone, n_filled, lookup, left_out)


# ------------ 3. NRM regions (DCCEEW, 2023) --------------

# NRM_ID is the code LUTO's NRM targets use. Against NRM 2020: 4010 Adelaide and Mount Lofty Ranges is split into
# 4011 Green Adelaide and 4012 Hills and Fleurieu (SA landscape boards), 4080 is renamed Limestone Coast
nrm = gpd.read_file('/vsizip/RAW/Zone_3_NRM_2023/NRM_regions_2023.zip/Natural_Resource_Management_(NRM)_Regions_2023.shp')
zone, n_filled = burn(nrm, 'NRM_ID')
lookup = (nrm.groupby('NRM_ID')[['NRM_REGION', 'STATE']].first()
          .rename(columns={'NRM_REGION': 'name', 'STATE': 'state'}).rename_axis('code'))
left_out = why_left_out(nrm, 'NRM_ID', 'NRM_ID', 'NRM_REGION', zone)
save_zone('zone_3_NRM_2023', zone, lookup, 'Natural Resource Management regions (DCCEEW, 2023)', left_out)
report('zone_3_NRM_2023', zone, n_filled, lookup, left_out)


# ------------ 4. IBRA 7.1 regions (DCCEEW, 2024) --------------

# The IBRA code is letters (e.g. 'ARC'), kept as the code in the .nc. The burn and the .tif need whole numbers: each
# region is numbered 1 to n in code order, kept in the lookup as `tif_number`
ibra = gpd.read_file('/vsizip/RAW/Zone_4_IBRA7.1_regions/IBRA7.1_regions.zip/Interim_Biogeographic_Regionalisation_for_Australia_(IBRA)_Version_7.1_(Regions).shp')
ibra_codes = sorted(ibra['REG_CODE_7'].unique())
ibra['tif_number'] = ibra['REG_CODE_7'].map({letters: number + 1 for number, letters in enumerate(ibra_codes)})
zone, n_filled = burn(ibra, 'tif_number')
lookup = (ibra.groupby('REG_CODE_7')[['REG_NAME_7', 'tif_number']].first()
          .rename(columns={'REG_NAME_7': 'name'}).rename_axis('code'))
left_out = why_left_out(ibra, 'tif_number', 'REG_CODE_7', 'REG_NAME_7', zone)
save_zone('zone_4_IBRA7.1_regions', zone, lookup, 'IBRA 7.1 bioregions (DCCEEW)', left_out)
report('zone_4_IBRA7.1_regions', zone, n_filled, lookup, left_out)


# ------------ 5. IBRA 7.1 subregions (DCCEEW, 2024) --------------

# As the regions: the letter code (e.g. 'ARC01') in the .nc, `tif_number` 1 to n in code order for the .tif; the
# lookup also keeps the parent region's code
ibra_sub = gpd.read_file('/vsizip/RAW/Zone_5_IBRA7.1_subregions/IBRA7.1_subregions.zip/IBRA7_subregions.shp')
sub_codes = sorted(ibra_sub['SUB_CODE_7'].unique())
ibra_sub['tif_number'] = ibra_sub['SUB_CODE_7'].map({letters: number + 1 for number, letters in enumerate(sub_codes)})
zone, n_filled = burn(ibra_sub, 'tif_number')
lookup = (ibra_sub.groupby('SUB_CODE_7')[['SUB_NAME_7', 'REG_CODE_7', 'tif_number']].first()
          .rename(columns={'SUB_NAME_7': 'name', 'REG_CODE_7': 'ibra_code'}).rename_axis('code'))
left_out = why_left_out(ibra_sub, 'tif_number', 'SUB_CODE_7', 'SUB_NAME_7', zone)
save_zone('zone_5_IBRA7.1_subregions', zone, lookup, 'IBRA 7.1 subregions (DCCEEW)', left_out)
report('zone_5_IBRA7.1_subregions', zone, n_filled, lookup, left_out)


# ------------ 6. Drainage divisions (BoM Geofabric V3.3) --------------

# The code is BoM's HydroID (one per division); two names respelt as LUTO spells them. BoM's DivNumber ('1', '2a', ...)
# is kept in the lookup
geofabric = '/vsizip/RAW/Zone_6_Drainage_divisions_Geofabric_V3.3/HR_Regions_GDB_V3_3.zip/HR_Regions_GDB/HR_Regions.gdb'
divisions = gpd.read_file(geofabric, layer='AWRADrainageDivision')
divisions['name'] = divisions['Division'].replace({'South East Coast (VICTORIA)': 'South East Coast (Victoria)',
                                                   'Tanami -Timor Sea Coast': 'Tanami-Timor Sea Coast'})
zone, n_filled = burn(divisions, 'HydroID')
lookup = divisions.set_index('HydroID').rename_axis('code')[['name', 'DivNumber']].rename(columns={'DivNumber': 'division_number'})
left_out = why_left_out(divisions, 'HydroID', 'HydroID', 'name', zone)
save_zone('zone_6_drainage_divisions', zone, lookup, 'Drainage divisions (BoM Geofabric V3.3)', left_out)
report('zone_6_drainage_divisions', zone, n_filled, lookup, left_out)


# ------------ 7. River regions (BoM Geofabric V3.3) --------------

# The code is BoM's HydroID (one per region; RivRegNum restarts in every division, so it is not unique). V3.3 has 219
# regions (V3.2: 218; new: JACKY JACKY CREEK). Join other data to these regions by HydroID or name, never by LUTO's old 1..218
geofabric = '/vsizip/RAW/Zone_7_River_regions_Geofabric_V3.3/HR_Regions_GDB_V3_3.zip/HR_Regions_GDB/HR_Regions.gdb'
rivers = gpd.read_file(geofabric, layer='RiverRegion')
zone, n_filled = burn(rivers, 'HydroID')
lookup = (rivers.set_index('HydroID').rename_axis('code')[['RivRegName', 'Division', 'RivRegNum']]
          .rename(columns={'RivRegName': 'name', 'Division': 'division', 'RivRegNum': 'number_in_division'}))
left_out = why_left_out(rivers, 'HydroID', 'HydroID', 'RivRegName', zone)
save_zone('zone_7_river_regions', zone, lookup, 'River regions (BoM Geofabric V3.3)', left_out)
report('zone_7_river_regions', zone, n_filled, lookup, left_out)


# ------------ 8. ABARES farm survey (AAGIS) regions --------------

aagis = gpd.read_file('/vsizip/RAW/Zone_8_ABARES_AAGIS_regions/aagis_asgs16v1_g5a.shp_.zip/aagis_asgs16v1_g5a.shp')
zone, n_filled = burn(aagis, 'aagis')
lookup = aagis.groupby('aagis')[['name', 'zone']].first().rename(columns={'zone': 'farm_zone'}).rename_axis('code')
left_out = why_left_out(aagis, 'aagis', 'aagis', 'name', zone)
save_zone('zone_8_ABARES_AAGIS_regions', zone, lookup, 'ABARES farm survey (AAGIS) regions', left_out)
report('zone_8_ABARES_AAGIS_regions', zone, n_filled, lookup, left_out)


# ------------ 9. LGA (ABS ASGS, 2025) --------------

# The latest LGA release; in GDA2020 (reprojected to the grid's CRS in burn)
lga = gpd.read_file('/vsizip/RAW/Zone_9_LGA_2025/LGA_2025_AUST_GDA2020.zip/LGA_2025_AUST_GDA2020.shp')
lga = lga[lga.geometry.notna()].assign(code=lambda df: df['LGA_CODE25'].astype(int))
# The LGAs of Other Territories are removed before the burn: Jervis Bay's cells take the nearest LGA
other_territories = lga['STE_CODE21'] == '9'
zone, n_filled = burn(lga[~other_territories], 'code')
lookup = (lga.set_index('code')[['LGA_NAME25', 'STE_CODE21']]
          .rename(columns={'LGA_NAME25': 'name', 'STE_CODE21': 'state_code'}).astype({'state_code': int}))
left_out = why_left_out(lga, 'code', 'code', 'LGA_NAME25', zone, other_territories)
save_zone('zone_9_LGA_2025', zone, lookup, 'Local Government Areas (ABS, 2025)', left_out)
report('zone_9_LGA_2025', zone, n_filled, lookup, left_out)


# ------------ 10. Irrigation areas (AIA v1A) --------------

# Presence / absence: 1 if the cell's centre is inside an irrigation area, 2 otherwise (no nearest fill). The file has no
# projection; it is in degrees and is read as GDA94, as the 2010 build did
irrigation = gpd.read_file('/vsizip/RAW/Zone_10_Irrigation_areas_AIA/aia__r9ab__00211a02e_sgeo___.zip/irrv1ac.shp')
irrigation = irrigation.set_crs('EPSG:4283').assign(inside=1)
inside, _ = burn(irrigation, 'inside', fill_nearest=False)
zone = np.where(is_cell, np.where(inside == 1, 1, 2), 0)
lookup = pd.DataFrame({'name': ['inside an irrigation area', 'outside']}, index=pd.Index([1, 2], name='code'))
left_out = pd.DataFrame(columns=['code', 'name', 'reason'])      # presence / absence: nothing to leave out
save_zone('zone_10_irrigation_areas', zone, lookup, 'Australian Irrigation Areas v1A', left_out)
report('zone_10_irrigation_areas', zone, 0, lookup, left_out)
