"""Ajout d'un territoire Street de bout en bout : dataset Fluxelo + emprise -> dist/<slug>/.

Un seul point d'entree qui enchaine, avec garde-fous et staging atomique :
  emprise   polygone du territoire : --epci (geo.api.gouv.fr, contours communaux
            officiels + union) / --insee / --geojson / --zone (Nominatim)
  sections  build_sections.py <slug> --dataset <dossier> + garde-fou collisions
  preflight couverture Fluxelo (vivier >= --min-rues) + sondage Panoramax
            reparti spatialement (alerte precoce, avant tout telechargement)
  photos    build_junctions + fetch_photos (recadrage + juge qualite en ligne)
            + photo_quality (selection auto)
  corpus    select_corpus + garde-fous : >= --min-rues rues photo-validees,
            >= --min-paires paires, diversite d'etiquettes
  staging   entree registre (published:false) + publish -> cache/_staging/<slug>/
            + check_dist sur l'artefact en staging
  promote   staging -> dist/<dir>, bascule published:true (atomique), puis
            re-publication des autres territoires (liens croises) — chacun
            passe aussi par staging + check_dist avant promotion.

Abandons propres : aucun fichier public n'est touche avant la promotion ; une
ville qui echoue aux garde-fous n'est ni enregistree ni publiee. Les caches
(pano_search, photos, sections) rendent toute relance quasiment gratuite.

Usage : .venv\\Scripts\\python.exe scripts\\add_city.py --data <dossier> <emprise> [options]
Ex.   : .venv\\Scripts\\python.exe scripts\\add_city.py --data data_fluxelo\\tmja_cd86 \\
            --epci 200069854 --slug grand-poitiers --label "Grand Poitiers"
"""
import sys, os, json, time, math, shutil, pathlib, argparse, subprocess
import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import terrlib

sys.stdout.reconfigure(encoding="utf-8")
CACHE, DATA, DIST = pathlib.Path("cache"), pathlib.Path("data"), pathlib.Path("dist")
STAGE = CACHE / "_staging"
UA = {"User-Agent": "tmja-poc-street/0.2 (internal research, local use)"}
ETAPES = ["emprise", "sections", "preflight", "photos", "corpus", "staging", "promote"]
MIN_SAMPLE_PANO = 4          # minimum absolu de sections sondees avec candidat
PAN_SAMPLE_OK = 0.30         # ou fraction des sections sondees


def fail(msg):
    sys.exit(f"\nABANDON — {msg}\n(la ville n'a ete ni enregistree ni publiee ; "
             f"les caches restent utilisables pour une relance)")


def run(cmd, **kw):
    print(f"\n>>> {' '.join(str(c) for c in cmd)}", flush=True)
    r = subprocess.run([str(c) for c in cmd], **kw)
    if r.returncode:
        fail(f"la commande ci-dessus a echoue (code {r.returncode})")


def py(script, *args):
    run([sys.executable, pathlib.Path("scripts") / script, *args])


def api_json(url, params):
    import requests
    r = requests.get(url, params=params, headers=UA, timeout=30)
    r.raise_for_status()
    time.sleep(0.4)
    return r.json()


# ---------------------------------------------------------------- emprise

def geom_from_any(obj):
    """Feature | FeatureCollection | geometrie -> geometrie shapely union."""
    from shapely.geometry import shape
    from shapely.ops import unary_union
    t = obj.get("type")
    if t == "FeatureCollection":
        return unary_union([shape(f["geometry"]) for f in obj["features"] if f.get("geometry")])
    if t == "Feature":
        return shape(obj["geometry"])
    return shape(obj)


def emprise_epci(code_or_name, pick=0):
    """EPCI officiel via geo.api.gouv.fr -> (geom, label, communes, pop).
    Contour = union des contours communaux (identifiant SIREN, pas une
    simple commune : correct pour les intercommunalites)."""
    code = code_or_name
    if not code.isdigit():
        cands = api_json("https://geo.api.gouv.fr/epcis",
                         {"nom": code_or_name, "fields": "nom,code"})
        if not cands:
            fail(f"aucun EPCI trouve pour « {code_or_name} » — utiliser --geojson")
        for i, c in enumerate(cands):
            print(f"   cand {i}: {c['code']}  {c['nom']}")
        code = cands[min(pick, len(cands) - 1)]["code"]
        print(f"-> EPCI {code} « {cands[min(pick, len(cands) - 1)]['nom']} »")
    feats = api_json(f"https://geo.api.gouv.fr/epcis/{code}/communes",
                     {"fields": "nom,code,population", "geometry": "contour",
                      "format": "geojson"})["features"]
    label = api_json(f"https://geo.api.gouv.fr/epcis/{code}",
                     {"fields": "nom"}).get("nom") or code_or_name
    geom = geom_from_any({"type": "FeatureCollection", "features": feats})
    return geom, label, [f["properties"]["code"] for f in feats], \
        int(sum(f["properties"].get("population") or 0 for f in feats))


