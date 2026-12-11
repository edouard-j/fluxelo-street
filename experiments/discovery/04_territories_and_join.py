"""Discovery 04 - polygones des territoires (OSM Nominatim) + jointure points reseau <-> lignes reseau_mnt."""
import sys, json, time, pathlib, math
import pandas as pd, numpy as np, geopandas as gpd, pyogrio, requests
from shapely.geometry import shape, Point
from shapely.ops import unary_union

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 60)
D, CACHE = pathlib.Path("tmja_rhone"), pathlib.Path("cache")
UA = {"User-Agent": "tmja-poc-discovery/0.1 (internal research, local use)"}

def territory(name, query, want):
    f = CACHE / f"territory_{name}.geojson"
    if not f.exists():
        r = requests.get("https://nominatim.openstreetmap.org/search", params={"q": query, "format": "jsonv2", "polygon_geojson": 1, "limit": 5, "countrycodes": "fr"}, headers=UA, timeout=30)
        r.raise_for_status(); res = r.json(); time.sleep(1.2)
        for x in res: print("   cand:", x["osm_type"], x["osm_id"], x["category"], x["type"], x["display_name"][:80], x["geojson"]["type"])
        pick = next(x for x in res if want(x))
        f.write_text(json.dumps(pick["geojson"]), encoding="utf-8")
        print("  ->", name, "OSM", pick["osm_type"], pick["osm_id"], pick["display_name"][:90])
    g = shape(json.loads(f.read_text(encoding="utf-8")))
    return gpd.GeoSeries([g], crs=4326).to_crs(2154).iloc[0]

T = {
  "villefranche": territory("villefranche", "Villefranche-sur-Saône, Rhône, France", lambda x: x["category"] == "boundary" and x["geojson"]["type"] in ("Polygon", "MultiPolygon")),
  "lyon_metropole": territory("lyon_metropole", "Métropole de Lyon, France", lambda x: x["category"] == "boundary" and x["geojson"]["type"] in ("Polygon", "MultiPolygon")),
}
for k, g in T.items(): print(k, "area km2 = %.1f" % (g.area / 1e6), "bounds", [round(v) for v in g.bounds])

csv = pd.read_csv(D / "trafics_fluxelo_fr_emt2307_v2_2s.csv", dtype={"emprise": str, "dep": str})
csv["tmja2"] = np.maximum(csv["s12_tmja"], csv["2s_tmja"])
bands = [0, 150, 500, 1000, 2000, 5000, 10000, 20000, 1e9]
out = {}
for k, g in T.items():
    pts = pyogrio.read_dataframe(D / "reseau.gpkg", layer="reseau", bbox=tuple(g.bounds), fid_as_index=True)
    pts = pts[pts.within(g)].merge(csv, on="count_id", how="left")
    out[k] = pts
    print(f"\n==== {k}: points reseau={len(pts)}, avec TMJA={pts.tmja2.notna().sum()}, nommes={pts.routename.notna().sum()}")
    print(pts.groupby(pd.cut(pts.tmja2, bands)).agg(n=("tmja2", "size"), nom=("routename", lambda s: s.notna().mean()), Lmed=("length_seg", "median")).T)
    cand = pts[(pts.tmja2 >= 1000) & pts.routename.notna() & (pts.length_seg >= 120)]
    print(f"   candidats bruts (TMJA2s>=1000, nom, L>=120m): {len(cand)}  | noms de rues distincts: {cand.routename.nunique()}")
    pts.to_pickle(CACHE / f"pts_{k}.pkl")

