"""Discovery 11 - Overpass : acces, tags utiles, appariement aux troncons Fluxelo (Villefranche), support de l'historique [date:]."""
import sys, json, pathlib, time, unicodedata, re
import numpy as np, pandas as pd, requests
from shapely.geometry import LineString, Point
from pyproj import Transformer

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 60)
CACHE = pathlib.Path("cache")
UA = {"User-Agent": "tmja-poc-discovery/0.1 (internal research, local use)", "Accept": "*/*"}
ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
T93 = Transformer.from_crs(4326, 2154, always_xy=True)
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", unicodedata.normalize("NFKD", str(s).lower()).encode("ascii", "ignore").decode()).strip()

def overpass(q, tag):
    f = CACHE / f"overpass_{tag}.json"
    if f.exists(): return json.loads(f.read_text(encoding="utf-8"))
    for ep in ENDPOINTS:
        try:
            t = time.time(); r = requests.post(ep, data={"data": q}, headers=UA, timeout=120)
            print(f"  {ep} -> HTTP {r.status_code} in {time.time()-t:.1f}s, {len(r.content)/1e6:.2f} MB")
            if r.status_code == 200:
                f.write_text(r.text, encoding="utf-8"); return r.json()
        except Exception as ex: print("  ERR", ep, type(ex).__name__, str(ex)[:100])
    return None

s = pd.read_pickle(CACHE / "sections_villefranche.pkl")
bb = (s.lat.min() - .005, s.lon.min() - .005, s.lat.max() + .005, s.lon.max() + .005)
bbs = ",".join(f"{v:.5f}" for v in bb)
print("bbox (s,w,n,e):", bbs)
now = overpass(f'[out:json][timeout:90];way["highway"]({bbs});out tags geom;', "villefranche_now")
print("OSM ways highway (maintenant):", len(now["elements"]) if now else None)
if now:
    w = pd.DataFrame([{**e["tags"], "osm_id": e["id"], "geom": LineString([T93.transform(p["lon"], p["lat"]) for p in e["geometry"]]) if len(e["geometry"]) > 1 else None} for e in now["elements"]]).dropna(subset=["geom"])
    for c in ["name", "lanes", "maxspeed", "oneway", "surface", "ref", "junction", "bridge", "tunnel", "cycleway", "bus", "sidewalk"]:
        if c not in w: w[c] = np.nan
    print("couverture tags (toutes voies):", {c: round(w[c].notna().mean(), 2) for c in ["name", "lanes", "maxspeed", "oneway", "surface", "ref", "bridge", "tunnel", "cycleway", "sidewalk"]})
    e = s[(s.fow.isin([1, 2, 3])) & s.routename.notna() & (s.len_m >= 100) & (s.tmja2 >= 500)].copy()
    from shapely import STRtree
    tree = STRtree(w.geom.values)
    rows = []
    for _, r in e.iterrows():
        mid = Point(r.mx, r.my); idx = tree.query(mid.buffer(15), predicate="intersects")
        best = None
        for i in idx:
            d = w.geom.values[i].distance(mid)
            if best is None or d < best[0]: best = (d, i)
        if best is None: rows.append(dict(name=r.routename, matched=False)); continue
        o = w.iloc[best[1]]
        rows.append(dict(name=r.routename, osm_name=o["name"], matched=True, dist=best[0], same_name=norm(r.routename) == norm(o["name"]) if isinstance(o["name"], str) else None,
                         highway=o["highway"], lanes=o["lanes"], maxspeed=o["maxspeed"], oneway=o["oneway"], tmja=r.tmja2, frc=r.frc, fow=r.fow))
    R = pd.DataFrame(rows)
    print(f"\nappariement geometrique (<=15 m du milieu) : {R.matched.mean():.0%} de {len(R)} troncons")
    M = R[R.matched]
    print("nom OSM == routename :", f"{M.same_name.fillna(False).mean():.0%}", "| nom OSM absent:", f"{M.osm_name.isna().mean():.0%}")
    print("tags dispo sur troncons apparies: lanes", f"{M.lanes.notna().mean():.0%}", "| maxspeed", f"{M.maxspeed.notna().mean():.0%}", "| oneway", f"{M.oneway.notna().mean():.0%}")
    print("highway OSM x frc Fluxelo:\n", pd.crosstab(M.highway, M.frc))
    print(M[~M.same_name.fillna(False).astype(bool)][["name", "osm_name", "dist", "highway"]].head(10))

old = overpass(f'[out:json][timeout:90][date:"2023-11-20T00:00:00Z"];way["highway"]({bbs});out tags;', "villefranche_2023")
print("\nOSM ways highway (2023-11-20):", len(old["elements"]) if old else None)
if old and now:
    a = {e["id"]: e["tags"] for e in old["elements"]}; b = {e["id"]: e["tags"] for e in now["elements"]}
    new_ids = set(b) - set(a); gone = set(a) - set(b)
    chg = [i for i in set(a) & set(b) if any(a[i].get(k) != b[i].get(k) for k in ("highway", "lanes", "oneway", "maxspeed", "name"))]
    print(f"  nouvelles voies: {len(new_ids)} | disparues: {len(gone)} | tags cle modifies: {len(chg)} | communes: {len(set(a)&set(b))}")

