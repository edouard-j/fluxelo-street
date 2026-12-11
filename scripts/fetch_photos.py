"""Telecharge et recadre les photos Panoramax des sections du vivier.

Pour chaque section eligible : recherche Panoramax (< 3 ans), candidats a <= DIST_MAX m
tries par proximite du milieu du troncon, jusqu'a MAX_CAND photos/section.
- Pre-filtre carrefour AVANT telechargement : un candidat pris a < JUNC_DIST m
  d'une intersection du reseau Fluxelo est ecarte (localisation ambigue) —
  evite des Mo de HD et du recadrage pour des photos qui seraient rejetees.
- 360 : recadrage perspective. Direction (fwd/back) et pitch choisis par un auto-score
  « rue visible » (bas d'image = chaussée, pas de ciel dominant) parmi 2 caps x 5 pitchs.
- Photo plate alignee <= 30 deg avec l'axe : HD telechargee telle quelle.
- d_junc + coordonnees de capture (clat/clon, geometrie STAC) sont stockes dans
  l'index : photo_geo n'a plus besoin de l'appel /pictures/<id> par photo.
- Controle qualite EN LIGNE (memes regles que photo_quality.py) + arret anticipe :
  on stoppe des que target + --margin sections du territoire ont une photo
  eligible. Bareme PM par population (--pop N) : <=150 000 hab -> 30 captures,
  <=250 000 -> 40, au-dela -> 50 ; --target force une valeur, 0 = tout couvrir.

Sorties :
  cache/photos/<seckey>_<n>.jpg   (1600x900, ~200 Ko)
  cache/photos_index.json        (metadonnees privees completes par photo)

Les reponses API sont cachees dans cache/pano_search/ : relancer est gratuit.

Usage : .venv\\Scripts\\python.exe scripts\\fetch_photos.py [--territoire villefranche]
        [--limit N] [--dist 15] [--junc-dist 15] [--target 30] [--margin 20]
        [--wide]   (wide = vivier large >=80m/>=300v/j)
"""
import sys, io, json, time, pathlib, argparse
import numpy as np, pandas as pd, requests
from PIL import Image
# panospheres Panoramax HD (jusqu'a ~150 Mpx) : source de confiance, la limite
# anti-DoS par defaut de Pillow (89,5 Mpx) n'a pas lieu de s'appliquer
Image.MAX_IMAGE_PIXELS = 200_000_000

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from panolib import search_line, describe, persp, UA, to_ll
from photo_quality import metrics, judge

sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")
MIN_DT = "2023-11-20"  # aujourd'hui - 3 ans
CODE_NAME = r"^[A-Z]{1,2}\d+[a-z]?(\s|$)"
PITCHES = (8, -8, 0, 16, -16)
ROLLS = (-40, -30, -20, -10, 0, 10, 20, 30, 40)

def angdiff(a, b):
    return min((a - b) % 360, (b - a) % 360)

def street_score(arr):
    """Heuristique « voit-on la rue ? » : bas-centre = chaussee (peu saturee, luminosite moyenne),
    haut = un peu de ciel/horizon (le juge qualite rejette les vues plongees sans ciel
    et les hauts de cadre bouchés : le cadrage doit viser l'horizon, pas le sol)."""
    a = arr.astype(np.float32)
    mx, mn = a.max(-1), a.min(-1)
    sat = (mx - mn) / (mx + 1e-3)
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    H, W = lum.shape
    y0 = int(H * 0.55)
    road_l, road_s = lum[y0:, int(W * 0.15): int(W * 0.85)], sat[y0:, int(W * 0.15): int(W * 0.85)]
    road_frac = ((road_s < 0.16) & (road_l > 35) & (road_l < 185)).mean()
    sky_frac = (lum[: int(H * 0.25)] > 200).mean()
    dark_top = float((lum[: int(H * 0.5)] < 90).mean())  # haut bouche : canopee/equipement
    fill_frac = ((sat < 0.13) & (lum > 70) & (lum < 235)).mean()  # mur/sol uniforme plein cadre
    return float(road_frac + 0.30 * min(sky_frac, 0.22)
                 - 0.9 * max(0.0, sky_frac - 0.45)
                 - 0.8 * max(0.0, dark_top - 0.45)
                 - 1.2 * max(0.0, fill_frac - 0.62))