def emprise_insee(code):
    f = api_json(f"https://geo.api.gouv.fr/communes/{code}",
                 {"fields": "nom,code,population", "format": "geojson",
                  "geometry": "contour"})
    return geom_from_any(f), f["properties"].get("nom") or code, \
        [f["properties"]["code"]], int(f["properties"].get("population") or 0)


def emprise_nominatim(query, pick=0):
    res = api_json("https://nominatim.openstreetmap.org/search",
                   {"q": query, "format": "jsonv2", "polygon_geojson": 1,
                    "limit": 8, "countrycodes": "fr"})
    for i, x in enumerate(res):
        print(f"   cand {i}: {x['osm_type']} {x['osm_id']} {x['category']}/"
              f"{x['type']} {x['display_name'][:80]}")
    bounds = [x for x in res if x["category"] == "boundary"
              and x["geojson"]["type"] in ("Polygon", "MultiPolygon")]
    if not bounds:
        fail(f"aucun polygone boundary Nominatim pour « {query} » — utiliser --geojson")
    x = bounds[min(pick, len(bounds) - 1)]
    print(f"-> {x['osm_type']} {x['osm_id']} {x['display_name'][:90]}")
    return geom_from_any(x["geojson"]), query.split(",")[0].strip(), [], 0


def write_territory(slug, geom):
    from shapely.geometry import mapping
    f = CACHE / f"territory_{slug}.geojson"
    if f.exists():
        print(f"{f} existe deja — conserve (supprimer pour regénérer)")
        return
    f.write_text(json.dumps(mapping(geom)), encoding="utf-8")
    print(f"emprise -> {f}")


# ---------------------------------------------------------------- garde-fous

def pool_of(slug, wide=True):
    sys.path.insert(0, "scripts")
    from fetch_photos import pool
    return pool(slug, wide)


def gate_mnt_collisions(slug):
    """Un seckey (mnt_id) partage avec un autre territoire melangerait les
    photos/revues dans les index mutualises -> abandon explicite."""
    s = pd.read_pickle(CACHE / f"sections_{slug}.pkl")
    mine = set(s.mnt_id.astype("int64"))
    for p in sorted(CACHE.glob("sections_*.pkl")):
        other = p.stem.split("sections_", 1)[1]
        if other == slug:
            continue
        inter = mine & set(pd.read_pickle(p).mnt_id.astype("int64"))
        if inter:
            fail(f"{len(inter)} mnt_id recoupent le territoire « {other} » — "
                 f"verifier les datasets sources")
    print("collisions mnt_id : aucune")


def pano_preflight(p, dist, sample=18):
    """Sondage Panoramax reparti spatialement : ~1 section par maille de la
    grille, sans telechargement. Retourne le nb de sections avec >=1 candidat."""
    sys.path.insert(0, "scripts")
    from panolib import search_line
    from fetch_photos import pick_candidates, MIN_DT
    p = p.copy()
    p["cell"] = list(zip((p.lat * 66).astype(int), (p.lon * 66).astype(int)))  # ~1,5 km
    sondes = (p.sort_values("len_m", ascending=False)
              .drop_duplicates("cell").head(sample))
    ok = 0
    for _, row in sondes.iterrows():
        f = CACHE / "pano_search" / f"{row.seckey}_{int(dist)}.json"
        if f.exists():
            feats = json.loads(f.read_text(encoding="utf-8"))
        else:
            try:
                feats = search_line(row.geometry, MIN_DT, margin=max(25, dist + 10))
            except Exception as e:
                print(f"    search ERR {row.routename}: {e}")
                feats = []
            f.parent.mkdir(exist_ok=True)
            f.write_text(json.dumps(feats), encoding="utf-8")
            time.sleep(0.15)
        kept, _ = pick_candidates(row, feats, dist)
        ok += bool(kept)
    print(f"sondage Panoramax : {ok}/{len(sondes)} sections reparties ont un candidat <= {dist} m")
    return ok, len(sondes)


