# Deconstructed Notebooks

This directory contains notebooks or notebook fragments that expose individual processing steps. They are the bridge between exploratory analysis and reusable load-balancer behavior.

Each notebook should state its inputs, outputs, assumptions, and the candidate reusable step it demonstrates.

## Steps

- `flood-depth-maps/` — maximum-depth maps from HEC-RAS results: 2D plan HDF (`map2d.py`), 1D plan HDF plus terrain (`map1d.py`), and a BLE 1D package with USGS 3DEP terrain (`map1d_ble.py`). Candidate step: a figure writer for the review report.