def best_crop(img, az, bearing):
    """Recherche fwd/back x PITCHES x ROLLS sur rendu reduit (rapide), puis rend le meilleur en pleine res.
    Retourne (image PIL, cap, pitch, roll, score)."""
    arr = np.array(img)
    small = np.array(img.resize((img.width // 2, img.height // 2), Image.BILINEAR))
    best = None
    if az is None:
        # azimut absent : balayage complet du cercle, cap indetermine
        yaw_caps = [(float(y), None) for y in range(-180, 180, 30)]
    else:
        yaw_caps = [(((cap - az + 180) % 360) - 180, cap)
                    for cap in (bearing, (bearing + 180) % 360)]
    for yaw, cap in yaw_caps:
        for pitch in PITCHES:
            for roll in ROLLS:
                out = persp(small, yaw, pitch=pitch, roll=roll, hfov=90, W=800, H=450)
                sc = street_score(out)
                if best is None or sc > best[4]:
                    best = (yaw, cap, pitch, roll, sc)
    yaw, cap, pitch, roll, sc = best
    out = persp(arr, yaw, pitch=pitch, roll=roll, hfov=90)
    return Image.fromarray(out), cap, pitch, roll, sc

def luminance(img):
    a = np.asarray(img, dtype=np.float32)
    return float((0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]).mean())

def pool(name, wide=False):
    s = pd.read_pickle(CACHE / f"sections_{name}.pkl")
    min_len, min_t = (80, 300) if wide else (100, 500)
    ratio_ok = (s["2s_tmja"] == 0) | ((s["2s_tmja"] / s.s12_tmja).between(1.6, 2.6))
    p = s[s.fow.isin([2, 3]) & (s.frc > 0) & s.routename.notna()
          & ~s.routename.fillna("").str.match(CODE_NAME)
          & (s.len_m >= min_len) & (s.tmja2 >= min_t) & ratio_ok].copy()
    p["seckey"] = p.mnt_id.astype("int64").astype(str)
    return p.sort_values("len_m", ascending=False)

def load_junctions(name):
    """Intersections du reseau Fluxelo (Lambert-93, array Nx2).
    Lit cache/junctions_<name>.json, le recalcule via build_junctions si absent."""
    f = CACHE / f"junctions_{name}.json"
    if f.exists():
        pts = json.loads(f.read_text(encoding="utf-8"))["points"]
    else:
        from build_junctions import compute_points
        s = pd.read_pickle(CACHE / f"sections_{name}.pkl")
        pts = compute_points(s)
        f.write_text(json.dumps({"points": pts}), encoding="utf-8")
    return np.asarray(pts, dtype=float) if pts else None


def load_bans():
    """Photos a ne jamais reprendre : data/photo_ban.json -> (pics, hd urls).
    Format : {"<seckey>": {"pics": ["..."], "hd": ["..."]}}."""
    f = pathlib.Path("data") / "photo_ban.json"
    if not f.exists():
        return set(), set()
    ban = json.loads(f.read_text(encoding="utf-8"))
    pics, hd = set(), set()
    for v in ban.values():
        pics.update(str(x) for x in v.get("pics", []))
        hd.update(v.get("hd", []))
    return pics, hd


def communes_geom(name, spec):
    """Geom union des communes demandees (codes INSEE ou noms) depuis
    cache/communes_<name>.geojson (construit par build_communes.py)."""
    import unicodedata
    from shapely.geometry import shape
    from shapely.ops import unary_union
    f = CACHE / f"communes_{name}.geojson"
    if not f.exists():
        sys.exit(f"{f} absent — lancer d'abord : "
                 f"scripts\\build_communes.py {name} --codes|--names|--epci ...")
    feats = json.loads(f.read_text(encoding="utf-8"))["features"]
    wanted = [s.strip() for s in spec.split(",") if s.strip()]
    norm = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s.lower())
                           if not unicodedata.combining(c))
    picked = []
    for w in wanted:
        hits = [ft for ft in feats
                if ft["properties"]["code"] == w
                or norm(ft["properties"].get("nom") or "") == norm(w)]
        if not hits:
            hits = [ft for ft in feats
                    if norm(w) in norm(ft["properties"].get("nom") or "")]
        if not hits:
            sys.exit(f"commune « {w} » absente de {f} — verifier le nom "
                     f"ou relancer build_communes.py {name}")
        if len(hits) > 1:
            print(f"   « {w} » : {len(hits)} communes matchent, toutes retenues "
                  f"({', '.join(h['properties']['nom'] for h in hits[:4])}...)")
        picked += hits
    if not picked:
        sys.exit("aucune commune retenue")
    geoms = [shape(ft["geometry"]) for ft in picked]
    print(f"filtre communes : {len(picked)} polygone(s) — "
          + ", ".join(f"{ft['properties']['nom']} ({ft['properties']['code']})"
                      for ft in picked[:8])
          + ("..." if len(picked) > 8 else ""))
    return unary_union(geoms)


def filter_communes(p, geom):
    """Garde les sections dont le centroïde (lon/lat WGS84) est dans geom."""
    from shapely.geometry import Point
    keep = [geom.covers(Point(lo, la)) for lo, la in zip(p.lon, p.lat)]
    out = p[pd.Series(keep, index=p.index)]
    print(f"  -> {len(out)}/{len(p)} sections dans les communes")
    return out


