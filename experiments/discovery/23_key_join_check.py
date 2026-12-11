"""Discovery 23 - cle de jointure fournie par le PM : count_id = reseau_mnt.id - 12_500_000_000_000 + 123_456_789 (verification du nombre de zeros, taux de match, accord avec la jointure par milieu)."""
import sys, pathlib
import numpy as np, pandas as pd, pyogrio
sys.stdout.reconfigure(encoding="utf-8")
D, CACHE = pathlib.Path("tmja_rhone"), pathlib.Path("cache")

mnt = pyogrio.read_dataframe(D / "reseau_mnt.gpkg", layer="reseau_mnt", read_geometry=False, columns=["id"], fid_as_index=True)
pts = pyogrio.read_dataframe(D / "reseau.gpkg", layer="reseau", read_geometry=False, columns=["count_id"])
csv = pd.read_csv(D / "trafics_fluxelo_fr_emt2307_v2_2s.csv", usecols=["count_id"])
print(f"reseau_mnt: {len(mnt)} lignes | id nuls: {mnt.id.isna().sum()} | id entiers: {(mnt.id % 1 == 0).all()} | id uniques: {mnt.id.nunique()} (doublons: {len(mnt) - mnt.id.nunique()})")
print(f"  id min/max: {int(mnt.id.min()):,} / {int(mnt.id.max()):,}  | nb de chiffres: {sorted(set(len(str(int(v))) for v in mnt.id.sample(5000, random_state=1)))} | exact en float64 (< 2^53): {mnt.id.max() < 2**53}")
print(f"reseau: {len(pts)} points | count_id min/max: {pts.count_id.min():,} / {pts.count_id.max():,} | csv: {len(csv)} lignes, min/max {csv.count_id.min():,} / {csv.count_id.max():,}")

ids = pd.Series(mnt.id.unique().astype("int64"))
P, C = set(pts.count_id.values), set(csv.count_id.values)
print("\n-- nombre de zeros / offset : part des id de lignes dont la cle tombe dans reseau.count_id (puis dans le CSV)")
for label, K, off in [("12 500 000 000 000 (1,25e13) + 123 456 789  <- formule PM", 12_500_000_000_000, 123_456_789), ("1 250 000 000 000 (1,25e12) + 123 456 789", 1_250_000_000_000, 123_456_789),
                      ("125 000 000 000 000 (1,25e14) + 123 456 789", 125_000_000_000_000, 123_456_789), ("12 500 000 000 000 sans offset", 12_500_000_000_000, 0),
                      ("12 500 000 000 000 - 123 456 789 (signe inverse)", 12_500_000_000_000, -123_456_789)]:
    k = ids - K + off
    print(f"  {label:58s}: reseau {k.isin(P).mean():7.2%} | csv {k.isin(C).mean():7.2%}")

K, OFF = 12_500_000_000_000, 123_456_789
mnt["key"] = mnt.id.astype("int64") - K + OFF
u = mnt.drop_duplicates("id")
print(f"\n-- formule PM, apres dedoublonnage sur id : {len(u)} lignes uniques | cles dans reseau: {u.key.isin(P).sum()} ({u.key.isin(P).mean():.4%}) | points de reseau couverts: {pd.Series(list(P)).isin(set(u.key)).mean():.4%} | cles dans le CSV: {u.key.isin(C).sum()}")
print(f"   lignes sans point reseau: {(~u.key.isin(P)).sum()} | points sans ligne: {(~pd.Series(list(P)).isin(set(u.key))).sum()} | cle min/max: {u.key.min():,} / {u.key.max():,}")
dup = mnt[mnt.id.duplicated(keep=False)]
print(f"   doublons: {len(mnt) - len(u)} lignes en trop ({dup.id.nunique()} id concernes)")

print("\n-- accord avec la jointure par milieu de ligne (colonnes mnt_id / count_id des sections deja construites)")
for name in ["villefranche", "lyon_metropole"]:
    s = pd.read_pickle(CACHE / f"sections_{name}.pkl")
    k = s.mnt_id.astype("int64") - K + OFF
    print(f"  {name}: {len(s)} arcs | cle(mnt_id) == count_id : {(k == s.count_id).mean():.4%} ({(k != s.count_id).sum()} ecarts)")
