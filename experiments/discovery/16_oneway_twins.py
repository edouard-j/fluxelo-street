"""Discovery 16 - sens uniques 'jumeaux' (meme nom, sens oppose, proches) en fow=3 : leur TMJA 2 sens est-il ambigu ?"""
import sys, pathlib
import numpy as np, pandas as pd, shapely
from scipy.spatial import cKDTree
sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")

def travel_heading(geom, ft):
    a = shapely.get_coordinates(geom); p0, p1 = (a[0], a[-1]) if ft else (a[-1], a[0])
    return np.degrees(np.arctan2(p1[0] - p0[0], p1[1] - p0[1])) % 360

for name in ["villefranche", "lyon_metropole"]:
    s = pd.read_pickle(CACHE / f"sections_{name}.pkl")
    ok_ratio = (s["2s_tmja"] == 0) | ((s["2s_tmja"] / s.s12_tmja).between(1.6, 2.6))
    allw = s[s.fow.isin([2, 3]) & (s.frc > 0) & s.routename.notna() & ok_ratio].copy()
    allw["ft"], allw["tf"] = allw.ft_lanes.fillna(0) > 0, allw.tf_lanes.fillna(0) > 0
    one = allw[(allw.ft ^ allw.tf) & (allw.fow == 3)].copy()
    one["hd"] = [travel_heading(g, ft) for g, ft in zip(one.geometry.values, one.ft.values)]
    XY = one[["mx", "my"]].values; tree = cKDTree(XY); nm = one.routename.values; hd = one.hd.values; t = one.tmja2.values
    twin = np.zeros(len(one), bool); ratio = np.full(len(one), np.nan)
    for i in range(len(one)):
        for j in tree.query_ball_point(XY[i], 60):
            if j != i and nm[j] == nm[i] and 150 <= (hd[j] - hd[i]) % 360 <= 210: twin[i] = True; ratio[i] = t[i] / t[j]; break
    pool = one[(one.len_m >= 100) & (one.tmja2 >= 500)]
    pt = twin[one.index.get_indexer(pool.index)]
    print(f"\n=== {name}: arcs fow=3 a sens unique (lanes) = {len(one)} | avec jumeau meme nom <=60 m sens oppose = {twin.sum()} ({twin.mean():.0%})")
    print(f"    dans le vivier strict (>=100m,>=500): sens uniques = {len(pool)} dont jumeaux = {pt.sum()} ({pt.mean():.0%} des sens uniques)")
    print("    ratio TMJA(arc)/TMJA(jumeau) quantiles:", np.nanquantile(ratio, [.1, .25, .5, .75, .9]).round(2))
    full = allw[(allw.len_m >= 100) & (allw.tmja2 >= 500)]
    print(f"    part des sens uniques jumeaux dans le vivier strict total ({len(full)}): {pt.sum()/max(len(full),1):.1%}")
    import re
    code = full.routename.str.match(r"^[A-Z]{1,2}\d+[a-z]?(\s|$)")
    print(f"    noms qui ressemblent a des codes de route (ex D92, N346): {code.sum()} ({code.mean():.1%}) ex: {full.routename[code].unique()[:6].tolist()}")
