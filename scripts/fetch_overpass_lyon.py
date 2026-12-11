"""Recupere le reseau routier OSM de la Metropole de Lyon pour le calcul de
distance aux intersections (photo_geo.py).

Strategie : bbox decoupee en tuiles (requetes sequentielles, miroirs en
fallback) puis fusion + dedoublonnage des ways.
"""
import json, time, requests, pathlib

BBOX = (45.55, 4.68, 45.95, 5.07)  # S, W, N, E
TILES = 3
MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
UA = {"User-Agent": "fluxelo-tmja-poc/1.0"}
OUT = pathlib.Path("cache/overpass_lyon_metropole.json")


def fetch_tile(s, w, n, e):
    q = f"way[highway]({s:.4f},{w:.4f},{n:.4f},{e:.4f});out geom;"
    for m in MIRRORS:
        for t in range(3):
            try:
                r = requests.post(m, data={"data": q}, timeout=600, headers=UA)
                r.raise_for_status()
                return r.json().get("elements", [])
            except Exception as ex:
                print(f"  {m} essai {t + 1} : {ex}", flush=True)
                time.sleep(8)
    return []


def main():
    s0, w0, n0, e0 = BBOX
    ds, dw = (n0 - s0) / TILES, (e0 - w0) / TILES
    ways, seen = [], set()
    for i in range(TILES):
        for j in range(TILES):
            s, w = s0 + i * ds, w0 + j * dw
            n, e = s + ds, w + dw
            print(f"tuile {i},{j} [{s:.3f},{w:.3f} -> {n:.3f},{e:.3f}]", flush=True)
            els = fetch_tile(s, w, n, e)
            for el in els:
                if el.get("type") == "way" and el["id"] not in seen:
                    seen.add(el["id"])
                    ways.append(el)
            print(f"  +{len(els)} ways (cumul {len(ways)})", flush=True)
            time.sleep(3)
    OUT.write_text(json.dumps({"elements": ways}, ensure_ascii=False), encoding="utf-8")
    print(f"ecrit {OUT} : {len(ways)} ways")


if __name__ == "__main__":
    main()
