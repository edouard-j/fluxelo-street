"""Selection du corpus jouable : vivier strict + photos approuvees -> modele d'attente -> paires etiquetees.

Entrees :
  cache/sections_<terr>.pkl         (arcs + TMJA 2 sens)
  cache/photos_index.json           (metadonnees des photos telechargees)
  data/photo_review.json            (revue visuelle : {seckey: {"photo": "<file>", "ok": true}})

Sorties :
  data/corpus_private.json          (sections + paires etiquetees + diagnostics, PRIVE)
  lab/corpus_summary.txt            (resume lisible)

Etiquettes de paires (instruments de selection, pas une verite sur l'experience humaine) :
  confirme : ratio 1.6-10 ET le modele ŷ designe le bon gagnant avec |dŷ| >= 0.25 dex
  serre    : ratio 1.6-2.5 ET |dŷ| < 0.15 dex
  surprise : ratio >= 1.6 ET ŷ designe le mauvais gagnant

Usage : .venv\\Scripts\\python.exe scripts\\select_corpus.py [--territoire villefranche]
"""
import sys, json, pathlib, argparse
import numpy as np, pandas as pd
from shapely.geometry import Point

sys.stdout.reconfigure(encoding="utf-8")
CACHE, DATA, LAB = pathlib.Path("cache"), pathlib.Path("data"), pathlib.Path("lab")
CODE_NAME = r"^[A-Z]{1,2}\d+[a-z]?(\s|$)"
TYPES = ["Autoroute", "Boulevard", "Avenue", "Route", "Rue", "Quai", "Chemin", "Impasse",
         "Place", "Cours", "Allée", "Pont", "Montée", "Rond", "Voie", "Rampe", "Square",
         "Passage", "Traverse"]

def pool(name):
    s = pd.read_pickle(CACHE / f"sections_{name}.pkl")
    ratio_ok = (s["2s_tmja"] == 0) | ((s["2s_tmja"] / s.s12_tmja).between(1.6, 2.6))
    p = s[s.fow.isin([2, 3]) & (s.frc > 0) & s.routename.notna()
          & ~s.routename.fillna("").str.match(CODE_NAME)
          & (s.len_m >= 80) & (s.tmja2 >= 300) & ratio_ok].copy()
    p["seckey"] = p.mnt_id.astype("int64").astype(str)
    p["y"] = np.log10(p.tmja2)
    return p.reset_index(drop=True)

def feats(s, with_name=True):
    X = [np.ones(len(s)), np.log10(s.len_m), (s.ft_lanes.fillna(0) + s.tf_lanes.fillna(0)).clip(0, 6),
         s[["ft_speed", "tf_speed"]].max(axis=1).fillna(50) / 50]
    X += [(s.frc == k).astype(float) for k in range(9)] + [(s.fow == k).astype(float) for k in (1, 2)] \
         + [(s.sens.fillna(0) > 0).astype(float)]
    if with_name:
        w = s.routename.str.split().str[0].fillna("")
        X += [w.str.startswith(t).astype(float) for t in dict.fromkeys(TYPES)]
    return np.c_[tuple(X)]

def ridge(X, y, lam=3.0):
    A = X.T @ X + lam * np.eye(X.shape[1]); A[0, 0] -= lam
    return np.linalg.solve(A, X.T @ y)

def class_only(s):
    return np.c_[tuple([np.ones(len(s))] + [(s.frc == k).astype(float) for k in range(1, 9)])]

