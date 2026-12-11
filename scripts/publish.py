"""Construit dist/ (artefact PUBLIC statique) depuis le corpus prive + app/.

Regles de protection (AGENTS §13bis) :
- liste blanche : index.html, comprendre.html, style.css, game.js, vendor/leaflet/*, photos/NNN.jpg, data/game.js ;
- TMJA publies arrondis a 2 chiffres significatifs (publish_tmja) — jamais les valeurs exactes ;
- jamais de count_id / mnt_id / frc / scores / residus dans dist/ ;
- identifiants publics = ids sequentiels stables (s01, s02, ...) ;
- geometries : uniquement les troncons retenus, simplifiees ~1 m, 5 decimales ;
- credits photo (producteur, licence, date, lien Panoramax) publies avec chaque photo.

Usage : .venv\\Scripts\\python.exe scripts\\publish.py [--territoire villefranche]
"""
import sys, json, shutil, pathlib, argparse
import numpy as np, pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import terrlib

sys.stdout.reconfigure(encoding="utf-8")
CACHE, DATA, APP, DIST = pathlib.Path("cache"), pathlib.Path("data"), pathlib.Path("app"), pathlib.Path("dist")

# noms techniques -> libelles lisibles pour les credits photo (affichage joueur)
PRODUCER_LABEL = {"ign_ddc_dtce_np": "IGN", "sogefi sig": "SOGEFI"}
LICENSE_LABEL = {"etalab-2.0": "Licence Ouverte 2.0", "cc-by-sa-4.0": "CC BY-SA 4.0"}
# cles territoire -> libelle affiche ; le registre data/territories.json et
# --label ont priorite sur cette table de repli
TERR_LABEL = {"villefranche": "Villefranche-sur-Saône",
              "lyon_metropole": "Métropole de Lyon"}

def publish_tmja(v):
    """Degradation volontaire par paliers : 200 jusqu'a 2000, 500 jusqu'a 5000,
    1000 jusqu'a 10000, 2000 au-dela (retour PM : paliers lisibles)."""
    v = float(v)
    if v <= 0:
        return 0
    step = 200 if v < 2000 else 500 if v < 5000 else 1000 if v < 10000 else 2000
    return int(np.floor(v / step + 0.5) * step)

def fow_ok(r):
    return r.fow.isin([2, 3]) & (r.tmja2 > 0)


REG = terrlib.load_registry()


def terr_label(name):
    return (REG["territories"].get(name) or {}).get("label") or TERR_LABEL.get(name, name)


def terr_dir(name):
    """dir canonique du territoire (registre) — "" pour la racine dist/."""
    e = REG["territories"].get(name)
    if e is not None:
        return terrlib.rel_dir(e.get("dir"))
    return "lyon/" if name == "lyon_metropole" else (f"{name}/" if name != "villefranche" else "")