def search_cached(row, dist):
    f = CACHE / "pano_search" / f"{row.seckey}_{int(dist)}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    try:
        feats = search_line(row.geometry, MIN_DT, margin=max(25, dist + 10))
    except Exception as e:
        print(f"    search ERR {row.routename}: {e}")
        return []
    f.write_text(json.dumps(feats), encoding="utf-8")
    time.sleep(0.12)
    return feats

def pick_candidates(row, feats, dist, jpts=None, junc_dist=15.0, banned=None):
    """Candidats <= dist m du troncon. Retourne (kept, n_junc_rej).

    Pre-filtre : un candidat a < junc_dist m d'une intersection Fluxelo (jpts,
    array Nx2 L93) est ecarte avant telechargement — meme seuil que le rejet
    « carrefour » de photo_quality.py, applique sans avoir vu l'image.
    banned = (set(pic ids str), set(hd urls)) : photos a ne jamais reprendre
    (data/photo_ban.json, alimente par photo_admin.py).
    """
    from shapely.geometry import Point
    out = []
    n_junc = 0
    for f in feats:
        try:
            d = describe(f, row.geometry)
        except Exception:
            continue
        if banned and (str(d["id"]) in banned[0] or d["hd"] in banned[1]):
            continue
        if d["d"] > dist:
            continue
        if jpts is not None:
            dj = float(np.hypot(jpts[:, 0] - d["pt"].x, jpts[:, 1] - d["pt"].y).min())
            d["d_junc"] = round(dj, 1)
            if dj < junc_dist:
                n_junc += 1
                continue
        lo, la = to_ll.transform(d["pt"].x, d["pt"].y)
        d["clon"], d["clat"] = round(lo, 7), round(la, 7)
        d["mid"] = d["pt"].distance(Point(row.mx, row.my))
        if d["is360"]:
            d["kind"] = "360"
        else:
            if d["az"] is None:
                continue
            if angdiff(d["az"] % 180, row.bearing % 180) > 30:
                continue
            d["kind"] = "flat"
        out.append(d)
    out.sort(key=lambda c: (c["kind"] != "flat", c["d"], c["mid"]))
    # diversite de position : ecarter les candidats quasi superposes (< 25 m) au premier choisi
    kept = []
    for c in out:
        if all(c["pt"].distance(k["pt"]) >= 25 for k in kept):
            kept.append(c)
    return kept, n_junc

