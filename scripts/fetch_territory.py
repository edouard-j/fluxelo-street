"""Recupere le polygone communal d'un territoire via Nominatim -> cache/territory_<nom>.geojson.

Etape 0 du pipeline « nouvelle ville » : le polygone sert a build_sections.py
(filtrage des arcs) puis a toute la chaîne.

Usage : .venv\\Scripts\\python.exe scripts\\fetch_territory.py <nom> "<requete>"
Exemples :
  .venv\\Scripts\\python.exe scripts\\fetch_territory.py besancon "Besançon, Doubs, France"
  .venv\\Scripts\\python.exe scripts\\fetch_territory.py poitiers "Poitiers, Vienne, France"
"""
import sys, json, time, pathlib
import requests

sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")
UA = {"User-Agent": "tmja-poc-street/0.2 (internal research, local use)"}


def fetch(name, query):
    f = CACHE / f"territory_{name}.geojson"
    if f.exists():
        print(f"{f} existe deja — suppression manuelle requise pour refetcher")
        return
    r = requests.get("https://nominatim.openstreetmap.org/search",
                     params={"q": query, "format": "jsonv2", "polygon_geojson": 1,
                             "limit": 8, "countrycodes": "fr"},
                     headers=UA, timeout=30)
    r.raise_for_status()
    res = r.json()
    time.sleep(1.2)
    for x in res:
        print("   cand:", x["osm_type"], x["osm_id"], x["category"], x["type"],
              x["display_name"][:80], x["geojson"]["type"])
    pick = next((x for x in res if x["category"] == "boundary"
                 and x["geojson"]["type"] in ("Polygon", "MultiPolygon")), None)
    if pick is None:
        sys.exit("aucun polygone boundary trouve — preciser la requete")
    f.write_text(json.dumps(pick["geojson"]), encoding="utf-8")
    print(f"-> {f}  OSM {pick['osm_type']} {pick['osm_id']}  {pick['display_name'][:90]}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    fetch(sys.argv[1], sys.argv[2])
