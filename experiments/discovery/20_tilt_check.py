"""Discovery 20 - pourquoi le recadrage 'Avenue de la Plage' montre-t-il le ciel ? (pitch/roll absents ?)"""
import sys, pathlib, json
import pandas as pd
sys.path.insert(0, "scripts")
from panolib import search_line
sys.stdout.reconfigure(encoding="utf-8")
s = pd.read_pickle(pathlib.Path("cache") / "sections_villefranche.pkl")
row = s[(s.routename == "Avenue de la Plage") & (s.tmja2 == 2244)].iloc[0]
for f in search_line(row.geometry, "2023-11-20"):
    if f["id"].startswith("fd48bab0") or f["id"].startswith("c7f027f7"):
        p = f["properties"]
        print(f["id"][:8], {k: p.get(k) for k in ("pers:pitch", "pers:roll", "pers:yaw", "view:azimuth", "geovisio:producer", "quality:horizontal_accuracy", "panoramax:horizontal_pixel_density")}, "| semantics:", p.get("semantics"))
        print("   exif orientation/GPano keys:", {k: v for k, v in p.get("exif", {}).items() if "GPano" in k and ("Pose" in k or "Heading" in k or "Pitch" in k or "Roll" in k)})
print("section:", row.routename, "cap", round(row.bearing), "len", round(row.len_m))
