"""Discovery 21 - arrondi de publication : deformation relative (millier vs 2 chiffres significatifs) sur le vivier strict."""
import sys, pathlib
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")
r1000 = lambda v: np.round(v / 1000) * 1000
def r2sf(v): e = np.floor(np.log10(v)) - 1; return np.round(v / 10 ** e) * 10 ** e
for name in ["villefranche", "lyon_metropole"]:
    s = pd.read_pickle(CACHE / f"sections_{name}.pkl").drop(columns="geometry")
    guard = ((s["2s_tmja"] == 0) | ((s["2s_tmja"] / s.s12_tmja).between(1.6, 2.6))) & ~s.routename.fillna("").str.match(r"^[A-Z]{1,2}\d+[a-z]?(\s|$)")
    p = s[s.fow.isin([2, 3]) & (s.frc > 0) & s.routename.notna() & (s.len_m >= 100) & (s.tmja2 >= 500) & guard]
    v = p.tmja2.values.astype(float)
    e1k, e2 = np.abs(r1000(v) - v) / v, np.abs(r2sf(v) - v) / v
    print(f"{name}: n={len(v)} | part < 5 000: {(v < 5000).mean():.0%} | millier: deformation > 10 % sur {(e1k > .10).mean():.0%} (max {e1k.max():.0%}), arrondi a 0 pour {(r1000(v) == 0).mean():.0%} | 2 chiffres sig.: deformation max {e2.max():.1%}, > 5 % sur {(e2 > .05).mean():.1%}")
