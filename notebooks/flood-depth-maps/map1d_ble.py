"""Inundation map for a public TWDB/FEMA Base Level Engineering 1D HEC-RAS model: per-cross-section WSE from the
delivered XsOutData.txt, cut lines + centerline from the .g01, interpolated onto a USGS 3DEP terrain. PNG for a slide."""
import sys, re, numpy as np, rasterio
from scipy.spatial import cKDTree
from scipy import ndimage
from rasterio.features import rasterize
from shapely.geometry import LineString, MultiPoint
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize, LightSource

g01, xsout, dem_path, out, profile, title = sys.argv[1:7]
M2FT = 3.280839895

def fixed(lines):  # RAS writes XY blocks as 16-character fixed-width columns
    vals = []
    for ln in lines:
        ln = ln.rstrip("\r\n")
        vals += [float(ln[i:i+16]) for i in range(0, len(ln) - 15, 16) if ln[i:i+16].strip()]
    return vals

text = open(g01, encoding="utf8", errors="ignore").read().replace("\r", "")
lines = text.split("\n")
# centerline
i = next(k for k, ln in enumerate(lines) if ln.startswith("Reach XY="))
n = int(lines[i].split("=")[1]); block = []; k = i + 1
while len(block) < 2 * n: block += fixed([lines[k]]); k += 1
cl = np.array(block[:2 * n]).reshape(-1, 2)
# cross sections: station + cut line
cut, rs = [], []
for k, ln in enumerate(lines):
    if ln.startswith("Type RM Length L Ch R = 1 ,"):
        station = ln.split(",")[1].strip()
        j = next(m for m in range(k, k + 15) if lines[m].startswith("XS GIS Cut Line="))
        npts = int(lines[j].split("=")[1]); vals = []; m = j + 1
        while len(vals) < 2 * npts: vals += fixed([lines[m]]); m += 1
        cut.append(np.array(vals[:2 * npts]).reshape(-1, 2)); rs.append(station)
# water surface for the chosen profile
wse_by_rs = {}
for ln in open(xsout, encoding="utf8", errors="ignore"):
    p = ln.split()
    if len(p) > 6 and p[2] == profile:
        try: wse_by_rs[p[1]] = float(p[5])
        except ValueError: pass
keep = [i for i, s in enumerate(rs) if s in wse_by_rs]
cut = [cut[i] for i in keep]; wse = np.array([wse_by_rs[rs[i]] for i in keep])
print(f"{len(cut)} cross sections with {profile} WSE; centerline {len(cl)} pts")

# station of each cross section along the centerline
seg = np.hypot(*np.diff(cl, axis=0).T); arc = np.concatenate([[0], np.cumsum(seg)])
tree = cKDTree(cl); C = LineString(cl)
def station(line):
    p = LineString(line).intersection(C)
    if p.is_empty:
        d, idx = tree.query(line); return arc[idx[int(np.argmin(d))]]
    p = p.geoms[0] if hasattr(p, "geoms") else p
    return arc[tree.query([p.x, p.y])[1]]
st = np.array([station(c) for c in cut]); order = np.argsort(st); st_s, wse_s = st[order], wse[order]

# terrain (3DEP metres -> feet)
with rasterio.open(dem_path) as d:
    dem = d.read(1).astype("float32"); tr = d.transform
dem[dem <= -9000] = np.nan; dem *= M2FT
H, W = dem.shape
cols, rows = np.meshgrid(np.arange(W), np.arange(H))
X = tr.c + (cols + 0.5) * tr.a; Y = tr.f + (rows + 0.5) * tr.e
_, idx = tree.query(np.column_stack([X.ravel(), Y.ravel()]))
depth = np.interp(arc[idx], st_s, wse_s).reshape(H, W) - dem
quads = [MultiPoint(np.vstack([cut[order[i]], cut[order[i + 1]]])).convex_hull for i in range(len(order) - 1)]
corridor = rasterize([(q, 1) for q in quads], out_shape=(H, W), transform=tr, fill=0, dtype="uint8").astype(bool)
wet = corridor & np.isfinite(depth) & (depth > 0)
lab, _ = ndimage.label(wet)
r = ((cl[:, 1] - tr.f) / tr.e).astype(int); c = ((cl[:, 0] - tr.c) / tr.a).astype(int)
ok = (r >= 0) & (r < H) & (c >= 0) & (c < W)
ids = np.unique(lab[r[ok], c[ok]]); ids = ids[ids > 0]
wet &= np.isin(lab, ids); depth_m = np.where(wet, depth, np.nan)

cmap = LinearSegmentedColormap.from_list("depth", ["#d6e6f5", "#7fb3e0", "#2f7bc4", "#1b4f8f", "#0d2b52"])
vmax = float(np.nanpercentile(depth_m, 99)); norm = Normalize(0, vmax)
hs = LightSource(azdeg=315, altdeg=45).hillshade(np.nan_to_num(dem, nan=np.nanmean(dem)), vert_exag=3, dx=abs(tr.a), dy=abs(tr.e))
ext = (tr.c, tr.c + W * tr.a, tr.f + H * tr.e, tr.f)
allp = np.vstack(cut); pad = 1500
fig, ax = plt.subplots(figsize=(11, 8.5), dpi=200)
ax.imshow(hs, cmap="gray", extent=ext, alpha=0.5, vmin=0, vmax=1)
im = ax.imshow(depth_m, cmap=cmap, norm=norm, extent=ext, alpha=0.95)
for cc in cut: ax.plot(cc[:, 0], cc[:, 1], color="#444", lw=0.4, alpha=0.7)
ax.plot(cl[:, 0], cl[:, 1], color="#1b2a41", lw=0.5, alpha=0.6)
ax.set_xlim(allp[:, 0].min() - pad, allp[:, 0].max() + pad); ax.set_ylim(allp[:, 1].min() - pad, allp[:, 1].max() + pad)
ax.set_aspect("equal"); ax.set_axis_off()
cax = ax.inset_axes([1.02, 0.25, 0.025, 0.5]); cb = fig.colorbar(im, cax=cax, extend="max"); cb.set_label("Depth (ft)", color="#333"); cb.ax.tick_params(colors="#333")
ax.set_title(title, loc="left", fontsize=12, color="#222", pad=8)
ax.text(0, -0.01, f"{len(cut)} cross sections · {profile} profile · WSE from the delivered HEC-RAS results interpolated onto USGS 3DEP terrain\n"
        "Source: TWDB Flood Science Data, BLE_Delivered/12070103 (FEMA Risk MAP, Compass JV, 2021) · public data", transform=ax.transAxes, fontsize=8, color="#555", va="top")
fig.savefig(out, bbox_inches="tight", facecolor="white")
print("wrote", out, "| wet px", int(wet.sum()), "| vmax", round(vmax, 1), "| reach ft", round(st_s.max() - st_s.min()))
