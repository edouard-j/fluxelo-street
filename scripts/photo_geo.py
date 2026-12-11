"""Enrichit cache/photos_index.json : position exacte de capture + distance a l'intersection.

Par photo (meta) :
- clat/clon : coordonnees exactes de capture (API Panoramax /pictures/<id>) ;
- d_junc   : distance (m) de la capture a l'intersection OSM la plus proche,
             intersections = sommets partages par >= 2 ways + geometrie des
             ways taguees junction=roundabout (cache overpass local).

Permet (a) d'afficher sur la carte le point de capture exact — la photo peut etre
prise depuis un carrefour alors que le troncon surligne est ailleurs — et (b)
d'identifier les sections dont la photo retenue est prise sur un carrefour alors
qu'une candidate s'en eloigne.

Usage : .venv\\Scripts\\python.exe scripts\\photo_geo.py
"""
import sys, json, pathlib, collections
import requests
from shapely.geometry import Point
import sys as _s

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from panolib import to_l93, UA, API

sys.stdout.reconfigure(encoding="utf-8")
CACHE, DATA = pathlib.Path("cache"), pathlib.Path("data")


def junction_points_from_ways(ways):
    owners = collections.defaultdict(set)
    names = {}
    for w in ways:
        names[w["id"]] = (w.get("tags") or {}).get("name") or ""
        for g in w.get("geometry", []):
            owners[(round(g["lat"], 5), round(g["lon"], 5))].add(w["id"])
    pts = [k for k, ids in owners.items()
           if len(ids) >= 3 or (len(ids) == 2 and len({names[i] for i in ids}) == 2)]
    for w in ways:
        if (w.get("tags") or {}).get("junction") == "roundabout":
            pts += [(round(g["lat"], 5), round(g["lon"], 5)) for g in w.get("geometry", [])]
    return [Point(*to_l93.transform(lo, la)) for la, lo in set(pts)]


def junction_points(over_path):
    """Vraies intersections : sommets partages par >= 3 ways, ou par 2 ways de noms
    differents (evite les faux positifs de segmentation OSM), + sommets des ways
    taguees junction=roundabout."""
    ways = json.loads(over_path.read_text(encoding="utf-8"))["elements"]
    return junction_points_from_ways(ways)


def main():
    idx_path = CACHE / "photos_index.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8"))

    # 1. coordonnees de capture (reutilise ce qui existe deja)
    todo = [m for v in idx.values() for m in v["photos"] if m.get("pic") and m.get("clat") is None]
    print(f"{len(todo)} coordonnees de capture a recuperer")
    for i, m in enumerate(todo):
        try:
            r = requests.get(f"{API}/pictures/{m['pic']}", headers=UA, timeout=15)
            r.raise_for_status()
            lo, la = r.json()["geometry"]["coordinates"][:2]
            m["clon"], m["clat"] = round(lo, 7), round(la, 7)
        except Exception as e:
            print("  coords KO", m["pic"], e)
        if (i + 1) % 25 == 0:
            idx_path.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
            print(f"  {i + 1}/{len(todo)}", flush=True)

    # 2. distance a l'intersection la plus proche (jonctions du territoire de la section)
    import pandas as pd
    terr_of = {}
    for p in sorted(CACHE.glob("sections_*.pkl")):
        name = p.stem.split("sections_", 1)[1]
        for k in pd.read_pickle(p).mnt_id.astype("int64").astype(str):
            terr_of[k] = name
    jps = {}
    for name, fn in (("villefranche", "overpass_villefranche_now.json"),
                     ("lyon_metropole", "overpass_lyon_metropole.json")):
        p = CACHE / fn
        if p.exists():
            jps[name] = junction_points(p)
            print(f"{len(jps[name])} sommets d'intersection ({name})")
    # secours hors-ligne : jonctions deduites du reseau Fluxelo (build_junctions.py)
    # — generique : tout cache/junctions_<terr>.json est pris en compte
    flx_jps = {}
    for p in sorted(CACHE.glob("junctions_*.json")):
        name = p.stem.split("junctions_", 1)[1]
        if name not in jps:
            flx_jps[name] = [Point(x, y)
                             for x, y in json.loads(p.read_text(encoding="utf-8"))["points"]]
            print(f"{len(flx_jps[name])} intersections fluxelo ({name})")

    # Lyon : pas de cache global (requete unique trop lourde pour Overpass) —
    # on recupere les ways autour de chaque section (around:500m, cache par section)
    lyon_cache_path = CACHE / "overpass_lyon_sections.json"
    lyon_ways = json.loads(lyon_cache_path.read_text(encoding="utf-8")) \
        if lyon_cache_path.exists() else {}
    # si les jonctions Fluxelo existent deja, inutile de taper Overpass (secours suffisant)
    todo_lyon = [] if ("lyon_metropole" in jps or "lyon_metropole" in flx_jps) else \
        [sk for sk in idx if terr_of.get(sk) == "lyon_metropole" and sk not in lyon_ways]
    if todo_lyon:
        import time
        print(f"{len(todo_lyon)} sections lyon : ways overpass autour des troncons")
        for i, sk in enumerate(todo_lyon):
            v = idx[sk]
            q = f"way[highway](around:500,{v['lat']},{v['lon']});out geom;"
            try:
                r = requests.post("https://overpass.kumi.systems/api/interpreter",
                                  data={"data": q}, headers=UA, timeout=120)
                r.raise_for_status()
                lyon_ways[sk] = [el for el in r.json().get("elements", []) if el.get("type") == "way"]
            except Exception as ex:
                print(f"  overpass KO {sk}: {ex}")
                lyon_ways[sk] = []
            if (i + 1) % 20 == 0:
                lyon_cache_path.write_text(json.dumps(lyon_ways), encoding="utf-8")
                print(f"  {i + 1}/{len(todo_lyon)}")
            time.sleep(0.5)
        lyon_cache_path.write_text(json.dumps(lyon_ways), encoding="utf-8")

    def section_junctions(sk):
        t = terr_of.get(sk)
        if t in jps:
            return jps[t]
        if t == "lyon_metropole" and lyon_ways.get(sk):
            return junction_points_from_ways(lyon_ways[sk])
        return flx_jps.get(t, [])

    for sk, v in idx.items():
        jp = section_junctions(sk)
        for m in v["photos"]:
            if m.get("clat") is None or not jp:
                continue
            p = Point(*to_l93.transform(m["clon"], m["clat"]))
            m["d_junc"] = round(min(j.distance(p) for j in jp), 1)

    idx_path.write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    print("photos_index.json mis a jour")

    # 3. rapport : sections revues dont la photo choisie est sur un carrefour
    rev = json.loads((DATA / "photo_review.json").read_text(encoding="utf-8"))
    print("\nsections revues (distance a l'intersection) :")
    for sk, r in rev.items():
        if not r.get("ok") or sk not in idx:
            continue
        ms = [m for m in idx[sk]["photos"] if m.get("d_junc") is not None]
        cur = next((m for m in ms if m["file"] == r["photo"]), None)
        if cur is None:
            continue
        alts = sorted((m for m in ms if m["file"] != r["photo"]), key=lambda m: -m["d_junc"])
        alt = alts[0] if alts else None
        mark = " <== sur carrefour" if cur["d_junc"] < 15 else ""
        print(f"  {v_name(idx, sk)[:34]:34} choisi d={cur['d_junc']:5.1f} m{mark}" +
              (f" | alt {alt['file'].split('_')[-1]} d={alt['d_junc']:5.1f} sc={alt.get('score')}" if alt else ""))


def v_name(idx, sk):
    return idx[sk]["name"]


if __name__ == "__main__":
    main()
