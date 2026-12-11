"""Discovery 18 - la convention d'azimut du recadrage 360 est-elle la meme chez un autre producteur que l'IGN ? (controle visuel)"""
import sys, io, time, pathlib
import numpy as np, pandas as pd, requests
from PIL import Image
sys.path.insert(0, "scripts")
from panolib import search_line, describe, persp, UA
sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")
s = pd.read_pickle(CACHE / "sections_villefranche.pkl")
pool = s[s.fow.isin([2, 3]) & (s.frc > 0) & s.routename.notna() & (s.len_m >= 100) & (s.tmja2 >= 500)].sample(40, random_state=3)
found = 0
for _, row in pool.iterrows():
    pics = [describe(f, row.geometry) for f in search_line(row.geometry, "2023-11-20")]
    c = pd.DataFrame([p for p in pics if p["is360"] and p["d"] <= 12 and p["az"] is not None and "ign" not in str(p["producer"]).lower()])
    time.sleep(0.15)
    if c.empty: continue
    c["mid"] = [p.distance(__import__("shapely").geometry.Point(row.mx, row.my)) for p in c.pt]
    b = c.sort_values("mid").iloc[0]
    print(f"troncon: {row.routename} (tmja {row.tmja2}, cap {row.bearing:.0f}) | photo {b['id'][:8]} producteur={b['producer']} cam={b['cam']} date={b['date']} licence={b['license']} d={b['d']:.1f}m az={b['az']}")
    img = np.array(Image.open(io.BytesIO(requests.get(b["hd"], headers=UA, timeout=60).content)).convert("RGB")); print("   pano:", img.shape)
    for tag, bearing in [("fwd", row.bearing), ("back", (row.bearing + 180) % 360)]:
        yaw = ((bearing - b["az"] + 180) % 360) - 180
        Image.fromarray(persp(img, yaw, pitch=8, hfov=90)).save(CACHE / f"crop_test2_{found}_{tag}.jpg", quality=85)
    found += 1
    if found == 2: break
print("exemples produits:", found)
