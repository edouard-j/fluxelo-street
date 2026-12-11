"""Discovery 15 - taille et composition du vivier de situations (apres exclusion autoroutes) par territoire."""
import sys, pathlib
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")
bins, labels = [0, 1000, 3000, 10000, 30000, 1e9], ["<1k", "1-3k", "3-10k", "10-30k", ">30k"]
for name in ["villefranche", "lyon_metropole"]:
    s = pd.read_pickle(CACHE / f"sections_{name}.pkl").drop(columns="geometry")
    ok_ratio = ((s["2s_tmja"] == 0) | ((s["2s_tmja"] / s.s12_tmja).between(1.6, 2.6))) & ~s.routename.fillna("").str.match(r"^[A-Z]{1,2}\d+[a-z]?(\s|$)")
    print(f"\n=== {name} ===  arcs avec TMJA: {len(s)}")
    for lab, minlen, mint in [("strict (>=100m, >=500)", 100, 500), ("large (>=80m, >=300)", 80, 300)]:
        p = s[s.fow.isin([2, 3]) & (s.frc > 0) & s.routename.notna() & (s.len_m >= minlen) & (s.tmja2 >= mint) & ok_ratio]
        print(f"  {lab}: {len(p)} troncons | rues distinctes: {p.routename.nunique()} | frc: {p.frc.value_counts().sort_index().to_dict()}")
        print("     bandes TMJA:", pd.cut(p.tmja2, bins, labels=labels).value_counts().reindex(labels).to_dict())
    p = s[s.fow.isin([2, 3]) & (s.frc > 0) & s.routename.notna() & (s.len_m >= 100) & (s.tmja2 >= 500) & ok_ratio]
    print("  part des 'fow=2' (chaussees separees, TMJA=2s):", round((p.fow == 2).mean(), 2), "| TMJA source 2s_tmja:", round((p.tmja2_src == '2s_tmja').mean(), 2))
    print("  plus gros TMJA du vivier strict:", p.sort_values("tmja2", ascending=False)[["routename", "tmja2"]].drop_duplicates("routename").head(6).values.tolist())
    print("  sens unique (sens 1/2):", round((p.sens.fillna(0) > 0).mean(), 2))

