"""Discovery 03 - couche 'reseau' (points) x CSV : cles, doublons, part_res, sens, noms."""
import sys, pathlib
import pandas as pd, numpy as np
import pyogrio

sys.stdout.reconfigure(encoding="utf-8")
pd.set_option("display.width", 250, "display.max_columns", 60)
D = pathlib.Path("tmja_rhone")
r = pyogrio.read_dataframe(D / "reseau.gpkg", layer="reseau", read_geometry=False, fid_as_index=True)
c = pd.read_csv(D / "trafics_fluxelo_fr_emt2307_v2_2s.csv", dtype={"emprise": str, "dep": str})
print("reseau rows", len(r), "| fid range", r.index.min(), r.index.max(), "| id unique", r.id.is_unique, "| count_id unique", r.count_id.nunique())
print("count_id null:", r.count_id.isna().sum())
print("\n-- lignes par count_id:\n", r.groupby("count_id").size().value_counts().head(8))
print("\n-- part_res describe:\n", r.part_res.describe(percentiles=[.05, .25, .5, .75, .95]))
print("part_res value_counts top:\n", r.part_res.round(0).value_counts().head(10))
g = r.groupby("count_id").part_res.sum()
print("\nsomme part_res par count_id:\n", g.describe(percentiles=[.05, .5, .95]))
print("\n-- sens:\n", r.sens.value_counts(dropna=False))
print("\n-- fow:\n", r.fow.value_counts(dropna=False).sort_index())
print("\n-- emprise:\n", r.emprise.value_counts(dropna=False))
print("\n-- routename null:", r.routename.isna().mean(), " | unique:", r.routename.nunique())
print("\n-- length_seg:\n", r.length_seg.describe(percentiles=[.05, .25, .5, .75, .95, .99]))
print("\n-- azimut: s2-s1 mod 360 value_counts:\n", ((r.azimut_s2 - r.azimut_s1) % 360).value_counts().head(5))

m = r.merge(c, on="count_id", how="left", suffixes=("", "_csv"), indicator=True)
print("\n-- jointure reseau->csv:\n", m._merge.value_counts())
print("csv ids absents de reseau:", (~c.count_id.isin(r.count_id)).sum(), "/", len(c))
m = m[m._merge == "both"].copy()
m["tmja2"] = np.maximum(m["s12_tmja"], m["2s_tmja"])
print("\n-- 2s_tmja>0 par fow:\n", m.assign(has2s=m["2s_tmja"] > 0).groupby("fow").has2s.agg(["mean", "sum", "size"]))
print("\n-- 2s_tmja>0 par sens:\n", m.assign(has2s=m["2s_tmja"] > 0).groupby(m.sens.fillna(-1)).has2s.agg(["mean", "sum", "size"]))
one = m[(m.s1_tmja == 0) | (m.s2_tmja == 0)]
print("\n-- arcs a un seul sens (s1==0 ou s2==0):", len(one), " dont 2s>0:", (one['2s_tmja'] > 0).sum())
print("-- ratio 2s/s12 quand 2s>0:\n", (m.loc[m['2s_tmja'] > 0, '2s_tmja'] / m.loc[m['2s_tmja'] > 0, 's12_tmja']).describe(percentiles=[.05, .25, .5, .75, .95]))
print("\n-- nom present par tranche de s12:")
bins = [0, 100, 500, 1000, 2000, 5000, 10000, 20000, 1e9]
print(m.groupby(pd.cut(m.tmja2, bins)).agg(n=("tmja2", "size"), nom=("routename", lambda s: s.notna().mean()), L_med=("length_seg", "median")))
m.to_pickle("cache/reseau_pts_csv_attrs.pkl")

