"""Discovery 09 - rendement Panoramax (bbox autour du troncon, <3 ans) sur un echantillon aleatoire de troncons eligibles, par territoire."""
import sys, json, pathlib, time, collections
import numpy as np, pandas as pd, requests, shapely
from shapely.geometry import Point
from pyproj import Transformer

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 60)
CACHE = pathlib.Path("cache")
UA = {"User-Agent": "tmja-poc-discovery/0.1 (internal research, local use)"}
B, MIN_DT = "https://api.panoramax.xyz/api", "2023-11-20T00:00:00Z"
T_to_ll, T_to_l93 = Transformer.from_crs(2154, 4326, always_xy=True), Transformer.from_crs(4326, 2154, always_xy=True)
angdiff = lambda a, b: min((a - b) % 360, (b - a) % 360)

def search_line(line, margin=25):
    x0, y0, x1, y1 = line.buffer(margin).bounds
    (lo0, la0), (lo1, la1) = T_to_ll.transform(x0, y0), T_to_ll.transform(x1, y1)
    feats, url, params = [], B + "/search", {"bbox": f"{lo0},{la0},{lo1},{la1}", "datetime": MIN_DT + "/..", "limit": 200}
    for _ in range(3):
        r = requests.get(url, params=params, headers=UA, timeout=30); r.raise_for_status()
        j = r.json(); feats += j["features"]
        nxt = next((l["href"] for l in j.get("links", []) if l.get("rel") == "next"), None)
        if not nxt or len(feats) >= 600: break
        url, params = nxt, None
    return feats

def analyse(feats, line, bearing):
    rows = []
    for f in feats:
        p = f["properties"]; x, y = T_to_l93.transform(*f["geometry"]["coordinates"])
        fov = (p.get("pers:interior_orientation") or {}).get("field_of_view")
        d = line.distance(Point(x, y)); az = p.get("view:azimuth")
        rows.append(dict(id=f["id"], d=d, fov=fov, isflat=(fov is not None and fov < 359), az=az, dt=p.get("datetime", "")[:10], prod=p.get("geovisio:producer"),
                         aln=(angdiff(az % 180, bearing % 180) if az is not None else np.nan), acc=p.get("quality:horizontal_accuracy"), dens=p.get("panoramax:horizontal_pixel_density")))
    return pd.DataFrame(rows)

out = {}
for terr, nsamp in [("villefranche", 40), ("lyon_metropole", 40)]:
    s = pd.read_pickle(CACHE / f"sections_{terr}.pkl")
    e = s[(s.fow.isin([1, 2, 3])) & s.routename.notna() & (s.len_m >= 100) & (s.tmja2 >= 500)]
    smp = e.sample(min(nsamp, len(e)), random_state=7)
    res = []
    for _, row in smp.iterrows():
        try: feats = search_line(row.geometry)
        except Exception as ex: print("ERR", ex); continue
        df = analyse(feats, row.geometry, row.bearing)
        near = df[df.d <= 20] if len(df) else df
        flat_ok = near[near.isflat & (near.aln <= 30)] if len(near) else near
        any360 = near[~near.isflat] if len(near) else near
        res.append(dict(name=row.routename, tmja=row.tmja2, len=round(row.len_m), n_bbox=len(df), n_near=len(near), n_flat_near=int(near.isflat.sum()) if len(near) else 0,
                        n_flat_aligned=len(flat_ok), n_360_near=len(any360), yrs=sorted(set(near.dt.str[:4])) if len(near) else []))
        time.sleep(0.15)
    R = pd.DataFrame(res); out[terr] = R
    print(f"\n===== {terr}: {len(R)} troncons testes (eligibles={len(e)})")
    print("  >=1 photo (toute) a <=20 m  :", f"{(R.n_near > 0).mean():.0%}")
    print("  >=1 photo PLATE alignee<=30 :", f"{(R.n_flat_aligned > 0).mean():.0%}")
    print("  >=1 photo 360 a <=20 m      :", f"{(R.n_360_near > 0).mean():.0%}")
    print("  utilisable (plate alignee OU 360):", f"{((R.n_flat_aligned > 0) | (R.n_360_near > 0)).mean():.0%}")
    print("  mediane n_near:", R.n_near.median(), "| part 360 parmi photos proches:", round(R.n_360_near.sum() / max(R.n_near.sum(), 1), 2))
    print(R.head(12).to_string())
    R.to_pickle(CACHE / f"panoramax_cov_{terr}.pkl")

