# Flood depth maps

Three Python scripts that turn HEC-RAS results into a maximum-depth map (a PNG image). They were written for the
2026-11-03 staff meeting and are a candidate figure for the review report.

| Script | Input | How depth is worked out |
|---|---|---|
| `map2d.py` | A 2D plan results HDF | Maximum water surface minus each cell's minimum elevation; cells with less than 0.5 ft are left dry. |
| `map1d.py` | A 1D steady plan results HDF and one or two terrain rasters | The water surface at each cross section (profile `01%_ACE`), interpolated along the river centerline onto the terrain. |
| `map1d_ble.py` | A TWDB/FEMA Base Level Engineering 1D model: the `.g01` geometry, the delivered `XsOutData.txt`, and a terrain raster | As for `map1d.py`, with water surfaces read from `XsOutData.txt`. |

Usage:

```bash
python map2d.py <plan.hdf> <out.png> [--no-basemap]
python map1d.py <plan.hdf> <out.png> <terrain1.tif> [<terrain2.tif>]
python map1d_ble.py <model.g01> <XsOutData.txt> <terrain.tif> <out.png> <profile> <title>
```

They need `h5py`, `numpy`, `matplotlib` and `pyproj`; the 1D scripts also need `rasterio`, `scipy` and `shapely`.

## The staff-meeting maps

The images are not committed. Two of the three show TWDB test models that were shared privately.

| Image | Data | Public? |
|---|---|---|
| flood_2d_ex_1pct.png | TWDB test model SwissAlpine_2D (Travis County), 1% AEP | No: shared privately by TWDB for testing |
| flood_1d_wyc_t03_1pct.png | TWDB test model WYC_T03 (West Yegua Creek Tributary 03, Bastrop FIF), 1% AEP | No: shared privately by TWDB for testing |
| flood_1d_steele_creek_1pct.png | Steele Creek 1D BLE model from TWDB Flood Science Data `BLE_Delivered/12070103` (FEMA Risk MAP, 2021) with USGS 3DEP terrain | Yes |
