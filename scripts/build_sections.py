"""Construit cache/sections_<territoire>.pkl : 1 ligne par arc Fluxelo avec TMJA 2 sens,
geometrie, cap local, lon/lat du milieu.

Jointure par la cle PM (verifiee par la sonde 23 : 100 % des points couverts,
0 ecart avec la jointure geometrique par milieu de ligne) :
    count_id = reseau_mnt.id.astype(int64) - 12_500_000_000_000 + 123_456_789

Usage : .venv\\Scripts\\python.exe scripts\\build_sections.py [territoire ...] [--force]
        [--dataset tmja_besancon]   (resolu dans data_fluxelo/<ds> puis a la racine)
"""
import sys, json, pathlib, math
import pandas as pd, numpy as np, geopandas as gpd, pyogrio, shapely
from shapely.geometry import shape

sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")
K, OFF = 12_500_000_000_000, 123_456_789  # cle PM (verifiee identique sur rhone/besancon/cd86/cd31)

def dataset_dir(name):
    """Dossier de donnees d'un millésime : data_fluxelo/<name> d'abord, racine ensuite."""
    for cand in (pathlib.Path("data_fluxelo") / name, pathlib.Path(name)):
        if (cand / "reseau.gpkg").exists():
            return cand
    sys.exit(f"dataset introuvable : {name} (cherche dans data_fluxelo/{name} et ./{name})")

def build(name, ds_name, whole=False):
    D = dataset_dir(ds_name)
    if whole:
        # « EPCI » : le fichier EST le territoire — aucun decoupage communal
        pts = pyogrio.read_dataframe(D / "reseau.gpkg", layer="reseau")
        g = None
    else:
        g = gpd.GeoSeries([shape(json.loads((CACHE / f"territory_{name}.geojson").read_text(encoding="utf-8")))], crs=4326).to_crs(2154).iloc[0]
        pts = pyogrio.read_dataframe(D / "reseau.gpkg", layer="reseau", bbox=tuple(g.bounds))
        pts = pts[pts.within(g)].copy()
    csv = pd.read_csv(next(D.glob("trafics*.csv")), dtype={"emprise": str, "dep": str})
    pts = pts.merge(csv.drop(columns=[c for c in ("emprise", "dep") if c in csv.columns]),
                    on="count_id", how="inner")
    pts["tmja2"] = np.maximum(pts["s12_tmja"], pts["2s_tmja"])
    pts["tmja2_src"] = np.where(pts["2s_tmja"] > pts["s12_tmja"], "2s_tmja", "s12_tmja")

    ln = pyogrio.read_dataframe(D / "reseau_mnt.gpkg", layer="reseau_mnt",
                                bbox=tuple(g.bounds) if g is not None else None)
    ln = ln.drop_duplicates("id").reset_index(drop=True)
    ln["count_id"] = ln["id"].astype("int64") - K + OFF
    ln = ln.rename(columns={"id": "mnt_id"})
    dropcols = [c for c in ("emprise", "country", "id") if c in ln.columns and c != "mnt_id"]
    s = pts.drop(columns="geometry").merge(ln.drop(columns=dropcols), on="count_id", how="inner")
    s = gpd.GeoDataFrame(s, geometry="geometry", crs=2154)

    mid = shapely.line_interpolate_point(s.geometry.values, 0.5, normalized=True)
    s["mx"], s["my"] = shapely.get_x(mid), shapely.get_y(mid)
    ll = gpd.GeoSeries(gpd.points_from_xy(s.mx, s.my), crs=2154).to_crs(4326)
    s["lon"], s["lat"] = ll.x.values, ll.y.values

    def bearing(line):
        L = line.length
        a, b = line.interpolate(max(L / 2 - 10, 0)), line.interpolate(min(L / 2 + 10, L))
        return math.degrees(math.atan2(b.x - a.x, b.y - a.y)) % 360
    s["bearing"] = [bearing(l) for l in s.geometry.values]
    s["len_m"] = s.length

    # assertion : le point reseau est le milieu de la ligne (jointure milieu = controle, pas methode)
    d_mid = [p.distance(m) for p, m in zip(pts.geometry.values, mid)]
    assert np.median(d_mid) < 0.5, "le point reseau n'est plus le milieu de la ligne : jointure a revoir"

    print(f"{name}: arcs avec TMJA et geometrie = {len(s)}  (dataset {D})")
    s.to_pickle(CACHE / f"sections_{name}.pkl")
    return s

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("territoires", nargs="*", default=["villefranche", "lyon_metropole"])
    ap.add_argument("--dataset", default="tmja_rhone",
                    help="millésime source (data_fluxelo/<ds> ou ./<ds>)")
    ap.add_argument("--all", action="store_true",
                    help="tout le millésime : pas de decoupage communal (le fichier EST le territoire)")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    for n in a.territoires:
        out = CACHE / f"sections_{n}.pkl"
        if out.exists() and not a.force:
            print(f"{n}: {out} existe deja (utiliser --force pour reconstruire)")
            continue
        build(n, a.dataset, a.all)
