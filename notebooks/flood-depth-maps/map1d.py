"""Approximate RAS-Mapper style inundation map for a 1D steady HEC-RAS plan: per-cross-section WSE
interpolated along the river centerline onto the model terrain. PNG for a slide."""
import sys, h5py, numpy as np, rasterio, pyproj
from rasterio.merge import merge
from rasterio.features import rasterize
from scipy.spatial import cKDTree
from scipy import ndimage
from shapely.geometry import Polygon, LineString, MultiPoint
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize, LightSource

plan_hdf, out = sys.argv[1], sys.argv[2]
terrains = sys.argv[3:5]
PROFILE = "01%_ACE"
RES = 6.0  # ft; terrain is 3 ft, coarsen for speed

f = h5py.File(plan_hdf, "r")
info = f["Plan Data/Plan Information"].attrs
xs = f["Geometry/Cross Sections"]
attrs = xs["Attributes"][:]
pinfo = xs["Polyline Info"][:]; ppts = xs["Polyline Points"][:]
cut = [ppts[s:s+n] for s, n, *_ in pinfo]
cl = f["Geometry/River Centerlines/Polyline Points"][:]
sp = f["Results/Steady/Output/Output Blocks/Base Output/Steady Profiles"]
names = [p.decode().strip() for p in sp["Profile Names"][:]]
wse = sp["Cross Sections/Water Surface"][names.index(PROFILE)]

# arc length along the centerline, and each cross section's station on it
seg = np.hypot(*np.diff(cl, axis=0).T); arc = np.concatenate([[0], np.cumsum(seg)])
tree_cl = cKDTree(cl)
def xs_station(line):
    L = LineString(line); C = LineString(cl)
    p = L.intersection(C)
    if p.is_empty:  # fall back to the cut-line point nearest the centerline
        d, i = tree_cl.query(line); j = int(np.argmin(d)); return arc[i[j]]
    p = p.geoms[0] if hasattr(p, "geoms") else p
    _, i = tree_cl.query([p.x, p.y]); return arc[i]
st = np.array([xs_station(c) for c in cut])
order = np.argsort(st); st_s, wse_s = st[order], wse[order]

# terrain window around the cross sections
allpts = np.vstack(cut); pad = 150
bounds = (allpts[:, 0].min() - pad, allpts[:, 1].min() - pad, allpts[:, 0].max() + pad, allpts[:, 1].max() + pad)
srcs = [rasterio.open(t) for t in terrains]
dem, tr = merge(srcs, bounds=bounds, res=RES, nodata=-9999.0)
dem = dem[0].astype("float32"); dem[dem <= -9998] = np.nan
H, W = dem.shape
cols, rows = np.meshgrid(np.arange(W), np.arange(H))
X = tr.c + (cols + 0.5) * tr.a; Y = tr.f + (rows + 0.5) * tr.e

# WSE surface: nearest centerline vertex -> station -> interpolated WSE
_, idx = tree_cl.query(np.column_stack([X.ravel(), Y.ravel()]))
wse_grid = np.interp(arc[idx], st_s, wse_s).reshape(H, W)
depth = wse_grid - dem

# corridor between consecutive cross sections (hull of each pair of cut lines)
quads = [MultiPoint(np.vstack([cut[order[i]], cut[order[i+1]]])).convex_hull for i in range(len(order) - 1)]
corridor = rasterize([(q, 1) for q in quads], out_shape=(H, W), transform=tr, fill=0, dtype="uint8").astype(bool)
wet = corridor & np.isfinite(depth) & (depth > 0.0)
# keep only water connected to the channel
lab, n = ndimage.label(wet)
cl_rc = ((cl[:, 1] - tr.f) / tr.e).astype(int), ((cl[:, 0] - tr.c) / tr.a).astype(int)
ok = (cl_rc[0] >= 0) & (cl_rc[0] < H) & (cl_rc[1] >= 0) & (cl_rc[1] < W)
keep = np.unique(lab[cl_rc[0][ok], cl_rc[1][ok]]); keep = keep[keep > 0]
wet &= np.isin(lab, keep)
depth_m = np.where(wet, depth, np.nan)

# figure
to3857 = pyproj.Transformer.from_crs(2277, 3857, always_xy=True)
cmap = LinearSegmentedColormap.from_list("depth", ["#d6e6f5", "#7fb3e0", "#2f7bc4", "#1b4f8f", "#0d2b52"])
vmax = float(np.nanpercentile(depth_m, 99)); norm = Normalize(0, vmax)
ls = LightSource(azdeg=315, altdeg=45)
hs = ls.hillshade(np.nan_to_num(dem, nan=np.nanmean(dem)), vert_exag=2, dx=RES, dy=RES)
ext = (tr.c, tr.c + W * tr.a, tr.f + H * tr.e, tr.f)
fig, ax = plt.subplots(figsize=(6.5, 11), dpi=200)
ax.imshow(hs, cmap="gray", extent=ext, alpha=0.55, vmin=0, vmax=1)
im = ax.imshow(depth_m, cmap=cmap, norm=norm, extent=ext, alpha=0.95)
for c in cut: ax.plot(c[:, 0], c[:, 1], color="#444", lw=0.5, alpha=0.8)
ax.plot(cl[:, 0], cl[:, 1], color="#1b2a41", lw=0.6, alpha=0.6)
ax.set_xlim(bounds[0], bounds[2]); ax.set_ylim(bounds[1], bounds[3]); ax.set_aspect("equal"); ax.set_axis_off()
cax = ax.inset_axes([1.04, 0.30, 0.06, 0.40]); cb = fig.colorbar(im, cax=cax, extend="max"); cb.set_label("Depth (ft)", color="#333"); cb.ax.tick_params(colors="#333")
ax.set_title("West Yegua Creek Tributary 03\n1% AEP existing conditions · 1D HEC-RAS 6.0", loc="left", fontsize=10.5, color="#222", pad=8)
ax.text(0, -0.006, f"Project {info['Project Title'].decode()} · plan {info['Plan Filename'].decode()} · {len(cut)} cross sections\nWSE interpolated onto 3-ft terrain · run on DYNAMO VM dynamo02",
        transform=ax.transAxes, fontsize=7, color="#555", va="top")
fig.savefig(out, bbox_inches="tight", facecolor="white")
print("wrote", out, "| grid", dem.shape, "| wet px", int(wet.sum()), "| vmax", round(vmax, 1), "| stations", st_s.round(0)[:5], "...")
