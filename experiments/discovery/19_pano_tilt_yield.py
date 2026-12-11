"""Discovery 19 - inclinaison des 360 (pers:pitch / pers:roll) : part de photos exploitables et rendement reel par troncon (Villefranche, echantillon de la decouverte 09)."""
import sys, time, pathlib
import numpy as np, pandas as pd
sys.path.insert(0, "scripts")
from panolib import search_line, API, UA
from shapely.geometry import Point
import requests
sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")
s = pd.read_pickle(CACHE / "sections_villefranche.pkl")
e = s[(s.fow.isin([1, 2, 3])) & s.routename.notna() & (s.len_m >= 100) & (s.tmja2 >= 500)]
smp = e.sample(40, random_state=7)
rows, per_section = [], []
for _, row in smp.iterrows():
    feats = search_line(row.geometry, "2023-11-20"); time.sleep(0.15)
    good, n360 = 0, 0
    for f in feats:
        p = f["properties"]; fov = (p.get("pers:interior_orientation") or {}).get("field_of_view")
        d = row.geometry.distance(Point(*__import__("panolib").to_l93.transform(*f["geometry"]["coordinates"])))
        if not (fov and fov >= 359) or d > 15: continue
        n360 += 1; pi, ro = p.get("pers:pitch"), p.get("pers:roll")
        rows.append(dict(name=row.routename, pitch=pi, roll=ro, producer=p.get("geovisio:producer"), cam=(p.get("pers:interior_orientation") or {}).get("camera_model"), date=p["datetime"][:10]))
        if pi is not None and ro is not None and abs(pi) <= 8 and abs(ro) <= 8: good += 1
    per_section.append(dict(name=row.routename, n360=n360, good=good))
R, S = pd.DataFrame(rows), pd.DataFrame(per_section)
print("photos 360 a <=15 m (echantillon 40 troncons):", len(R), "| pitch/roll renseignes:", R.pitch.notna().mean().round(2))
print("|pitch| quantiles:", R.pitch.abs().quantile([.5, .75, .9, .95, .99]).round(1).to_dict(), "| |roll| quantiles:", R.roll.abs().quantile([.5, .75, .9, .95, .99]).round(1).to_dict())
ok = (R.pitch.abs() <= 8) & (R.roll.abs() <= 8)
print("part des photos avec |pitch|<=8 et |roll|<=8:", ok.mean().round(2), "| part |pitch|>8:", (R.pitch.abs() > 8).mean().round(2), "| part |roll|>8:", (R.roll.abs() > 8).mean().round(2))
print("troncons avec >=1 photo 360 <=15 m:", f"{(S.n360 > 0).mean():.0%}", "| avec >=1 photo 360 <=15 m ET niveau (|pitch|,|roll|<=8):", f"{(S.good > 0).mean():.0%}")
print("producteurs (photos proches):", R.producer.value_counts().head(6).to_dict())
print("cameras:", R.cam.value_counts().head(6).to_dict())
print("annees:", R.date.str[:4].value_counts().sort_index().to_dict())
