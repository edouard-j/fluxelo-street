"""Produit cache/sections_<slug>.pkl depuis N'IMPORTE QUELLE source de trafic.

Alternative externe a build_sections.py (qui exige le format GeoPackage
Fluxelo : reseau.gpkg + reseau_mnt.gpkg + trafics*.csv + clef count_id
proprietaire). Ici, l'utilisateur fournit ses propres segments routiers
avec un TMJA 2 sens, et le pkl obtenu est consomme tel quel par toute la
chaine publique : fetch_photos.py, photo_quality.py, select_corpus.py,
publish.py.

Entree (une seule option --input) :
  - GeoJSON : FeatureCollection / Feature / geometrie,features LineString
    en WGS84 (EPSG:4326). Proprietes par feature :
      name      (requis) nom de la rue
      tmja      (requis) TMJA 2 sens, vehicules/jour
      lanes     (optionnel) nombre de voies total
      speed     (optionnel) vitesse km/h
      oneway    (optionnel) true/false -> sens_unique
      frc       (optionnel) classe fonctionnelle 0-8 (defaut 4)
      fow       (optionnel) 1|2|3 (defaut 2 ; le vivier exige 2 ou 3)
      id        (optionnel) identifiant stable -> mnt_id
  - CSV : memes colonnes, geometrie dans une colonne `wkt`
    (LINESTRING(lon lat, lon lat, ...)).

Colonnes du pkl : tout le schema consomme par les scripts downstream
(mnt_id, routename, geometry L93, len_m, bearing, lon, lat, mx, my,
tmja2, s12_tmja, 2s_tmja, fow, frc, ft_/tf_ lanes+speed, sens) + les
colonnes Fluxelo-only (count_id, azimut, capa, net2class, part_res, k,
emprise, length_seg, s1/s2_tmja, tmja2_src) renommees/neutralisees pour
une compatibilite drop-in. Ces colonnes ne sont lues par aucun script
aval : leurs valeurs sont des placeholders documentes.

mnt_id : hash stable (sha1 nom+geometrie) dans une plage haute
[8e15, 8e15+1e12[ — sans collision avec les ids Fluxelo (~1,25e13) ni
entre territoires generiques.

Usage : .venv\\Scripts\\python.exe scripts\\build_sections_generic.py <slug> --input rutes.geojson [--force]
"""
import sys, json, math, hashlib, argparse
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import shape, mapping, LineString
from shapely.wkt import loads as wkt_loads

sys.stdout.reconfigure(encoding="utf-8")
CACHE = __import__("pathlib").Path("cache")

# colonnes lues en aval par fetch_photos / photo_quality / select_corpus /
# publish / build_junctions / photo_geo — la liste complete du schema
# historique est reproduite pour un pkl drop-in compatible.
SCHEMA = [
    "id", "count_id", "part_res", "routename", "fow", "sens",
    "azimut_s1", "azimut_s2", "length_seg", "ft_capa", "tf_capa",
    "ft_lanes", "tf_lanes", "ft_speed", "tf_speed", "frc",
    "geometry", "len_m", "bearing", "mx", "my", "lon", "lat", "mnt_id",
    "tmja2", "s12_tmja", "2s_tmja", "s1_tmja", "s2_tmja", "tmja2_src",
    "k", "emprise", "net2class",
]

MNT_BASE = 8_000_000_000_000_000   # plage haute : pas de collision Fluxelo
MNT_SPAN = 1_000_000_000_000


def stable_mnt_id(name, geom):
    """Id stable et unique par rue : sha1(nom + coords arrondies) -> plage haute."""
    coords = "|".join(f"{x:.5f},{y:.5f}" for x, y in geom.coords)
    h = int(hashlib.sha1(f"{name}|{coords}".encode()).hexdigest()[:12], 16)
    return MNT_BASE + (h % MNT_SPAN)


def bearing_of(line):
    """Cap du troncon au milieu (meme regle que build_sections.py)."""
    L = line.length
    a = line.interpolate(max(L / 2 - 10, 0))
    b = line.interpolate(min(L / 2 + 10, L))
    return math.degrees(math.atan2(b.x - a.x, b.y - a.y)) % 360


def _prop(props, *names, default=None):
    for n in names:
        if n in props and props[n] not in (None, ""):
            return props[n]
    return default


def read_geojson(path):
    data = json.loads(open(path, encoding="utf-8").read())
    if data.get("type") == "FeatureCollection":
        feats = data["features"]
    elif data.get("type") == "Feature":
        feats = [data]
    else:  # geometrie brute : une seule section
        feats = [{"type": "Feature", "geometry": data, "properties": {}}]
    rows = []
    for ft in feats:
        geom = ft.get("geometry")
        if not geom or geom.get("type") != "LineString":
            continue
        try:
            line = shape(geom)
        except Exception:
            continue
        props = ft.get("properties") or {}
        rows.append((props, line))
    return rows