def corpus_gate(slug, min_rues, min_paires):
    corpus = json.loads((DATA / f"corpus_private_{slug}.json").read_text(encoding="utf-8"))
    n_rues, pairs = corpus["n_sections"], corpus["pairs"]
    if n_rues < min_rues:
        fail(f"corpus trop pauvre : {n_rues} rues (< {min_rues})")
    if len(pairs) < min_paires:
        fail(f"corpus trop pauvre : {len(pairs)} paires (< {min_paires})")
    import collections
    c = collections.Counter(p["label"] for p in pairs)
    if len(c) < 2:
        fail(f"corpus monotone : une seule etiquette {dict(c)}")
    if c["serre"] + c["surprise"] < 8:
        fail(f"corpus sans rebond : {c['serre']} serre + {c['surprise']} surprise (< 8)")
    print(f"corpus OK : {n_rues} rues, {len(pairs)} paires {dict(c)}")


# ---------------------------------------------------------------- staging

def stage_dir(slug):
    d = STAGE / slug
    if d.exists():
        rmtree_retry(d)
    return d


def dist_dir_of(entry):
    return DIST / terrlib.rel_dir(entry.get("dir")).rstrip("/") if entry.get("dir") else DIST


def rmtree_retry(path, tries=8, delay=1.0):
    """shutil.rmtree tolerant aux verrous Windows transitoires (antivirus,
    indexation, serveur local en train de servir un fichier)."""
    import time as _t
    for i in range(tries):
        try:
            shutil.rmtree(path)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            _t.sleep(delay)


def trash_swap(path):
    """Renomme path -> path.trash puis tente le menage. Le renommage contourne
    la plupart des verrous Windows (un handle ouvert sur un fichier enfant ne
    bloque pas le renommage du parent, contrairement a rmtree)."""
    trash = path.with_name(path.name + ".trash")
    if trash.exists():
        shutil.rmtree(trash, ignore_errors=True) if trash.is_dir() else trash.unlink(missing_ok=True)
    os.rename(path, trash)
    return trash


def cleanup_trash(trash):
    for i in range(6):
        try:
            if trash.is_dir():
                shutil.rmtree(trash)
            else:
                trash.unlink()
            return True
        except (PermissionError, OSError):
            if i == 5:
                return False
            time.sleep(1)


def _remove(path):
    for i in range(6):
        try:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
            return
        except (PermissionError, OSError):
            if i == 5:
                raise
            time.sleep(1)


def mirror_into(staged, destdir):
    """Synchronise le CONTENU de destdir sur celui de staged sans renommer ni
    supprimer destdir lui-meme — contourne un handle ouvert sur un dossier
    (terminal cd'd dedans, Explorateur, IDE). Les sous-dossiers existants sont
    synchronises recursivement : un dossier verrouille mais vide accepte
    quand meme les nouveaux fichiers."""
    src = list(staged.iterdir())
    names = {c.name for c in src}
    for child in destdir.iterdir():
        if child.name not in names:
            _remove(child)
    for child in src:
        dst = destdir / child.name
        if dst.is_dir() and child.is_dir():
            mirror_into(child, dst)
        else:
            if dst.exists():
                _remove(dst)
            shutil.move(str(child), str(dst))
    staged.rmdir()


def promote(staged, entry):
    """staging -> place finale. L'ancien artefact est renomme en .trash avant
    remplacement ; si le dossier est verrouille (handle ouvert dessus),
    repli sur un miroir du contenu. Le menage des .trash est differe."""
    destdir = dist_dir_of(entry)
    trashes = []

    def swap_with_retry(path, tries=10, delay=1.5):
        for i in range(tries):
            try:
                trashes.append(trash_swap(path))
                return
            except PermissionError:
                if i == tries - 1:
                    raise
                time.sleep(delay)

    def finish():
        shutil.rmtree(staged, ignore_errors=True)
        for t in trashes:
            if not cleanup_trash(t):
                print(f"  ! menage differe (verrou persistant) : {t} — "
                      f"supprimable manuellement plus tard")

    if entry.get("dir"):
        destdir.parent.mkdir(exist_ok=True)
        if destdir.exists():
            try:
                swap_with_retry(destdir)
            except PermissionError:
                print(f"  ! {destdir} verrouille — remplacement par miroir "
                      f"du contenu (le dossier reste en place)")
                mirror_into(staged, destdir)
                finish()
                return
        shutil.move(str(staged), str(destdir))
    else:
        destdir.mkdir(exist_ok=True)
        for item in staged.iterdir():
            dst = destdir / item.name
            if dst.exists():
                try:
                    swap_with_retry(dst)
                except PermissionError:
                    print(f"  ! {dst} verrouille — miroir du contenu")
                    mirror_into(item, dst)
                    continue
            if item.exists():
                shutil.move(str(item), str(dst))
    finish()