def fetch_one(row, cand, n):
    seckey = row.seckey
    fn = CACHE / "photos" / f"{seckey}_{n}.jpg"
    meta = dict(seckey=seckey, n=n, file=fn.name, kind=cand["kind"], pic=cand["id"], d=round(cand["d"], 1),
                mid=round(cand["mid"], 1), date=cand["date"], az=cand["az"], producer=cand["producer"],
                license=cand["license"], hd_url=cand["hd"],
                d_junc=cand.get("d_junc"), clon=cand.get("clon"), clat=cand.get("clat"))
    if fn.exists():
        return meta
    try:
        rr = requests.get(cand["hd"], headers=UA, timeout=60)
        rr.raise_for_status()
    except Exception as e:
        print(f"    HD ERR {seckey}: {e}")
        return None
    img = Image.open(io.BytesIO(rr.content)).convert("RGB")
    if cand["kind"] == "360":
        try:
            out, cap, pitch, roll, sc = best_crop(img, cand["az"], row.bearing)
        except Exception as e:
            print(f"    CROP ERR {seckey}: {e}")
            return None
        meta.update(cap=round(cap, 1) if cap is not None else None,
                    pitch=pitch, roll=roll, score=round(sc, 3))
    else:
        out = img.resize((1600, 900)) if img.size != (1600, 900) else img
        meta.update(cap=None, pitch=None, roll=None, score=None)
    out.save(fn, quality=85)
    meta["lum"] = round(luminance(out.resize((160, 90))), 1)
    return meta

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--territoire", default="villefranche")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dist", type=float, default=15)
    ap.add_argument("--junc-dist", type=float, default=15,
                    help="rejet des candidats a < N m d'un carrefour Fluxelo (0 = desactive)")
    ap.add_argument("--target", type=int, default=None,
                    help="arret des que N sections du territoire ont une photo de qualite (0 = tout couvrir)")
    ap.add_argument("--pop", type=int, default=None,
                    help="population du territoire -> cible auto (<=150k: 30, <=250k: 40, >250k: 50)")
    ap.add_argument("--margin", type=int, default=None,
                    help="sections supplementaires au-dela de --target "
                         "(defaut : min(20, max(5, target/2)) — proportionnel)")
    ap.add_argument("--seuil", type=float, default=0.45,
                    help="score qualite minimal (meme defaut que photo_quality.py)")
    ap.add_argument("--max-cand", type=int, default=2)
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--all-sections", action="store_true", help="toutes les sections, pas une par rue")
    ap.add_argument("--sample", type=int, default=0, help="echantillon aleatoire de N sections")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--communes", default=None,
                    help="filtre spatial : codes INSEE et/ou noms separes par des virgules "
                         "(cache/communes_<slug>.geojson via build_communes.py)")
    ap.add_argument("--refetch", action="store_true",
                    help="reessaie les sections deja traitees : ajoute des candidats "
                         "inedits (pic ni indexe ni banni) sans perdre les metas existantes")
    a = ap.parse_args()

    p = pool(a.territoire, a.wide)
    if a.communes:
        p = filter_communes(p, communes_geom(a.territoire, a.communes))
    if not a.all_sections:
        p = p.drop_duplicates("routename")
    if a.sample:
        p = p.sample(min(a.sample, len(p)), random_state=a.seed)
    if a.limit:
        p = p.head(a.limit)
    jpts = load_junctions(a.territoire) if a.junc_dist > 0 else None
    print(f"{len(p)} sections a couvrir (dist<={a.dist} m, <= {a.max_cand} photos/section" +
          (f", pre-filtre carrefour < {a.junc_dist} m sur {len(jpts)} intersections)"
           if jpts is not None else ")"))

    idx_path = CACHE / "photos_index.json"
    index = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {}
    dirty = {}  # sections ecrites par CE run — fusion au disque a chaque sauvegarde
    def save():
        disk = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {}
        disk.update(dirty)
        idx_path.write_text(json.dumps(disk, ensure_ascii=False), encoding="utf-8")
    done = 0
    n_junc_rej = 0
    pool_keys = set(p.seckey)
    banned = load_bans()
    if banned[0] or banned[1]:
        print(f"{len(banned[0])} pics / {len(banned[1])} urls bannis (photo_ban.json)")

    def n_quality():
        """Sections DU TERRITOIRE avec >=1 photo eligible (l'index est mutualise)."""
        return sum(
            1 for sk in pool_keys
            if sk in index
            and any(m.get("qok") and (m.get("q") or 0) >= a.seuil for m in index[sk]["photos"]))

    target = a.target
    if target is None:
        target = 50 if (a.pop or 0) > 250_000 else 40 if (a.pop or 0) > 150_000 else 30
    margin = a.margin if a.margin is not None \
        else (min(20, max(5, target // 2)) if target else 0)
    stop_at = target + margin if target else 0
    if stop_at:
        print(f"cible : {target} sections qualite + {margin} de marge = arret a {stop_at}")
    for _, row in p.iterrows():
        prev = index.get(row.seckey, {}).get("photos", [])
        fresh = bool(prev) and all(
            (CACHE / "photos" / m["file"]).exists() for m in prev)
        if fresh and not a.refetch:
            done += 1
            continue
        feats = search_cached(row, a.dist)
        cands, nj = pick_candidates(row, feats, a.dist, jpts, a.junc_dist, banned)
        n_junc_rej += nj
        metas = []
        if a.refetch and prev:
            # conserve les photos existantes, complete avec des candidats inedits
            known = {str(m.get("pic")) for m in prev}
            cands = [c for c in cands if str(c["id"]) not in known]
            metas = list(prev)
        cands = cands[: a.max_cand]
        for n, c in enumerate(cands, start=len(metas)):
            m = fetch_one(row, c, n)
            if m:
                # controle qualite en ligne : meme juge que photo_quality.py
                fn = CACHE / "photos" / m["file"]
                try:
                    m["qm"] = metrics(fn)
                except Exception:
                    m["qm"] = None
                m["q"], m["qok"], m["qreasons"] = judge(m, {"bearing": row.bearing})
                metas.append(m)
                time.sleep(0.08)
        index[row.seckey] = dict(name=row.routename, tmja2=float(row.tmja2), bearing=round(float(row.bearing), 1),
                                 lon=round(float(row.lon), 6), lat=round(float(row.lat), 6), n_cand=len(cands), photos=metas)
        dirty[row.seckey] = index[row.seckey]
        done += 1
        if done % 10 == 0:
            save()
            print(f"  {done}/{len(p)} sections traitees")
        if stop_at and n_quality() >= stop_at:
            print(f"cible atteinte : {n_quality()} sections avec photo de qualite"
                  f" (target {target} + marge {margin})")
            break
    save()
    with_photo = sum(1 for v in index.values() if v["photos"])
    print(f"TERMINE : {with_photo}/{len(index)} sections avec >=1 photo" +
          (f" | {n_junc_rej} candidats ecartes avant telechargement (carrefour)"
           if n_junc_rej else ""))

if __name__ == "__main__":
    main()