def read_csv(path):
    df = pd.read_csv(path)
    if "wkt" not in df.columns:
        sys.exit("CSV : colonne 'wkt' (LINESTRING(lon lat, ...)) requise")
    rows = []
    for _, r in df.iterrows():
        try:
            line = wkt_loads(str(r["wkt"]))
        except Exception:
            continue
        if not isinstance(line, LineString):
            continue
        rows.append((r.to_dict(), line))
    return rows


def to_float(v, default=np.nan):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def build(slug, src, force=False):
    out = CACHE / f"sections_{slug}.pkl"
    if out.exists() and not force:
        sys.exit(f"{out} existe deja (utiliser --force pour reconstruire)")

    rows = read_geojson(src) if src.lower().endswith(".geojson") else read_csv(src)
    if not rows:
        sys.exit("aucune ligne exploitable dans l'entree (LineString + name + tmja requis)")

    recs = []
    seen_ids = set()
    skipped = 0
    for props, line4326 in rows:
        name = _prop(props, "name", "routename", "ref", "nom")
        tmja = to_float(_prop(props, "tmja", "tmja2", "tmja_2s", "traffic"))
        if not name or not np.isfinite(tmja) or tmja <= 0:
            skipped += 1
            continue
        name = str(name).strip()
        oneway = str(_prop(props, "oneway", "sens_unique", default="")).lower() in ("true", "1", "yes", "oui")
        lanes = to_float(_prop(props, "lanes", "voie", "voies"), default=np.nan)
        speed = to_float(_prop(props, "speed", "maxspeed", "vmax"), default=np.nan)
        frc = int(to_float(_prop(props, "frc"), default=4))
        fow = int(to_float(_prop(props, "fow"), default=2))
        fow = fow if fow in (1, 2, 3) else 2
        frc = frc if 0 <= frc <= 8 else 4

        # reproduction du pipeline build_sections : WGS84 -> L93, milieu, cap
        g = gpd.GeoSeries([line4326], crs=4326).to_crs(2154).iloc[0]
        mid = g.interpolate(0.5, normalized=True)
        ll = gpd.GeoSeries(gpd.points_from_xy([mid.x], [mid.y]), crs=2154).to_crs(4326).iloc[0]

        mnt_id = int(_prop(props, "id", "mnt_id", default=0) or 0)
        if mnt_id <= 0:
            mnt_id = stable_mnt_id(name, g)
        while mnt_id in seen_ids:
            mnt_id += 1
        seen_ids.add(mnt_id)

        L = float(lanes) if np.isfinite(lanes) and lanes > 0 else np.nan
        if np.isfinite(L):
            if oneway:
                ft_lanes, tf_lanes = L, 0.0
            else:
                ft_lanes, tf_lanes = math.ceil(L / 2), math.floor(L / 2)
        else:
            ft_lanes = tf_lanes = np.nan
        ft_speed = tf_speed = speed if np.isfinite(speed) else np.nan

        rec = dict(
            id=mnt_id, count_id=mnt_id, part_res=np.nan, routename=name,
            fow=fow, sens=1.0 if oneway else np.nan,
            azimut_s1=np.nan, azimut_s2=np.nan, length_seg=np.nan,
            ft_capa=np.nan, tf_capa=np.nan,
            ft_lanes=ft_lanes, tf_lanes=tf_lanes, ft_speed=ft_speed, tf_speed=tf_speed,
            frc=frc, geometry=g, len_m=float(g.length), bearing=bearing_of(g),
            mx=float(mid.x), my=float(mid.y),
            lon=float(ll.x), lat=float(ll.y), mnt_id=mnt_id,
            tmja2=float(tmja), s12_tmja=float(tmja),
            s1_tmja=np.nan, s2_tmja=np.nan, tmja2_src="generic",
            k=np.nan, emprise=np.nan, net2class=np.nan,
        )
        rec["2s_tmja"] = 0.0
        recs.append(rec)

    if not recs:
        sys.exit("aucune section valide : name + tmja > 0 requis sur chaque ligne")

    s = pd.DataFrame(recs)[SCHEMA]
    s = gpd.GeoDataFrame(s, geometry="geometry", crs=2154)
    CACHE.mkdir(exist_ok=True)
    s.to_pickle(out)
    print(f"{slug}: {len(s)} sections ecrites dans {out} "
          f"({skipped} ligne(s) ignoree(s) : name/tmja manquant)")
    print("suite : fetch_photos.py --territoire " + slug +
          " puis photo_quality.py, select_corpus.py, publish.py")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", help="cle territoire (cache/sections_<slug>.pkl)")
    ap.add_argument("--input", required=True, help="fichier .geojson ou .csv")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    build(a.slug, a.input, a.force)
