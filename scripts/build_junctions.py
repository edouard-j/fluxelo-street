"""Points d'intersection deduits du reseau Fluxelo (secours hors-ligne pour
photo_geo quand Overpass est indisponible, et pre-filtre de fetch_photos pour
ecarter les candidates prises sur un carrefour AVANT telechargement).

Un sommet est une intersection s'il est partage par >= 2 sections de noms
differents (memes regles que pour OSM : la segmentation interne d'une rue
ne cree pas de faux carrefours).

Usage : .venv\\Scripts\\python.exe scripts\\build_junctions.py [--territoire lyon_metropole]
Sortie : cache/junctions_<territoire>.json  {"points": [[x, y], ...]}  (Lambert-93)
"""
import json, pathlib, argparse, collections
import pandas as pd

CACHE = pathlib.Path("cache")


def compute_points(s):
    """s = GeoDataFrame des sections (geometries Lambert-93). Retourne les
    sommets partages par >= 2 noms de rues differents, en L93 (metres)."""
    owners = collections.defaultdict(set)
    for name, geom in zip(s.routename.fillna(""), s.geometry):
        try:
            for x, y in geom.coords:
                owners[(round(x, 1), round(y, 1))].add(name)
        except Exception:
            continue
    return [k for k, names in owners.items() if len(names) >= 2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--territoire", default="lyon_metropole")
    a = ap.parse_args()
    s = pd.read_pickle(CACHE / f"sections_{a.territoire}.pkl")

    pts = compute_points(s)
    out = CACHE / f"junctions_{a.territoire}.json"
    out.write_text(json.dumps({"points": pts}), encoding="utf-8")
    print(f"{len(pts)} intersections -> {out}")


if __name__ == "__main__":
    main()