def published_counts(art_dir):
    g = art_dir / "data" / "game.js"
    if not g.exists():
        return None
    game = json.loads(g.read_text(encoding="utf-8").split("=", 1)[1].strip().rstrip(";"))
    return len(game["streets"]), len(game["pairs"])


def stage_and_check(slug, label, staged):
    py("publish.py", "--territoire", slug, "--label", label, "--out", staged)
    py("check_dist.py", "--dir", staged)


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(
        description="Ajoute un territoire Street : dataset Fluxelo + emprise -> dist/<slug>/")
    ap.add_argument("--data", help="dossier dataset (reseau.gpkg + reseau_mnt.gpkg + trafics*.csv)")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--epci", help="EPCI : SIREN ou nom (contours communaux officiels via geo.api.gouv.fr)")
    src.add_argument("--insee", help="code INSEE d'une commune (contour geo.api.gouv.fr)")
    src.add_argument("--geojson", help="fichier GeoJSON d'emprise (Feature/FC/geometrie)")
    src.add_argument("--zone", help="nom a resoudre via Nominatim (ex. \"Mâcon, France\")")
    ap.add_argument("--pick", type=int, default=0, help="indice du candidat a retenir (EPCI/Nominatim)")
    ap.add_argument("--slug", help="cle territoire (defaut : slug du libelle)")
    ap.add_argument("--label", help="libelle affiche (defaut : nom officiel trouve)")
    ap.add_argument("--prep-of", help="preposition « de » (ex. \"du Grand Poitiers\")")
    ap.add_argument("--prep-in", help="preposition « dans » (ex. \"dans le Grand Poitiers\")")
    ap.add_argument("--communes", help="codes INSEE separes par des virgules (marquage « Deja jouable »)")
    ap.add_argument("--pop", type=int, help="population -> cible photos auto (<=150k:30, <=250k:40, >250k:50)")
    ap.add_argument("--train", help="territoire d'entrainement du modele d'attente "
                    "(defaut : lyon_metropole puis villefranche)")
    ap.add_argument("--target", type=int, help="cible photos qualite (defaut : barème --pop)")
    ap.add_argument("--dist", type=float, default=15)
    ap.add_argument("--max-cand", type=int, default=2)
    ap.add_argument("--seuil", type=float, default=0.45)
    ap.add_argument("--min-rues", type=int, default=20)
    ap.add_argument("--min-paires", type=int, default=80)
    ap.add_argument("--etapes", help="sous-ensemble : " + ",".join(ETAPES))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="reecrase un slug deja publie")
    a = ap.parse_args()

    # ---------- interaction minimale si l'essentiel manque ----------
    etapes = [e.strip() for e in a.etapes.split(",")] if a.etapes else ETAPES
    unknown = set(etapes) - set(ETAPES)
    if unknown:
        sys.exit(f"etapes inconnues : {unknown} (parmi {ETAPES})")
    # le dataset ne sert qu'a l'etape sections (et au libelle dataset du
    # registre, avec repli sur la valeur precedente) : les reprises
    # « corpus,staging,promote » n'en ont pas besoin
    need_data = "sections" in etapes
    need_emprise = "emprise" in etapes
    if need_data and not a.data and sys.stdin.isatty():
        a.data = input("Dossier dataset Fluxelo (reseau.gpkg/reseau_mnt.gpkg/trafics*.csv) : ").strip()
    if need_emprise and not any([a.epci, a.insee, a.geojson, a.zone]) and sys.stdin.isatty():
        a.zone = input("Territoire (nom ou vide) : ").strip() or None
    if need_data and not a.data:
        sys.exit("--data requis des que l'etape sections est demandee")
    if need_emprise and not any([a.epci, a.insee, a.geojson, a.zone]):
        sys.exit("emprise requise : --epci | --insee | --geojson | --zone")
    D = pathlib.Path(a.data) if a.data else None
    if D is not None:
        for req in ("reseau.gpkg", "reseau_mnt.gpkg"):
            if not (D / req).exists():
                sys.exit(f"dataset incomplet : {D / req} absent")
        if not next(D.glob("trafics*.csv"), None):
            sys.exit(f"dataset incomplet : aucun trafics*.csv dans {D}")

    print("== add_city ==")
    if D is not None:
        print(f"dataset : {D.resolve()}")
    print(f"etapes  : {', '.join(etapes)}")

    # ---------- 1. emprise ----------
    geom, found_label, communes, pop = None, None, [], 0
    if "emprise" in etapes:
        if a.epci:
            geom, found_label, communes, pop = emprise_epci(a.epci, a.pick)
        elif a.insee:
            geom, found_label, communes, pop = emprise_insee(a.insee)
        elif a.geojson:
            geom = geom_from_any(json.loads(pathlib.Path(a.geojson).read_text(encoding="utf-8")))
        else:
            geom, found_label, communes, pop = emprise_nominatim(a.zone, a.pick)
        label = a.label or found_label
        if not label:
            sys.exit("--label requis quand l'emprise ne fournit pas de nom (--geojson)")
        slug = a.slug or terrlib.slugify(label)
        import geopandas as gpd
        area = gpd.GeoSeries([geom], crs=4326).to_crs(2154).area.iloc[0] / 1e6
        print(f"territoire : « {label} » (slug {slug}) — {area:.0f} km², "
              f"{len(communes) or '?'} communes, pop ~{pop or a.pop}")
        if a.dry_run:
            print("dry-run : ecriture de l'emprise et suite ignorees")
            return
        write_territory(slug, geom)
        if a.communes:
            communes = [c.strip() for c in a.communes.split(",") if c.strip()]
        # garde : slug ne doit pas etre deja publie sans --force
        reg = terrlib.load_registry()
        e = reg["territories"].get(slug)
        if e and e.get("published") and not a.force:
            fail(f"« {slug} » est deja publie — --force pour regenerer")
    else:
        slug = a.slug
        label = a.label
        if not slug:
            # reprise a mi-parcours : retrouver le slug dans le registre
            reg = terrlib.load_registry()
            cands = [t for t, e in reg["territories"].items()
                     if not e.get("published") and t != slug]
            if len(cands) == 1:
                slug = cands[0]
                label = label or reg["territories"][slug]["label"]
                print(f"reprise : territoire en cours = {slug}")
            else:
                sys.exit("--slug requis quand --etapes ne commence pas par emprise")

    # ---------- 2. sections ----------
    if "sections" in etapes:
        py("build_sections.py", slug, "--dataset", str(D), *(["--force"] if a.force else []))
        s = pd.read_pickle(CACHE / f"sections_{slug}.pkl")
        print(f"{len(s)} arcs Fluxelo dans l'emprise")
        if len(s) < 50:
            fail(f"emprise quasi vide cote Fluxelo ({len(s)} arcs) — "
                 f"le territoire est-il dans le dataset {D.name} ?")
        gate_mnt_collisions(slug)

    # ---------- 3. preflight ----------
    if "preflight" in etapes:
        p = pool_of(slug, wide=True)
        n_pool = p.drop_duplicates("routename").shape[0]
        print(f"vivier Fluxelo (large) : {len(p)} sections / {n_pool} rues uniques")
        if n_pool < a.min_rues:
            fail(f"vivier insuffisant : {n_pool} rues candidates (< --min-rues {a.min_rues})")
        ok, n = pano_preflight(p.drop_duplicates("routename"), a.dist)
        if ok < max(MIN_SAMPLE_PANO, math.ceil(PAN_SAMPLE_OK * n)):
            fail(f"couverture Panoramax insuffisante : {ok}/{n} sections sondees "
                 f"ont un candidat — verifier la couverture ou retenter avec --dist {a.dist * 2:g}")

    # ---------- 4. photos ----------
    if "photos" in etapes:
        py("build_junctions.py", "--territoire", slug)
        pop_final = a.pop or pop or 200_000  # defaut « ville moyenne+ » : cible 40
        args = ["--territoire", slug, "--wide", "--all-sections",
                "--dist", str(a.dist), "--max-cand", str(a.max_cand), "--seuil", str(a.seuil)]
        if a.target is not None:
            args += ["--target", str(a.target)]
        elif pop_final:
            args += ["--pop", str(pop_final)]
        py("fetch_photos.py", *args)
        py("photo_quality.py", "--seuil", str(a.seuil))

    # ---------- 5. corpus ----------
    if "corpus" in etapes:
        p = pool_of(slug, wide=True)
        review = json.loads((DATA / "photo_review.json").read_text(encoding="utf-8"))
        n_ok = sum(1 for sk in set(p.seckey) if review.get(sk, {}).get("ok"))
        print(f"rues photo-validees : {n_ok}")
        if n_ok < a.min_rues:
            fail(f"pas assez de photos valides : {n_ok} rues (< --min-rues {a.min_rues}) — "
                 f"couverture Panoramax insuffisante ; la ville n'est pas ajoutee")
        train = a.train
        if not train:
            train = next((t for t in ("lyon_metropole", "villefranche")
                          if t != slug and (CACHE / f"sections_{t}.pkl").exists()), slug)
        py("select_corpus.py", "--territoire", slug, "--train", train)
        corpus_gate(slug, a.min_rues, a.min_paires)

    # ---------- 6. staging ----------
    reg = terrlib.load_registry()
    if "staging" in etapes:
        prev = reg["territories"].get(slug) or {}
        eff_label = label or prev.get("label") or slug
        prep = {"of": a.prep_of, "in": a.prep_in} if (a.prep_of and a.prep_in) \
            else terrlib.default_prep(eff_label)
        entry = dict(label=eff_label,
                     dir=prev.get("dir") or (slug + "/"),
                     dataset=(D.name if D is not None else None) or prev.get("dataset"),
                     communes=communes or prev.get("communes") or [],
                     prep=prep or prev.get("prep"), published=False)
        reg["territories"][slug] = entry
        if slug not in reg.get("order", []):
            reg.setdefault("order", []).append(slug)
        terrlib.save_registry(reg)
        print(f"registre : « {slug} » ajoute (published=false — invisible tant que non promu)")
        stage_and_check(slug, eff_label, stage_dir(slug))

    # ---------- 7. promotion ----------
    if "promote" in etapes:
        entry = reg["territories"].get(slug)
        if entry is None:
            fail(f"« {slug} » absent du registre — lancer l'etape staging d'abord")
        # regression : recompter ce qui est deja publie AVANT de toucher dist/
        before = {t: published_counts(dist_dir_of(e)) for t, e in reg["territories"].items()
                  if e.get("published") and t != slug}
        st_new = STAGE / slug
        if not (st_new / "index.html").exists():
            fail(f"staging absent : {st_new} — lancer l'etape staging d'abord")
        promote(st_new, entry)
        entry["published"] = True
        terrlib.save_registry(reg)
        print(f"promu : dist/{terrlib.rel_dir(entry['dir'])} + published=true (atomique)")
        # re-publication des autres territoires : liens croises a jour,
        # chacun repasse par staging + check_dist avant promotion
        for t in reg.get("order", []):
            e = reg["territories"].get(t)
            if t == slug or not e or not e.get("published"):
                continue
            if not (DATA / f"corpus_private_{t}.json").exists():
                print(f"  {t}: pas de corpus — re-publication ignoree")
                continue
            st = stage_dir(t)
            stage_and_check(t, e.get("label") or t, st)
            now = published_counts(st)
            if before.get(t) and now:
                b = before[t]
                if now[0] < b[0] or now[1] < b[1]:
                    fail(f"regression sur « {t} » : {now} vs {b} publie")
                if now != b:
                    print(f"  {t}: {b[0]}/{b[1]} -> {now[0]}/{now[1]} (enrichi)")
            promote(st, e)
            print(f"  {t}: re-publie (liens a jour)")
        print(f"\nTERMINE : {entry.get('label') or slug} jouable dans dist/{terrlib.rel_dir(entry['dir'])}"
              f" — navigation entre {len([t for t in reg['order'] if reg['territories'][t].get('published')])} territoires")


if __name__ == "__main__":
    main()
