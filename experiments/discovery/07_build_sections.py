"""Discovery 07 - construit cache/sections_<territoire>.pkl : 1 ligne par arc, TMJA 2 sens, geometrie, cap, lon/lat."""
import sys, json, pathlib, math
import pandas as pd, numpy as np, geopandas as gpd, pyogrio, shapely
from shapely.geometry import shape

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 60)
D, CACHE = pathlib.Path("tmja_rhone"), pathlib.Path("cache")
key = lambda x, y: (np.round(x * 100).astype("int64") * 10**9 + np.round(y * 100).astype("int64"))

def build(name):
    g = gpd.GeoSeries([shape(json.loads((CACHE / f"territory_{name}.geojson").read_text(encoding="utf-8")))], crs=4326).to_crs(2154).iloc[0]
    pts = pyogrio.read_dataframe(D / "reseau.gpkg", layer="reseau", bbox=tuple(g.bounds))
    pts = pts[pts.within(g)].copy()
    csv = pd.read_csv(D / "trafics_fluxelo_fr_emt2307_v2_2s.csv", dtype={"emprise": str, "dep": str}).drop(columns=["emprise", "dep"])
    pts = pts.merge(csv, on="count_id", how="inner")
    pts["tmja2"] = np.maximum(pts["s12_tmja"], pts["2s_tmja"])
    pts["tmja2_src"] = np.where(pts["2s_tmja"] > pts["s12_tmja"], "2s_tmja", "s12_tmja")
    ln = pyogrio.read_dataframe(D / "reseau_mnt.gpkg", layer="reseau_mnt", bbox=tuple(g.bounds)).rename(columns={"id": "mnt_id"})
    ln = ln.drop_duplicates("mnt_id").reset_index(drop=True)
    mid = shapely.line_interpolate_point(ln.geometry.values, 0.5, normalized=True)
    ln["k"] = key(shapely.get_x(mid), shapely.get_y(mid))
    pts["k"] = key(pts.geometry.x.values, pts.geometry.y.values)
    s = pts.rename(columns={"geometry": "pt"}).merge(ln.drop(columns=["emprise", "country"]), on="k", how="inner")
    s = gpd.GeoDataFrame(s.drop(columns="pt"), geometry="geometry", crs=2154)
    mid = shapely.line_interpolate_point(s.geometry.values, 0.5, normalized=True)
    s["mx"], s["my"] = shapely.get_x(mid), shapely.get_y(mid)
    ll = gpd.GeoSeries(gpd.points_from_xy(s.mx, s.my), crs=2154).to_crs(4326)
    s["lon"], s["lat"] = ll.x.values, ll.y.values
    def bearing(line):
        L = line.length; a, b = line.interpolate(max(L / 2 - 10, 0)), line.interpolate(min(L / 2 + 10, L))
        return math.degrees(math.atan2(b.x - a.x, b.y - a.y)) % 360
    s["bearing"] = [bearing(l) for l in s.geometry.values]
    s["len_m"] = s.length
    print(f"{name}: arcs avec TMJA et geometrie = {len(s)}")
    s.to_pickle(CACHE / f"sections_{name}.pkl")
    return s

for n in ["villefranche", "lyon_metropole"]:
    s = build(n)
    ok = s[(s.fow.isin([1, 2, 3])) & s.routename.notna()]
    print("  fow 1-3 + nom:", len(ok))
    for L in (60, 100, 150, 200):
        print(f"  len>={L}m & tmja2>=500: {len(ok[(ok.len_m >= L) & (ok.tmja2 >= 500)])} | >=1000: {len(ok[(ok.len_m >= L) & (ok.tmja2 >= 1000)])} | noms distincts(>=1000): {ok[(ok.len_m >= L) & (ok.tmja2 >= 1000)].routename.nunique()}")