def simplify_line(coords, tol_deg=1e-5):
    """coords [[lat,lon],...] -> sous-echantillonne a ~1 m (1e-5 deg) + 5 decimales."""
    if len(coords) <= 2:
        return [[round(a, 5), round(b, 5)] for a, b in coords]
    from shapely.geometry import LineString
    g = LineString([(b, a) for a, b in coords]).simplify(tol_deg, preserve_topology=True)
    return [[round(y, 5), round(x, 5)] for x, y in g.coords]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--territoire", default="villefranche")
    ap.add_argument("--label", default=None,
                    help="libelle affiche du territoire (ex. \"Besançon\") — defaut : table connue puis cle")
    ap.add_argument("--cycle", type=int, default=4,
                    help="defis par bloc avant le bilan intermediaire (defaut 4)")
    ap.add_argument("--out", default="dist", help="dossier de sortie (dist, dist/lyon, ...)")
    a = ap.parse_args()
    if a.label:
        REG["territories"].setdefault(a.territoire, {})["label"] = a.label
    OUT = pathlib.Path(a.out)

    corpus = json.loads((DATA / f"corpus_private_{a.territoire}.json").read_text(encoding="utf-8"))
    review = json.loads((DATA / "photo_review.json").read_text(encoding="utf-8"))
    pidx = json.loads((CACHE / "photos_index.json").read_text(encoding="utf-8"))
    # vetoes photo humains : appliques a la publication meme hors eligible
    # (le filtre automatique rejette parfois la moins mauvaise vue disponible)
    ovr_path = DATA / "photo_overrides.json"
    ovr = json.loads(ovr_path.read_text(encoding="utf-8")) if ovr_path.exists() else {}

    # reperes territoire : repartition km / trafic par paliers (reseau complet)
    def terr_stats(name):
        p = CACHE / f"sections_{name}.pkl"
        if not p.exists():
            return None
        r = pd.read_pickle(p)
        r = r[fow_ok(r)].assign(km=lambda d: d.len_m / 1000)
        tot_km = float(r.km.sum())
        tot_traf = float((r.km * r.tmja2).sum())
        bands = []
        for lo, hi, label in [(0, 2000, "< 2 000"), (2000, 5000, "2 000 – 5 000"),
                              (5000, 10000, "5 000 – 10 000"), (10000, None, "> 10 000")]:
            m = (r.tmja2 >= lo) & (r.tmja2 < (hi or 1e9))
            bands.append(dict(band=label, km=round(float(r.km[m].sum())),
                              km_pct=round(100 * r.km[m].sum() / tot_km),
                              traf_pct=round(100 * (r.km[m] * r.tmja2[m]).sum() / tot_traf)))
        # mediane ponderee par la longueur : TMJA sous lequel tombe la moitie
        # des kilometres du reseau — JAMAIS une mediane par troncon (un ratio
        # de nombre de sections surestime les petites rues densement maillees)
        rr = r.sort_values("tmja2")
        med_w = float(rr.tmja2[rr.km.cumsum() >= tot_km / 2].iloc[0])
        return dict(km=round(tot_km), bands=bands,
                    km3=round(float(r.km[r.tmja2 >= 3000].sum())),
                    km10=round(float(r.km[r.tmja2 >= 10000].sum())),
                    med=publish_tmja(med_w),
                    vmax=publish_tmja(float(r.tmja2.max())),
                    label=terr_label(name))

    stats = terr_stats(a.territoire)
    # comparaison ecran de fin : les autres territoires du registre dont le
    # cache sections existe (les territoires hors registre restent au labo)
    stats_cmp = {n: terr_stats(n)
                 for n in REG.get("order", [])
                 if n != a.territoire and (CACHE / f"sections_{n}.pkl").exists()}

    if OUT.exists():
        # preserve les sous-artefacts (ex. dist/lyon/) : dossiers contenant
        # eux-memes index.html + data/game.js
        for sub in OUT.iterdir():
            if sub.is_dir() and (sub / "index.html").exists() and (sub / "data" / "game.js").exists():
                continue
            shutil.rmtree(sub) if sub.is_dir() else sub.unlink()
    (OUT / "data").mkdir(parents=True)
    (OUT / "photos").mkdir()
    shutil.copy2(APP / "index.html", OUT / "index.html")
    shutil.copy2(APP / "style.css", OUT / "style.css")
    shutil.copy2(APP / "game.js", OUT / "game.js")
    page = APP / "comprendre.html"
    if page.exists():
        shutil.copy2(page, OUT / "comprendre.html")
    shutil.copytree(APP / "vendor", OUT / "vendor")

    # ids publics sequentiels, photos renommees
    pub_ids = {}
    streets = {}
    n = 0
    for seckey, sec in sorted(corpus["sections"].items(), key=lambda kv: kv[1]["name"]):
        n += 1
        pid = f"s{n:02d}"
        pub_ids[seckey] = pid
        rev = review[seckey]
        want = ovr.get(seckey)
        meta = next((m for m in pidx[seckey]["photos"] if m["file"] == (want or rev["photo"])), None)
        if meta is None:
            meta = next(m for m in pidx[seckey]["photos"] if m["file"] == rev["photo"])
        photo_pub = f"photos/{pid}.jpg"
        # recompression web : <=1280 px q80 suffit pour l'affichage, garde dist/ leger
        from PIL import Image
        with Image.open(CACHE / "photos" / rev["photo"]) as im:
            im = im.convert("RGB")
            if max(im.size) > 1280:
                im.thumbnail((1280, 1280))
            im.save(OUT / photo_pub, "JPEG", quality=80, optimize=True)
        lic = LICENSE_LABEL.get((meta.get("license") or "").lower(), meta.get("license") or "?")
        prod = PRODUCER_LABEL.get(meta.get("producer") or "", meta.get("producer") or "Panoramax")
        credit = f"© {prod} · {lic} · {meta.get('date','?')[:4]}"
        host = "panoramax.openstreetmap.fr" if "openstreetmap" in (meta.get("hd_url") or "") else "panoramax.ign.fr"
        plink = f"https://{host}/#focus=pic&pic={meta['pic']}" if meta.get("pic") else None
        facts = []
        if 0 < sec["lanes"] <= 8:
            facts.append(f"{sec['lanes']} voie{'s' if sec['lanes'] > 1 else ''}")
        if 20 <= sec["speed"] <= 130:
            facts.append(f"{sec['speed']} km/h")
        if sec["sens_unique"]:
            facts.append("sens unique")
        streets[pid] = dict(
            name=sec["name"], photo=photo_pub, credit=credit, plink=plink,
            pico=([meta["clat"], meta["clon"]] if meta.get("clat") is not None else None),
            pcap=meta.get("cap"),
            lat=sec["lat"], lon=sec["lon"], line=simplify_line(sec["line"]),
            tmja=publish_tmja(sec["tmja2"]), facts=" · ".join(facts),
            lanes=sec["lanes"] if 0 < sec["lanes"] <= 8 else None,
            v=sec["speed"] if 20 <= sec["speed"] <= 130 else None,
            sens=bool(sec["sens_unique"]) or None,
        )

    pairs = [dict(a=pub_ids[p["a"]], b=pub_ids[p["b"]], label=p["label"], ratio=p["ratio"])
             for p in corpus["pairs"]]
    # ratios recalcules sur valeurs publiees (coherence avec l'affichage)
    # + tier de difficulte pour la progression des manches :
    #   serre/surprise gardes ; « confirme » decoupe en evident (gros ratio) / modere.
    for p in pairs:
        ta, tb = streets[p["a"]]["tmja"], streets[p["b"]]["tmja"]
        p["ratio"] = round(max(ta, tb) / max(min(ta, tb), 1), 2)
        if p["label"] == "serre":
            p["tier"] = "serre"
        elif p["label"] == "surprise":
            p["tier"] = "surprise"
        else:
            p["tier"] = "evident" if p["ratio"] >= 2.6 else "modere"

    # territoires exposables : published=true dans le registre, + le courant
    # (son artefact est en cours de construction — ses communes renvoient "./")
    cur_dir = terr_dir(a.territoire)
    expo = terrlib.published_territories(REG, current=a.territoire)
    city_links = {}
    for t, e in expo.items():
        rel = "./" if t == a.territoire else terrlib.rel_link(cur_dir, e.get("dir"))
        for c in e.get("communes") or []:
            city_links[c] = rel
    # bascule de territoire cote client : nav ordonnee canoniquement, le
    # territoire courant marque « current » (rendu en span, pas en lien)
    terr_links = [dict(id=t, label=e.get("label") or t,
                       href=terrlib.rel_link(cur_dir, e.get("dir")),
                       current=(t == a.territoire))
                  for t, e in expo.items()]
    terrprep = {t: e["prep"] for t, e in REG["territories"].items() if e.get("prep")}

    game = dict(
        title="STREET — un jeu Fluxelo",
        terr=a.territoire,
        territory=terr_label(a.territoire),
        streets=streets, pairs=pairs, stats=stats, stats_cmp=stats_cmp,
        city_links=city_links, terr_links=terr_links, terrprep=terrprep,
        rules=dict(cycle=a.cycle, mix=dict(confirme=4, serre=2, surprise=2)),
    )
    (OUT / "data" / "game.js").write_text(
        "window.STREET_GAME = " + json.dumps(game, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"{a.out}/ construit : {len(streets)} rues, {len(pairs)} paires")
    lab = pathlib.Path("lab"); lab.mkdir(exist_ok=True)
    (lab / "publish_map.json").write_text(json.dumps(
        {pid: seckey for seckey, pid in pub_ids.items()}, indent=1), encoding="utf-8")

if __name__ == "__main__":
    main()
