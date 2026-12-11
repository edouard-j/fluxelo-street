"""Discovery 05 - relation exacte point 'reseau' <-> ligne 'reseau_mnt' (Villefranche) + doublons d'id."""
import sys, json, pathlib, math
import pandas as pd, numpy as np, geopandas as gpd, pyogrio
from shapely.geometry import shape

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 60)
D, CACHE = pathlib.Path("tmja_rhone"), pathlib.Path("cache")
g = gpd.GeoSeries([shape(json.loads((CACHE / "territory_villefranche.geojson").read_text(encoding="utf-8")))], crs=4326).to_crs(2154).iloc[0]

pts = pd.read_pickle(CACHE / "pts_villefranche.pkl")
pts = gpd.GeoDataFrame(pts, geometry="geometry", crs=2154).rename(columns={"id": "pt_fid"}).reset_index(drop=True)
lines = pyogrio.read_dataframe(D / "reseau_mnt.gpkg", layer="reseau_mnt", bbox=tuple(g.bounds), fid_as_index=True).reset_index().rename(columns={"fid": "ln_fid", "id": "mnt_id"})
lines["ln_len"] = lines.length

print("lignes bbox:", len(lines), "| id dupliques (lignes concernees):", lines.mnt_id.duplicated(keep=False).sum(), "| ids distincts dupliques:", lines.mnt_id[lines.mnt_id.duplicated()].nunique())
dup = lines[lines.mnt_id.duplicated(keep=False)].sort_values("mnt_id")
print(dup[["ln_fid", "mnt_id", "frc", "ft_lanes", "tf_lanes", "ft_speed", "ln_len"]].head(10))
same_geom = dup.groupby("mnt_id").geometry.apply(lambda s: s.apply(lambda x: x.wkb_hex).nunique() == 1)
print("part des ids dupliques dont geometries identiques:", same_geom.mean())

j = gpd.sjoin_nearest(pts, lines[["ln_fid", "mnt_id", "frc", "net2class", "ft_lanes", "tf_lanes", "ft_speed", "tf_speed", "ln_len", "geometry"]], how="left", distance_col="dist")
print("\npoints:", len(pts), "-> apres sjoin_nearest:", len(j), "ex-aequo:", len(j) - len(pts))
tie = j[j.pt_fid.duplicated(keep=False)]
print("exemples ex-aequo:\n", tie[["pt_fid", "count_id", "routename", "length_seg", "ln_fid", "ln_len", "dist"]].head(6))
j = j.drop_duplicates("pt_fid").reset_index(drop=True)
L = lines.set_index("ln_fid").loc[j.ln_fid]
frac = np.array([l.project(p, normalized=True) for l, p in zip(L.geometry.values, j.geometry.values)])
print("\nposition du point le long de la ligne (0=debut,1=fin):\n", pd.Series(frac).describe(percentiles=[.05, .25, .5, .75, .95]))
print("part |frac-0.5|<=0.02:", (np.abs(frac - 0.5) <= 0.02).mean())
print("part |ln_len - length_seg|<=1m:", ((j.ln_len - j.length_seg).abs() <= 1).mean(), "| <=3m:", ((j.ln_len - j.length_seg).abs() <= 3).mean())
print("ecart de longueur (ln_len-length_seg) quantiles:\n", (j.ln_len - j.length_seg).describe(percentiles=[.01, .05, .5, .95, .99]))

def heading(line, s):
    a, b = line.interpolate(max(s - 5, 0)), line.interpolate(min(s + 5, line.length))
    return math.degrees(math.atan2(b.x - a.x, b.y - a.y)) % 360
hd = np.array([heading(l, f * l.length) for l, f in zip(L.geometry.values, frac)])
d = (hd - j.azimut_s1.values) % 360
print("\nazimut ligne(local) - azimut_s1 (mod 360), valeurs proches de 0 ou 180:")
print(pd.Series(np.round(np.minimum(d % 180, 180 - d % 180))).describe(percentiles=[.5, .9, .99]))
print("part ou d proche de 0 (+-10):", ((d <= 10) | (d >= 350)).mean(), "| proche de 180 (+-10):", (np.abs(d - 180) <= 10).mean())
print("\nsens vs (d proche 0 / 180):")
tmp = pd.DataFrame({"sens": j.sens.fillna(0), "same": ((d <= 10) | (d >= 350)), "opp": (np.abs(d - 180) <= 10)})
print(tmp.groupby("sens")[["same", "opp"]].mean())
print("\nfrc x fow:\n", pd.crosstab(j.frc, j.fow))
print("\nlanes (ft,tf):\n", pd.crosstab(j.ft_lanes.fillna(-1), j.tf_lanes.fillna(-1)))
j.drop(columns="geometry").to_pickle(CACHE / "join_villefranche_check.pkl")

