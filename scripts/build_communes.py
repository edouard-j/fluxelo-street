"""Contours de communes d'un territoire -> cache/communes_<slug>.geojson.

Alimente le filtre --communes de fetch_photos.py (et update_photos.cmd) :
jointure spatiale centroïde de section -> polygone communal (WGS84).

Sources geo.api.gouv.fr :
  --codes 38185,38102   codes INSEE directs
  --names "Grenoble,Lyon"  resolution nom -> code (candidats listes, --pick)
  --epci "Grenoble-Alpes Metropole" | SIREN   toutes les communes de l'EPCI

Le fichier est une FeatureCollection fusionnee par code INSEE : relancer avec
d'autres especes ajoute sans ecraser l'existant.

Usage : .venv\\Scripts\\python.exe scripts\\build_communes.py <slug>
        (--codes ... | --names ... | --epci ...) [--pick N]
"""
import sys, json, time, pathlib, argparse

sys.path.insert(0, str(pathlib.Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")
UA = {"User-Agent": "tmja-poc-street/0.2 (internal research, local use)"}


def api_json(url, params):
    import requests
    r = requests.get(url, params=params, headers=UA, timeout=30)
    r.raise_for_status()
    time.sleep(0.3)
    return r.json()


def commune_feature(code):
    f = api_json(f"https://geo.api.gouv.fr/communes/{code}",
                 {"fields": "nom,code,population", "format": "geojson",
                  "geometry": "contour"})
    p = f["properties"]
    return {"type": "Feature", "geometry": f["geometry"],
            "properties": {"code": p["code"], "nom": p.get("nom"),
                           "population": p.get("population")}}


def territory_geom(slug):
    """Emprise du territoire (cache/territory_<slug>.geojson) ou None."""
    f = CACHE / f"territory_{slug}.geojson"
    if not f.exists():
        return None
    obj = json.loads(f.read_text(encoding="utf-8"))
    from shapely.geometry import shape
    from shapely.ops import unary_union
    if obj.get("type") == "FeatureCollection":
        return unary_union([shape(ft["geometry"]) for ft in obj["features"]
                            if ft.get("geometry")])
    if obj.get("type") == "Feature":
        return shape(obj["geometry"])
    return shape(obj)


def resolve_names(names, pick, slug=None):
    """'Grenoble,Lyon' -> [codes]. Liste les candidats en cas d'ambiguite.
    Si l'emprise du territoire est connue, le candidat dont le contour
    l'intersecte est prefere (evite les homonymes hors territoire)."""
    tgeom = territory_geom(slug) if slug else None
    codes = []
    for name in [n.strip() for n in names.split(",") if n.strip()]:
        cands = api_json("https://geo.api.gouv.fr/communes",
                         {"nom": name, "fields": "nom,code,population",
                          "limit": 8})
        if not cands:
            sys.exit(f"aucune commune trouvee pour « {name} »")
        for i, c in enumerate(cands):
            print(f"   « {name} » cand {i}: {c['code']}  {c['nom']}"
                  f"  ({c.get('population') or 0} hab.)")
        choice = cands[min(pick, len(cands) - 1)]
        if tgeom is not None and pick == 0:
            # preference : le candidat a l'interieur de l'emprise
            for c in cands:
                try:
                    ft = commune_feature(c["code"])
                    from shapely.geometry import shape
                    if tgeom.intersects(shape(ft["geometry"])):
                        choice = c
                        print(f"   -> « {name} » resolu dans l'emprise : "
                              f"{c['code']} {c['nom']}")
                        break
                except Exception:
                    continue
        print(f"-> {choice['code']} « {choice['nom']} »")
        codes.append(choice["code"])
    return codes


def resolve_epci(spec, pick):
    code = spec
    if not code.isdigit():
        cands = api_json("https://geo.api.gouv.fr/epcis",
                         {"nom": spec, "fields": "nom,code"})
        if not cands:
            sys.exit(f"aucun EPCI trouve pour « {spec} » — utiliser --codes")
        for i, c in enumerate(cands):
            print(f"   EPCI cand {i}: {c['code']}  {c['nom']}")
        code = cands[min(pick, len(cands) - 1)]["code"]
        print(f"-> EPCI {code} « {cands[min(pick, len(cands) - 1)]['nom']} »")
    feats = api_json(f"https://geo.api.gouv.fr/epcis/{code}/communes",
                     {"fields": "nom,code,population", "geometry": "contour",
                      "format": "geojson"})["features"]
    return feats


def load_geojson(path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"type": "FeatureCollection", "features": []}


def main():
    ap = argparse.ArgumentParser(
        description="Contours de communes -> cache/communes_<slug>.geojson")
    ap.add_argument("slug")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--codes", help="codes INSEE separes par des virgules")
    src.add_argument("--names", help="noms separes par des virgules")
    src.add_argument("--epci", help="SIREN ou nom d'EPCI (toutes ses communes)")
    ap.add_argument("--pick", type=int, default=0,
                    help="indice du candidat (--names/--epci ambigus)")
    a = ap.parse_args()

    out = CACHE / f"communes_{a.slug}.geojson"
    fc = load_geojson(out)
    have = {f["properties"]["code"] for f in fc["features"]}

    feats = []
    if a.epci:
        feats = resolve_epci(a.epci, a.pick)
    else:
        if a.codes:
            codes = [c.strip() for c in a.codes.split(",") if c.strip()]
        else:
            codes = resolve_names(a.names, a.pick, slug=a.slug)
        for c in codes:
            feats.append(commune_feature(c))
            print(f"   contour {c} ok")

    added = 0
    for f in feats:
        code = f["properties"]["code"]
        if code in have:
            continue
        fc["features"].append(f)
        have.add(code)
        added += 1
    CACHE.mkdir(exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(fc, ensure_ascii=False), encoding="utf-8")
    import os
    os.replace(tmp, out)
    print(f"{added} commune(s) ajoutee(s) -> {out} "
          f"({len(fc['features'])} au total)")


if __name__ == "__main__":
    main()
