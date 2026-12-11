"""Administration des photos du corpus : reconciliation, export, bans, rapport.

Trois facons de faire evoluer les photos d'un territoire sans casser l'index :

- suppressions directes dans cache/photos/ : `scan` detecte les fichiers
  disparus, retire les metas de photos_index.json et inscrit les photos dans
  data/photo_ban.json (par id Panoramax `pic` + url hd) pour qu'aucune
  moisson ulterieure ne les reprenne.
- suppressions dans dist/<dir>/photos/ (photos publiees sNN.jpg) : `scan`
  retablit le mapping publish (corpus trie par nom -> s01..sNN -> seckey ->
  photo source) et applique la meme sanction : ban + index + review
  ok:false. update_photos --sync republie alors l'artefact.
- dossier d'export : `export <slug>` copie toutes les photos candidates du
  territoire dans lab/review_photos/<slug>/ + une planche index.html ;
  l'utilisateur supprime les .jpg qu'il n'aime pas puis `apply <slug> <dir>`
  propage les suppressions (meme mecanique que scan, limitee au perimetre).
- `report` : photos validees / rues corpus / paires par territoire.

L'index cache/photos_index.json est mutualise entre territoires ; un seckey
(mnt_id) n'appartient qu'a un territoire (garde-fou collisions add_city), donc
les bans ne fuient pas.

Usage :
  photo_admin.py scan [--territoire slug]
  photo_admin.py export <slug> [--only-approved]
  photo_admin.py apply <slug> <dossier-export>
  photo_admin.py report
"""
import sys, json, shutil, pathlib, argparse, html

