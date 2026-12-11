"""Discovery 08 - API Panoramax : parametres de /api/search + un item reel."""
import sys, json, pathlib, time
import pandas as pd, requests

sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")
UA = {"User-Agent": "tmja-poc-discovery/0.1 (internal research, local use)"}
B = "https://api.panoramax.xyz/api"

s = pd.read_pickle(CACHE / "sections_villefranche.pkl")
c = s[(s.fow.isin([1, 2, 3])) & s.routename.notna() & (s.len_m >= 150) & (s.tmja2 >= 1000)].sort_values("tmja2", ascending=False)
print("\ncandidats villefranche (>=150m,>=1000):", len(c)); print(c[["routename", "tmja2", "len_m", "lon", "lat", "bearing"]].head(5))
row = c.iloc[3]
params = {"place_position": f"{row.lon},{row.lat}", "place_distance": "1-30", "datetime": "2023-11-20T00:00:00Z/..", "limit": 5}
t = time.time(); r = requests.get(B + "/search", params=params, headers=UA, timeout=30); print("\nsearch:", r.status_code, f"{time.time()-t:.2f}s", r.url)
j = r.json(); print("numberMatched:", j.get("context", {}).get("matched"), "| returned:", len(j.get("features", [])), "| keys:", list(j.keys()))
if j.get("features"):
    f = j["features"][0]
    print(json.dumps(f, indent=1)[:3800])
    (CACHE / "panoramax_sample_item.json").write_text(json.dumps(f, indent=1), encoding="utf-8")

