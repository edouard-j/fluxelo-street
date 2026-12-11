"""Discovery 17 - regle PM tmja_2sens = max(s12_tmja, 2s_tmja) : equivalence avec la regle empirique + effet des garde-fous d'eligibilite."""
import sys, pathlib
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")

c = pd.read_csv("tmja_rhone/trafics_fluxelo_fr_emt2307_v2_2s.csv", dtype={"emprise": str, "dep": str})
rule_pm = np.maximum(c.s12_tmja, c["2s_tmja"])
rule_emp = np.where(c["2s_tmja"] > 0, c["2s_tmja"], c.s12_tmja)
print(f"CSV complet: {len(c)} lignes | max(s12,2s) != (2s si >0 sinon s12) : {(rule_pm != rule_emp).sum()} lignes")
print(f"lignes avec 2s>0 et 2s<s12 : {((c['2s_tmja'] > 0) & (c['2s_tmja'] < c.s12_tmja)).sum()} | lignes ou max() choisit 2s_tmja : {(c['2s_tmja'] > c.s12_tmja).sum()} ({(c['2s_tmja'] > c.s12_tmja).mean():.1%})")

CODE = r"^[A-Z]{1,2}\d+[a-z]?(\s|$)"
for name in ["villefranche", "lyon_metropole"]:
    s = pd.read_pickle(CACHE / f"sections_{name}.pkl").drop(columns="geometry")
    assert (s.tmja2 == np.maximum(s.s12_tmja, s["2s_tmja"])).all()
    base = s.fow.isin([2, 3]) & (s.frc > 0) & s.routename.notna() & (s.len_m >= 100) & (s.tmja2 >= 500)
    guard = (s["2s_tmja"] == 0) | ((s["2s_tmja"] / s.s12_tmja).between(1.6, 2.6))
    code = s.routename.fillna("").str.match(CODE)
    print(f"\n{name}: vivier strict sans garde-fou: {base.sum()} | + garde-fou ratio 2s/s12 dans [1.6, 2.6]: {(base & guard).sum()} (retire {(base & ~guard).sum()}) | + exclusion noms 'D92/N346': {(base & guard & ~code).sum()} (retire {(base & guard & code).sum()})")
    print("   lignes retirees par le garde-fou ratio:", s[base & ~guard][["routename", "fow", "s12_tmja", "2s_tmja"]].head(6).values.tolist())