def publish_tmja(v):
    """Meme regle que scripts/publish.py : paliers 200/500/1000/2000."""
    v = float(v)
    if v <= 0:
        return 0
    step = 200 if v < 2000 else 500 if v < 5000 else 1000 if v < 10000 else 2000
    return int(np.floor(v / step + 0.5) * step)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--territoire", default="villefranche")
    ap.add_argument("--train", default="lyon_metropole")
    a = ap.parse_args()

    review = json.loads((DATA / "photo_review.json").read_text(encoding="utf-8"))
    ok_keys = {k for k, v in review.items() if v.get("ok")}
    s = pool(a.territoire)
    s["approved"] = s.seckey.isin(ok_keys)
    # une seule section par nom de rue : meilleure photo (q), puis plus long troncon
    s["q"] = s.seckey.map(lambda k: review.get(k, {}).get("q") or 0)
    S = (s[s.approved].sort_values(["q", "len_m"], ascending=False)
         .drop_duplicates("routename").reset_index(drop=True))
    print(f"vivier strict {a.territoire}: {len(s)} | photos approuvees: {s.approved.sum()} | rues uniques: {len(S)}")

    # modele d'attente ŷ : ridge sur indices visibles, entraine sur l'autre territoire
    T = pool(a.train)
    w = ridge(feats(T), T.y.values)
    S["yhat"] = feats(S) @ w
    S["res"] = S.y - S.yhat
    w_cls = ridge(class_only(T), T.y.values)
    S["yhat_cls"] = class_only(S) @ w_cls

    # paires : noms differents, non adjacentes (> 30 m entre lignes)
    n = len(S)
    geoms = S.geometry.values
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            if S.routename[i] == S.routename[j]:
                continue
            if geoms[i].distance(geoms[j]) < 30:
                continue
            ta, tb = S.tmja2[i], S.tmja2[j]
            if publish_tmja(ta) == publish_tmja(tb):
                continue  # valeurs affichees identiques : revelation absurde
            ratio = max(ta, tb) / min(ta, tb)
            if ratio < 1.3:
                continue  # coin flip, sans interet
            dy = S.yhat[i] - S.yhat[j]
            true_win = 0 if ta >= tb else 1
            pred_win = 0 if dy >= 0 else 1
            if 1.6 <= ratio <= 10 and pred_win == true_win and abs(dy) >= 0.25:
                label = "confirme"
            elif 1.6 <= ratio <= 2.5 and abs(dy) < 0.15:
                label = "serre"
            elif ratio >= 1.6 and pred_win != true_win and abs(dy) >= 0.10:
                label = "surprise"
            else:
                continue
            pairs.append(dict(a=S.seckey[i], b=S.seckey[j], label=label, ratio=round(ratio, 3),
                              dy=round(float(dy), 3)))
    P = pd.DataFrame(pairs)
    print("paires:", P.label.value_counts().to_dict() if len(P) else {})

    # mini-simulation : hasard / hierarchie (classe seule) / contexte (ridge)
    if len(P):
        rng = np.random.default_rng(7)
        ia = S.set_index("seckey").loc[P.a].reset_index()
        ib = S.set_index("seckey").loc[P.b].reset_index()
        win_a = (S.set_index("seckey").loc[P.a].tmja2.values >= S.set_index("seckey").loc[P.b].tmja2.values)
        for col, nm in [("yhat_cls", "hierarchie"), ("yhat", "contexte")]:
            pa = ia[col].values >= ib[col].values
            acc = (pa == win_a).mean()
            P[nm] = pa == win_a
            print(f"bot {nm}: precision globale {acc:.0%} | " +
                  " | ".join(f"{l}: {P[P.label == l][nm].mean():.0%}" for l in ["confirme", "serre", "surprise"]))
        P["hasard"] = rng.random(len(P)) < .5

    # sections -> JSON prive (geometries reprojetees en WGS84 [lat, lon])
    import geopandas as gpd
    S4326 = gpd.GeoSeries(S.geometry.values, crs=2154).to_crs(4326)
    secs = {}
    for i, (_, r) in enumerate(S.iterrows()):
        rev = review[r.seckey]
        secs[r.seckey] = dict(
            name=r.routename, tmja2=float(r.tmja2), len_m=round(float(r.len_m)),
            bearing=round(float(r.bearing), 1), lon=round(float(r.lon), 6), lat=round(float(r.lat), 6),
            lanes=int(np.clip(np.nan_to_num(r.ft_lanes) + np.nan_to_num(r.tf_lanes), 0, 8)),
            speed=int(max(np.nan_to_num(r.ft_speed), np.nan_to_num(r.tf_speed))),
            sens_unique=bool(np.nan_to_num(r.sens) > 0), frc=int(r.frc), fow=int(r.fow),
            yhat=round(float(r.yhat), 3), res=round(float(r.res), 3),
            photo=rev.get("photo"), line=[[round(p[1], 6), round(p[0], 6)] for p in S4326.iloc[i].coords],
        )
    out = dict(territory=a.territoire, n_sections=len(secs), sections=secs, pairs=pairs)
    (DATA / f"corpus_private_{a.territoire}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [f"corpus {a.territoire} : {len(secs)} sections, {len(pairs)} paires", "",
             S.sort_values("res", ascending=False)[["routename", "tmja2", "res", "frc", "len_m"]].head(10).to_string(index=False),
             "", "residus les plus negatifs :",
             S.sort_values("res")[["routename", "tmja2", "res", "frc", "len_m"]].head(5).to_string(index=False)]
    (LAB / "corpus_summary.txt").write_text("\n".join(lines), encoding="utf-8")
    print("corpus_private.json + lab/corpus_summary.txt ecrits")

if __name__ == "__main__":
    main()
