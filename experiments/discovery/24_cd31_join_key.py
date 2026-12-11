"""Discovery 24 - la cle PM est-elle valide sur tmja_cd31 ? (oui : meme offset,
mais ~44% de lignes orphelines — mnt couvre un reseau plus large que reseau)

- distribution du match par tranche d'id
- jointure geometrique (milieu de ligne -> point reseau le plus proche) sur
  echantillon -> vrai count_id -> offset reel (constant : +123456789)
"""
import sys, pathlib, warnings
import numpy as np, pandas as pd, geopandas as gpd, pyogrio, shapely
warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")

base = pathlib.Path("data_fluxelo/tmja_cd31")
pts = pyogrio.read_dataframe(base / "reseau.gpkg", layer="reseau", columns=["count_id"])
ln = pyogrio.read_dataframe(base / "reseau_mnt.gpkg", layer="reseau_mnt", columns=["id"])
ln = ln.drop_duplicates("id").reset_index(drop=True)
K, OFF = 12_500_000_000_000, 123_456_789
ln["cand"] = ln.id.astype("int64") - K + OFF
cid = set(pts.count_id.astype("int64"))
ln["match"] = ln.cand.isin(cid)
print("match par tranche de mnt.id :")
ln["band"] = pd.cut(ln.id.astype("int64"), 8)
print(ln.groupby("band", observed=True)["match"].agg(["mean", "size"]).to_string())

# jointure geometrique sur echantillon : le point reseau est-il le milieu de ligne ?
sub = ln.sample(4000, random_state=0)
mid = gpd.GeoSeries(shapely.line_interpolate_point(sub.geometry.values, 0.5, normalized=True))
tree = gpd.GeoSeries(pts.geometry.values).sindex
hits = tree.nearest(mid.values)
p_idx = pts.iloc[hits[1]].reset_index(drop=True)
dist = np.array([m.distance(p) for m, p in zip(mid.values, pts.geometry.values[hits[1]])])
ok = dist < 0.5
print(f"\ngeo-join : {ok.mean():.1%} des milieux a <0.5 m d'un point reseau")
real = p_idx.count_id.values.astype("int64")
offset = real - (sub.id.values.astype("int64") - K)
print("offset reel (count_id - (id - 12.5e12)) :")
print(pd.Series(offset[ok]).describe().to_string())
print("valeurs dominantes:", pd.Series(offset[ok]).round(-4).value_counts().head(8).to_dict())

# les lignes qui matchent la cle PM ont-elles aussi leur point au milieu ?
sub2 = ln[ln.match].sample(2000, random_state=1)
mid2 = gpd.GeoSeries(shapely.line_interpolate_point(sub2.geometry.values, 0.5, normalized=True))
hits2 = tree.nearest(mid2.values)
dist2 = np.array([m.distance(p) for m, p in zip(mid2.values, pts.geometry.values[hits2[1]])])
print(f"\nlignes matchant la cle PM : milieu <0.5 m d'un point = {(dist2 < 0.5).mean():.1%}")
