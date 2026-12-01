"""Max-depth map of a HEC-RAS 2D plan result HDF (Texas State Plane feet) -> PNG for a slide."""
import sys, h5py, numpy as np, pyproj
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize

src, out = sys.argv[1], sys.argv[2]
basemap = "--no-basemap" not in sys.argv
f = h5py.File(src, "r")
area = [k for k in f["Geometry/2D Flow Areas"] if isinstance(f["Geometry/2D Flow Areas"][k], h5py.Group)][0]
g = f[f"Geometry/2D Flow Areas/{area}"]
fp_idx = g["Cells FacePoint Indexes"][:]; fp = g["FacePoints Coordinate"][:]
zmin = g["Cells Minimum Elevation"][:]
mws = f[f"Results/Unsteady/Output/Output Blocks/Base Output/Summary Output/2D Flow Areas/{area}/Maximum Water Surface"][0]
info = f["Plan Data/Plan Information"].attrs
depth = mws - zmin
wet = np.isfinite(depth) & (depth >= 0.5)

crs = pyproj.CRS.from_wkt(f.attrs["Projection"].decode())
to3857 = pyproj.Transformer.from_crs(crs, 3857, always_xy=True)
fx, fy = to3857.transform(fp[:, 0], fp[:, 1])
fpm = np.column_stack([fx, fy])

polys = [fpm[row[row >= 0]] for row in fp_idx[wet]]
vals = depth[wet]

# single-hue sequential ramp, light -> dark (dataviz rule: one hue for magnitude)
cmap = LinearSegmentedColormap.from_list("depth", ["#d6e6f5", "#7fb3e0", "#2f7bc4", "#1b4f8f", "#0d2b52"])
norm = Normalize(vmin=0.5, vmax=min(float(np.percentile(vals, 99)), 15.0))

fig, ax = plt.subplots(figsize=(10, 7.2), dpi=200)
pc = PolyCollection(polys, array=vals, cmap=cmap, norm=norm, edgecolors="none", linewidths=0, alpha=0.92)
ax.add_collection(pc)
# perimeter outline
per = g["Perimeter"][:]; px, py = to3857.transform(per[:, 0], per[:, 1])
ax.plot(px, py, color="#3a3a3a", lw=0.8, ls="--", alpha=0.7)
pad = 300
ax.set_xlim(fx.min() - pad, fx.max() + pad); ax.set_ylim(fy.min() - pad, fy.max() + pad)
ax.set_aspect("equal"); ax.set_axis_off()
if basemap:
    try:
        import contextily as cx
        cx.add_basemap(ax, source=cx.providers.Esri.WorldGrayCanvas, crs="EPSG:3857", zoom=14, attribution="Basemap: Esri")
    except Exception as e:
        print("basemap skipped:", e)
cb = fig.colorbar(pc, ax=ax, fraction=0.03, pad=0.01, extend="max")
cb.set_label("Maximum depth (ft)", color="#333"); cb.ax.tick_params(colors="#333")
import re as _re
pv = f["Plan Data/Plan Information"].attrs.get("Program Version", b"").decode() if "Program Version" in f["Plan Data/Plan Information"].attrs else ""
title = f"HEC-RAS 2D test model · {info['Plan Title'].decode()} (1% AEP, existing conditions) · maximum flood depth"
ax.set_title(title, loc="left", fontsize=13, color="#222", pad=8)
ax.text(0.0, -0.01, f"Project {info['Project Title'].decode()} · plan {info['Plan Filename'].decode()} · flow {info['Flow Title'].decode()} · computed on DYNAMO VM dynamo02 · {wet.sum():,} of {depth.size:,} cells ≥ 0.5 ft",
        transform=ax.transAxes, fontsize=8, color="#555", va="top")
fig.savefig(out, bbox_inches="tight", facecolor="white")
print("wrote", out, "| wet cells:", int(wet.sum()), "| depth p50/p99:", np.percentile(vals, [50, 99]).round(2))
