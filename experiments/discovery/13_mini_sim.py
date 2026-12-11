"""Discovery 13 - mini banc de test sur donnees reelles : predictibilite du TMJA par indices visibles, difficulte des duels par bande de ratio, arrondi de publication."""
import sys, pathlib
import numpy as np, pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 60)
CACHE = pathlib.Path("cache"); rng = np.random.default_rng(11)

def pool(name, min_len=100, min_t=500):
    s = pd.read_pickle(CACHE / f"sections_{name}.pkl").drop(columns="geometry")
    ratio_ok = (s["2s_tmja"] == 0) | ((s["2s_tmja"] / s.s12_tmja).between(1.6, 2.6))
    s = s[s.fow.isin([2, 3]) & (s.frc > 0) & s.routename.notna() & ~s.routename.fillna("").str.match(r"^[A-Z]{1,2}\d+[a-z]?(\s|$)") & (s.len_m >= min_len) & (s.tmja2 >= min_t) & ratio_ok].copy()
    s["y"] = np.log10(s.tmja2)
    return s.reset_index(drop=True)

TYPES = ["Autoroute", "Boulevard", "Avenue", "Route", "Rue", "Quai", "Chemin", "Impasse", "Place", "Cours", "Allée", "Pont", "Montée", "Rond", "Voie", "Pont", "Rampe", "Square", "Passage", "Traverse"]
def feats(s, with_name=True):
    X = [np.ones(len(s)), np.log10(s.len_m), (s.ft_lanes.fillna(0) + s.tf_lanes.fillna(0)).clip(0, 6), s[["ft_speed", "tf_speed"]].max(axis=1).fillna(50) / 50]
    X += [(s.frc == k).astype(float) for k in range(9)] + [(s.fow == k).astype(float) for k in (1, 2)] + [(s.sens.fillna(0) > 0).astype(float)]
    if with_name:
        w = s.routename.str.split().str[0].fillna("")
        X += [w.str.startswith(t).astype(float) for t in dict.fromkeys(TYPES)]
    return np.c_[tuple(X)]
def ridge(X, y, lam=3.0):
    A = X.T @ X + lam * np.eye(X.shape[1]); A[0, 0] -= lam
    return np.linalg.solve(A, X.T @ y)
def class_only(s): return np.c_[tuple([np.ones(len(s))] + [(s.frc == k).astype(float) for k in range(1, 9)])]

L, V = pool("lyon_metropole"), pool("villefranche")
print(f"pools: Lyon={len(L)} | Villefranche={len(V)}  (len>=100m, tmja>=500, fow1-3, nom, coherence 2s/s12)")
print("distribution TMJA 2 sens (quantiles) Lyon:", L.tmja2.quantile([.1, .25, .5, .75, .9, .99]).round(0).to_dict())
print("distribution TMJA 2 sens (quantiles) Vfr :", V.tmja2.quantile([.1, .25, .5, .75, .9, .99]).round(0).to_dict())

# modeles entraines sur Lyon, evalues hors-echantillon sur Villefranche (cas reel d'un joueur 'expert') + CV 5 plis sur Lyon
def cv_oof(s, fx, k=5):
    idx = rng.permutation(len(s)); folds = np.array_split(idx, k); oof = np.zeros(len(s))
    X = fx(s)
    for f in folds:
        tr = np.setdiff1d(idx, f); w = ridge(X[tr], s.y.values[tr]); oof[f] = X[f] @ w
    return oof
def r2(y, p): return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()
L["p_cls"], L["p_ctx"] = cv_oof(L, class_only), cv_oof(L, feats)
wc, wx = ridge(class_only(L), L.y.values), ridge(feats(L), L.y.values)
V["p_cls"], V["p_ctx"] = class_only(V) @ wc, feats(V) @ wx
for nm, s in [("Lyon (CV)", L), ("Villefranche (modele Lyon)", V)]:
    for p, lab in [("p_cls", "classe fonctionnelle seule"), ("p_ctx", "contexte (classe+voies+vitesse+type de nom)")]:
        e = s[p] - s.y
        print(f"R2 {nm:28s} {lab:46s}: R2={r2(s.y.values, s[p].values):.2f} | MAE={e.abs().mean():.2f} dex (x{10**e.abs().mean():.1f}) | dans x2: {(e.abs() <= .301).mean():.0%} | dans x3: {(e.abs() <= .477).mean():.0%}")

def round2sf(v): 
    v = np.asarray(v, float); e = np.floor(np.log10(v)) - 1; return np.round(v / 10 ** e) * 10 ** e
bands = [(1, 1.3), (1.3, 1.6), (1.6, 2), (2, 3), (3, 5), (5, 10), (10, 1e9)]
def duels(s, n=30000, rnd=None):
    i, j = rng.integers(0, len(s), n), rng.integers(0, len(s), n); k = i != j; i, j = i[k], j[k]
    # eviter deux troncons de la meme rue (pas une vraie question)
    k = s.routename.values[i] != s.routename.values[j]; i, j = i[k], j[k]
    t = s.tmja2.values; a, b = t[i], t[j]; ratio = np.maximum(a, b) / np.minimum(a, b); win_a = a > b
    out = pd.DataFrame({"ratio": ratio})
    for p in ["p_cls", "p_ctx"]:
        pa, pb = s[p].values[i], s[p].values[j]; tie = np.isclose(pa, pb, atol=1e-9)
        guess_a = np.where(tie, rng.random(len(i)) < .5, pa > pb); out[p] = guess_a == win_a
    out["rand"] = (rng.random(len(i)) < .5) == win_a
    out["flip_round"] = (round2sf(a) > round2sf(b)) != win_a
    out["ctx_wrong_margin"] = ~out.p_ctx
    out["band"] = pd.cut(out.ratio, [b[0] for b in bands] + [1e9], right=False, labels=[f"{b[0]}-{b[1] if b[1] < 1e8 else 'inf'}" for b in bands])
    return out
for nm, s in [("LYON", L), ("VILLEFRANCHE", V)]:
    d = duels(s)
    g = d.groupby("band", observed=True).agg(part=("ratio", lambda x: len(x) / len(d)), classe=("p_cls", "mean"), contexte=("p_ctx", "mean"), hasard=("rand", "mean"), flip_arrondi_2sf=("flip_round", "mean"))
    print(f"\n=== DUELS {nm}: precision des bots par bande de ratio max/min (part = proportion des paires aleatoires) ===")
    print(g.round(2))
    print("part de paires ratio>=1.6 :", round((d.ratio >= 1.6).mean(), 2), "| dont 'contre-intuitives' (bot contexte se trompe):", round(1 - d[d.ratio >= 1.6].p_ctx.mean(), 2))

# surprises : troncons dont le TMJA s'ecarte beaucoup de l'attendu (contexte)
for nm, s in [("LYON(CV)", L), ("VILLEFRANCHE", V)]:
    res = s.y - s.p_ctx
    print(f"\n{nm}: residu (dex) sd={res.std():.2f} | |res|>0.3 : {(res.abs() > .3).mean():.0%} | res>+0.3 (plus circule qu'attendu): {(res > .3).mean():.0%} | res<-0.3 (moins): {(res < -.3).mean():.0%}")
    s = s.assign(res=res)
    print(s.sort_values("res", ascending=False)[["routename", "tmja2", "frc", "fow", "len_m", "res"]].head(5).round(2).to_string(index=False))
    print(s.sort_values("res")[["routename", "tmja2", "frc", "fow", "len_m", "res"]].head(5).round(2).to_string(index=False))