sys.path.insert(0, str(pathlib.Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8")
CACHE, DATA, LAB = pathlib.Path("cache"), pathlib.Path("data"), pathlib.Path("lab")
BAN_PATH = DATA / "photo_ban.json"
IDX_PATH = CACHE / "photos_index.json"
REV_PATH = DATA / "photo_review.json"


def load_json(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def save_json(p, obj):
    p.parent.mkdir(exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    import os
    os.replace(tmp, p)


def pool_seckeys(slug, wide=True):
    """Seckeys du vivier large du territoire (meme pool que fetch_photos)."""
    from fetch_photos import pool
    return set(pool(slug, wide).seckey)


def ban_add(ban, seckey, meta):
    e = ban.setdefault(seckey, {"pics": [], "hd": []})
    if meta.get("pic") is not None and str(meta["pic"]) not in e["pics"]:
        e["pics"].append(str(meta["pic"]))
    if meta.get("hd_url") and meta["hd_url"] not in e["hd"]:
        e["hd"].append(meta["hd_url"])


def ban_photo(idx, rev, ban, seckey, meta, file=None):
    """Ban durable d'une photo : pic + hd_url dans photo_ban.json, meta
    retiree de l'index, review repasse ok:false (photo_quality
    re-selectionnera une alternative si la section en a d'autres)."""
    ban_add(ban, seckey, meta)
    sec = idx.get(seckey)
    if sec is not None:
        fname = file or meta.get("file")
        sec["photos"] = [m for m in sec.get("photos", [])
                         if m.get("file") != fname]
    r = rev.get(seckey)
    if r and r.get("ok"):
        rev[seckey] = dict(photo=r.get("photo"), ok=False, auto=True,
                           reasons=["photo_supprimee"])


def purge_missing(idx, rev, ban, seckeys=None, present_dir=None, label=""):
    """Retire d'idx les metas dont le fichier est absent (disque ou dossier
    d'export) et les banni. Retourne (nb photos, seckeys touches)."""
    n_del = 0
    touched = set()
    for seckey, sec in idx.items():
        if seckeys is not None and seckey not in seckeys:
            continue
        keep = []
        for m in sec.get("photos", []):
            gone = not (CACHE / "photos" / m["file"]).exists() \
                or (present_dir is not None
                    and not (present_dir / m["file"]).exists())
            if gone:
                ban_add(ban, seckey, m)
                n_del += 1
                touched.add(seckey)
            else:
                keep.append(m)
        if len(keep) != len(sec.get("photos", [])):
            sec["photos"] = keep
    # review : les sections dont la photo choisie a disparu repassent ok:false
    # (photo_quality les re-selectionnera parmi les photos restantes)
    for sk in touched:
        r = rev.get(sk)
        if r and r.get("ok"):
            files = {m["file"] for m in idx.get(sk, {}).get("photos", [])}
            if r.get("photo") not in files:
                rev[sk] = dict(photo=r.get("photo"), ok=False, auto=True,
                               reasons=["photo_supprimee"])
    if n_del:
        print(f"{label}{n_del} photo(s) supprimee(s) -> bannies "
              f"({len(touched)} section(s) touchee(s))")
    return n_del, touched


def dist_missing(slug, idx, rev, ban):
    """Photos publiees (dist/<dir>/photos/sNN.jpg) supprimees a la main.

    Le mapping sNN -> seckey est celui de publish.py : corpus["sections"]
    trie par nom, ids sequentiels. data/game.js (streets sNN + nom + plink
    pic) sert de garde-fou : si ses rues ne correspondent pas au corpus,
    le mapping est incertain et on n'y touche pas. Chaque sNN.jpg absent
    est banni durablement. Retourne le nombre de photos manquantes."""
    corp_path = DATA / f"corpus_private_{slug}.json"
    if not corp_path.exists():
        return 0
    import terrlib
    ent = terrlib.load_registry().get("territories", {}).get(slug)
    if not ent:
        return 0
    root = pathlib.Path("dist") / ent.get("dir", "").strip("/")
    photos_dir, game_js = root / "photos", root / "data" / "game.js"
    if not photos_dir.is_dir() or not game_js.exists():
        return 0
    corp = load_json(corp_path, {})
    sections = corp.get("sections", {})
    # mapping publie : memes clefs sNN que publish.py
    ordered = sorted(sections.items(), key=lambda kv: kv[1]["name"])
    # garde-fou : les rues de game.js doivent correspondre au corpus
    # (noms en multiset) — sinon dist a ete republie depuis un autre etat
    try:
        gj = json.loads(game_js.read_text(encoding="utf-8")
                        .split("=", 1)[1].strip().rstrip(";"))
        streets = gj.get("streets", {})
    except Exception:
        return 0
    from collections import Counter
    if len(streets) != len(ordered) or \
            Counter(s.get("name") for s in streets.values()) != \
            Counter(sec.get("name") for _, sec in ordered):
        print(f"dist {slug} : game.js/desynchronise du corpus — "
              f"scan dist ignore (relancer une republication d'abord)")
        return 0
    ovr_path = DATA / "photo_overrides.json"
    ovr = load_json(ovr_path, {}) if ovr_path.exists() else {}
    n = 0
    for i, (seckey, sec) in enumerate(ordered, 1):
        pid = f"s{i:02d}"
        if (photos_dir / f"{pid}.jpg").exists():
            continue
        fname = ovr.get(seckey) or rev.get(seckey, {}).get("photo")
        meta = next((m for m in idx.get(seckey, {}).get("photos", [])
                     if m.get("file") == fname), None)
        if meta is None:
            # meta purgee de l'index : le plink de game.js donne quand meme
            # le pic Panoramax -> ban partiel mais efficace (pic suffit a
            # exclure le candidat a la moisson)
            plink = streets.get(pid, {}).get("plink") or ""
            pic = plink.rsplit("pic=", 1)[-1] if "pic=" in plink else None
            print(f"dist {slug} : {pid}.jpg ({sec.get('name','?')}) absente "
                  f"— meta index absente, ban par pic seul")
            meta = {"pic": pic, "hd_url": None}
        ban_photo(idx, rev, ban, seckey, meta, file=fname)
        n += 1
    if n:
        print(f"dist {slug} : {n} photo(s) publiee(s) supprimee(s) -> bannies")
    return n


def published_slugs():
    """Slugs ayant a la fois un corpus et un artefact dist/<dir>/photos/."""
    import terrlib
    out = []
    reg = terrlib.load_registry().get("territories", {})
    for slug, ent in reg.items():
        if (DATA / f"corpus_private_{slug}.json").exists() and \
                (pathlib.Path("dist") / ent.get("dir", "").strip("/")
                 / "photos").is_dir():
            out.append(slug)
    return out


def cmd_scan(a):
    idx = load_json(IDX_PATH, {})
    rev = load_json(REV_PATH, {})
    ban = load_json(BAN_PATH, {})
    seckeys = pool_seckeys(a.territoire) if a.territoire else None
    n, touched = purge_missing(idx, rev, ban, seckeys=seckeys, label="scan : ")
    if not n:
        print("scan : aucune photo manquante dans l'index")
    # suppressions dans dist/<dir>/photos/ : memes sanctions (ban + index)
    slugs = [a.territoire] if a.territoire else published_slugs()
    republish = set()
    n_dist = 0
    for slug in slugs:
        try:
            nd = dist_missing(slug, idx, rev, ban)
            n_dist += nd
            if nd:
                republish.add(slug)
        except Exception as e:
            print(f"dist {slug} : scan impossible ({e})")
    # suppressions dans cache/photos/ : rattacher les seckeys touches aux
    # territoires publies pour savoir lesquels republier
    if touched and not a.territoire:
        for slug in published_slugs():
            try:
                if pool_seckeys(slug) & touched:
                    republish.add(slug)
            except Exception:
                pass
    elif touched and a.territoire:
        republish.add(a.territoire)
    if n or republish:
        save_json(IDX_PATH, idx)
        save_json(REV_PATH, rev)
        save_json(BAN_PATH, ban)
    for slug in sorted(republish):
        print(f"REPUBLISH {slug}")
    # ligne machine : update_photos --sync / menu [1] decid(ent) de republier
    print(f"RESULT deleted={n + n_dist}")


def cmd_export(a):
    keys = pool_seckeys(a.slug, wide=True)
    idx = load_json(IDX_PATH, {})
    rev = load_json(REV_PATH, {})
    out = LAB / "review_photos" / a.slug
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    cells = []
    n = 0
    for seckey in sorted(keys, key=lambda k: idx.get(k, {}).get("name", "")):
        sec = idx.get(seckey)
        if not sec:
            continue
        for m in sec.get("photos", []):
            src = CACHE / "photos" / m["file"]
            if not src.exists():
                continue
            shutil.copy2(src, out / m["file"])
            r = rev.get(seckey, {})
            tag = " [RETENUE]" if r.get("ok") and r.get("photo") == m["file"] else ""
            cells.append((m["file"], seckey, sec, m, tag))
            n += 1
    # planche de contact : vignette + libelle (fichier, rue, tmja, scores)
    h = ["<!doctype html><meta charset=utf-8>",
         f"<title>Photos {html.escape(a.slug)}</title>",
         "<style>body{background:#0a0f1e;color:#eee;font:13px sans-serif}",
         ".c{display:inline-block;margin:6px;border:1px solid #334;vertical-align:top;width:340px}",
         ".c img{width:340px;display:block}.c div{padding:4px;font-size:11px}</style>",
         f"<h3>{n} photos candidates — supprimer les .jpg refuses puis : "
         f"update_photos.cmd {html.escape(a.slug)} --apply lab/review_photos/{html.escape(a.slug)}</h3>"]
    for fn, seckey, sec, m, tag in cells:
        h.append(f'<div class=c><img src="{fn}"><div><b>{fn}</b>{tag}<br>'
                 f'{html.escape(sec.get("name", ""))} · {sec.get("tmja2", 0):.0f} v/j'
                 f' · q {m.get("q")} · d {m.get("d")} m · {m.get("date", "")}'
                 f' · {m.get("producer", "")}</div></div>')
    (out / "index.html").write_text("\n".join(h), encoding="utf-8")
    print(f"export : {n} photos -> {out} (+ index.html)")
    print(f"supprimer les .jpg refuses, puis : "
          f"update_photos.cmd {a.slug} --apply lab/review_photos/{a.slug}")


def cmd_apply(a):
    keys = pool_seckeys(a.slug, wide=True)
    d = pathlib.Path(a.dir)
    if not d.is_dir():
        sys.exit(f"dossier d'export introuvable : {d}")
    idx = load_json(IDX_PATH, {})
    rev = load_json(REV_PATH, {})
    ban = load_json(BAN_PATH, {})
    n, _ = purge_missing(idx, rev, ban, seckeys=keys, present_dir=d,
                         label="apply : ")
    save_json(IDX_PATH, idx)
    save_json(REV_PATH, rev)
    save_json(BAN_PATH, ban)
    if not n:
        print("apply : aucune suppression detectee dans l'export")


def cmd_report(a):
    import terrlib
    reg = terrlib.load_registry()
    rev = load_json(REV_PATH, {})
    rows = []
    for slug in reg.get("order", []):
        if not (CACHE / f"sections_{slug}.pkl").exists():
            continue
        try:
            keys = pool_seckeys(slug, wide=True)
        except Exception as e:
            rows.append((slug, reg["territories"][slug].get("label", slug),
                         "-", "-", f"pool indisponible ({e})"))
            continue
        n_pool = len(keys)
        n_ok = sum(1 for k in keys if rev.get(k, {}).get("ok"))
        corp = load_json(DATA / f"corpus_private_{slug}.json", None)
        if corp:
            n_rues, n_paires = corp["n_sections"], len(corp["pairs"])
        else:
            n_rues = n_paires = "-"
        rows.append((slug, reg["territories"][slug].get("label", slug),
                     n_pool, n_ok, f"{n_rues} rues / {n_paires} paires"))
    w = max(len(r[1]) for r in rows)
    print(f"\n{'territoire':<{w}}  {'sections pool':>13}  {'photos OK':>9}  corpus")
    print("-" * (w + 45))
    for slug, label, np_, nok, corp in rows:
        print(f"{label:<{w}}  {str(np_):>13}  {str(nok):>9}  {corp}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="reconcilie index <-> fichiers manquants")
    s.add_argument("--territoire", help="limiter le scan aux seckeys du territoire")
    s.set_defaults(f=cmd_scan)
    e = sub.add_parser("export", help="exporte les photos du territoire pour revue")
    e.add_argument("slug")
    e.set_defaults(f=cmd_export)
    p = sub.add_parser("apply", help="applique les suppressions d'un export")
    p.add_argument("slug")
    p.add_argument("dir")
    p.set_defaults(f=cmd_apply)
    r = sub.add_parser("report", help="photos validees / rues / paires par territoire")
    r.set_defaults(f=cmd_report)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
