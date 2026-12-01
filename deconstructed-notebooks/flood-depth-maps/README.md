# Flood depth maps (staff meeting 2026-11-03 figures)

Three scripts that turn HEC-RAS results into maximum-depth map PNGs. The rendered images are not committed: the two TWDB test-model maps are private, so all three live in `run-outputs/staff-meeting-2026-11-03/` (git-ignored). Inputs come from the DYNAMO VMs (plan HDFs fetched over WinRM) and public terrain; see `.wolf/cerebrum.md` notes of 2026-11-03 for the HDF paths used.

| File | Data | Public? |
|---|---|---|
| flood_2d_ex_1pct.png | TWDB test model "SwissAlpine_2D" (Swiss Alpine Village, Travis Co.), 1% AEP, computed on dynamo02 | No. Shared privately by TWDB for testing. |
| flood_1d_wyc_t03_1pct.png | TWDB test model WYC_T03 (West Yegua Creek Trib 03, Bastrop FIF, Halff 2023), 1% AEP | No. Shared privately by TWDB for testing. |
| flood_1d_steele_creek_1pct.png | Steele Creek 1D BLE model from TWDB Flood Science Data `BLE_Delivered/12070103` (FEMA Risk MAP, Compass JV 2021) + USGS 3DEP terrain | Yes. |

Scripts: `map2d.py` (2D plan HDF -> max depth), `map1d.py` (1D plan HDF + terrain), `map1d_ble.py` (BLE .g01 + XsOutData.txt + 3DEP DEM).
