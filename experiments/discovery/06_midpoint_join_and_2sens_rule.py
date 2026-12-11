"""Discovery 06 - (1) jointure exacte par milieu de ligne (Metropole de Lyon), (2) validation de la regle TMJA 2 sens via appariement des chaussees."""
import sys, json, pathlib
import pandas as pd, numpy as np, geopandas as gpd, pyogrio, shapely
from shapely.geometry import shape
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 60)
D, CACHE = pathlib.Path("tmja_rhone"), pathlib.Path("cache")
g = gpd.GeoSeries([shape(json.loads((CACHE / "territory_lyon_metropole.geojson").read_text(encoding="utf-8")))], crs=4326).to_crs(2154).iloc[0]
pts = gpd.GeoDataFrame(pd.read_pickle(CACHE / "pts_lyon_metropole.pkl"), geometry="geometry", crs=2154)
lines = pyogrio.read_dataframe(D / "reseau_mnt.gpkg", layer="reseau_mnt", bbox=tuple(g.bounds), fid_as_index=True).reset_index().rename(columns={"fid": "ln_fid", "id": "mnt_id"})
print("lignes lues:", len(lines), "| doublons exacts (mnt_id):", lines.mnt_id.duplicated().sum())
lines = lines.drop_duplicates("mnt_id").reset_index(drop=True)
mid = shapely.line_interpolate_point(lines.geometry.values, 0.5, normalized=True)
key = lambda x, y: (np.round(x * 100).astype("int64") * 10**9 + np.round(y * 100).astype("int64"))
lines["k"] = key(shapely.get_x(mid), shapely.get_y(mid))
pts["k"] = key(pts.geometry.x.values, pts.geometry.y.values)
print("cles points uniques:", pts.k.is_unique, "| cles lignes uniques:", lines.k.is_unique)
m = pts.merge(lines.drop(columns="geometry").assign(geom_line=lines.geometry), on="k", how="left", indicator=True)
print("jointure par milieu:", m._merge.value_counts().to_dict())
m = gpd.GeoDataFrame(m[m._merge == "both"], geometry="geom_line", crs=2154)
print("part avec TMJA:", m.tmja2.notna().mean())

# --- coherence sens/lanes vs s1/s2
m["ft"] = m.ft_lanes.fillna(0) > 0; m["tf"] = m.tf_lanes.fillna(0) > 0
print("\ncrosstab (ft_lanes>0, tf_lanes>0) x (s1>0, s2>0):")
print(pd.crosstab([m.ft, m.tf], [m.s1_tmja > 0, m.s2_tmja > 0]))

# --- appariement des chaussees (arcs a sens unique, 2s_tmja>0)
d = m[(m["2s_tmja"] > 0)].copy()
d["onew"] = d.ft ^ d.tf
d = d[d.onew].copy()
def travel_heading(row_geom, ft):
    a = shapely.get_coordinates(row_geom)
    p0, p1 = (a[0], a[-1]) if ft else (a[-1], a[0])
    return np.degrees(np.arctan2(p1[0] - p0[0], p1[1] - p0[1])) % 360
d["hd"] = [travel_heading(gm, ft) for gm, ft in zip(d.geom_line.values, d.ft.values)]
mx = shapely.line_interpolate_point(d.geom_line.values, 0.5, normalized=True)
XY = np.c_[shapely.get_x(mx), shapely.get_y(mx)]
tree = cKDTree(XY)
res = []
for i, (xy, h) in enumerate(zip(XY, d.hd.values)):
    for jx in tree.query_ball_point(xy, 70):
        if jx == i: continue
        dh = (d.hd.values[jx] - h) % 360
        if 150 <= dh <= 210: res.append((i, jx, np.hypot(*(XY[jx] - xy)))); 
pr = pd.DataFrame(res, columns=["i", "j", "dist"]).sort_values("dist").drop_duplicates("i")
pr = pr[pr.i < pr.j] if False else pr
A, B = d.iloc[pr.i.values], d.iloc[pr.j.values]
r1 = A["2s_tmja"].values / (A.s12_tmja.values + B.s12_tmja.values)
r2 = A["2s_tmja"].values / np.maximum(B["2s_tmja"].values, 1)
print(f"\narcs sens unique avec 2s>0: {len(d)} | apparies (chaussee opposee < 70 m): {len(pr)}")
print("2s_A / (s12_A + s12_B)  -> quantiles:\n", pd.Series(r1).describe(percentiles=[.05, .25, .5, .75, .95]))
print("2s_A / 2s_B -> quantiles:\n", pd.Series(r2).describe(percentiles=[.05, .25, .5, .75, .95]))
print("part |2s_A-(s12_A+s12_B)| <= 5% :", (np.abs(r1 - 1) <= .05).mean(), "| <=15% :", (np.abs(r1 - 1) <= .15).mean())
bad = pd.DataFrame({"name": A.routename.values, "fow": A.fow.values, "s12A": A.s12_tmja.values, "s12B": B.s12_tmja.values, "2sA": A["2s_tmja"].values, "2sB": B["2s_tmja"].values, "r1": r1, "dist": pr.dist.values})
print("\nplus gros ecarts r1:\n", bad.sort_values("r1", ascending=False).head(8))
print("\nplus petits r1:\n", bad.sort_values("r1").head(5))
m.drop(columns=["geom_line"]).to_pickle(CACHE / "lyon_pts_lines_attrs.pkl")
m[["count_id", "geom_line"]].rename(columns={"geom_line": "geometry"}).to_pickle(CACHE / "lyon_lines_geom.pkl")
