"""Photos Panoramax pour les contributeurs EXTERNES (sans donnees Fluxelo).

Trois sous-commandes :

  export <slug>   lit dist/<dir>/data/game.js (donnees 100 % publiques) et
                  ecrit cache/photo_targets_<slug>.json : nom, ligne, cap,
                  lat/lon de chaque rue publiee — tout ce qu'il faut pour
                  relancer une recherche Panoramax.

  fetch <slug>    pour chaque cible : recherche Panoramax (< 3 ans),
                  recadrage 360 / photo plate, score qualite automatique
                  (memes regles que photo_quality.py) -> dossier de
                  PROPOSITIONS lab/photo_proposals_<slug>/ (jpgs +
                  proposals.json + planche index.html). N'ecrit RIEN dans
                  cache/photos_index.json ni data/photo_review.json : ces
                  fichiers restent prives, la proposition est relue.

  apply <slug> <dir>   [MAINTENEUR] applique les propositions retenues :
                  mappe sNN -> seckey via data/corpus_private_<slug>.json
                  (meme tri que publish.py), installe les photos dans
                  cache/photos/, met a jour photos_index.json et
                  photo_review.json, puis un publish.py standard regenere
                  l'artefact. Le contributeur PR le dossier de proposals ;
                  le mainteneur lance apply puis publie.

Usage :
  .venv\\Scripts\\python.exe scripts\\public_photos.py export villefranche
  .venv\\Scripts\\python.exe scripts\\public_photos.py fetch villefranche --limit 5
  .venv\\Scripts\\python.exe scripts\\public_photos.py apply villefranche lab\\photo_proposals_villefranche
"""
import sys, io, json, time, math, pathlib, argparse
import numpy as np
import requests
from PIL import Image

Image.MAX_IMAGE_PIXELS = 200_000_000

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from panolib import search_line, describe, to_ll, to_l93, UA
from fetch_photos import best_crop, luminance, pick_candidates, search_cached, load_bans, MIN_DT
from photo_quality import metrics, judge
import terrlib

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE, DATA, LAB = ROOT / "cache", ROOT / "data", ROOT / "lab"
PITCHES = (8, -8, 0, 16, -16)


def terr_dir(slug):
    reg = terrlib.load_registry()
    entry = reg["territories"].get(slug)
    if entry is None:
        sys.exit(f"territoire inconnu du registre : {slug} (data/territories.json)")
    return terrlib.rel_dir(entry.get("dir"))


def bearing_of(line_l93):
    L = line_l93.length
    a = line_l93.interpolate(max(L / 2 - 10, 0))
    b = line_l93.interpolate(min(L / 2 + 10, L))
    return math.degrees(math.atan2(b.x - a.x, b.y - a.y)) % 360


# ---------------------------------------------------------------- export --

def cmd_export(slug):
    from shapely.geometry import LineString
    d = terr_dir(slug)
    game = ROOT / "dist" / d / "data" / "game.js"
    if not game.exists():
        sys.exit(f"{game} absent — territoire non publie ?")
    raw = game.read_text(encoding="utf-8")
    data = json.loads(raw.split("=", 1)[1].strip().rstrip(";"))
    streets = {}
    skipped = 0
    for key, s in sorted(data["streets"].items()):
        line = s.get("line")
        if not line or len(line) < 2:
            skipped += 1
            continue
        coords = [(float(x), float(y)) for y, x in line]  # [lat,lon] -> (lon,lat)
        g = LineString([to_l93.transform(lo, la) for lo, la in coords])
        mid = g.interpolate(0.5, normalized=True)
        streets[key] = dict(
            name=s.get("name", "?"), lat=s.get("lat"), lon=s.get("lon"),
            line=line, bearing=round(bearing_of(g), 1),
            photo=s.get("photo"), credit=s.get("credit"), plink=s.get("plink"),
        )
    if skipped:
        print(f"  {skipped} rue(s) sans geometrie ignoree(s)")
    out = CACHE / f"photo_targets_{slug}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(
        {"slug": slug, "dir": d, "label": data.get("territory", slug),
         "streets": streets}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(streets)} cibles exportees -> {out}")


def load_targets(slug):
    f = CACHE / f"photo_targets_{slug}.json"
    if not f.exists():
        sys.exit(f"{f} absent — lancer d'abord : public_photos.py export {slug}")
    return json.loads(f.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ fetch --

class Row:
    """Mini-ligne compatible avec les helpers de fetch_photos.py."""
    def __init__(self, key, t):
        from shapely.geometry import LineString
        coords = [(float(x), float(y)) for y, x in t["line"]]
        self.geometry = LineString([to_l93.transform(lo, la) for lo, la in coords])
        self.bearing = float(t["bearing"])
        mid = self.geometry.interpolate(0.5, normalized=True)
        self.mx, self.my = mid.x, mid.y
        self.seckey = key
        self.routename = t["name"]
        self.lon, self.lat = t.get("lon"), t.get("lat")
        self.tmja2 = 0.0  # non utilise pour la photo ; present pour compat meta


def fetch_one_pub(row, cand, n, outdir):
    """fetch_one() de fetch_photos.py, sortie dans le dossier de proposals."""
    fn = outdir / "photos" / f"{row.seckey}_{n}.jpg"
    meta = dict(seckey=row.seckey, n=n, file=fn.name, kind=cand["kind"], pic=cand["id"],
                d=round(cand["d"], 1), mid=round(cand["mid"], 1), date=cand["date"],
                az=cand["az"], producer=cand["producer"], license=cand["license"],
                hd_url=cand["hd"], d_junc=cand.get("d_junc"),
                clon=cand.get("clon"), clat=cand.get("clat"))
    if fn.exists():
        return meta
    try:
        rr = requests.get(cand["hd"], headers=UA, timeout=60)
        rr.raise_for_status()
    except Exception as e:
        print(f"    HD ERR {row.seckey}: {e}")
        return None
    img = Image.open(io.BytesIO(rr.content)).convert("RGB")
    if cand["kind"] == "360":
        try:
            out, cap, pitch, roll, sc = best_crop(img, cand["az"], row.bearing)
        except Exception as e:
            print(f"    CROP ERR {row.seckey}: {e}")
            return None
        meta.update(cap=round(cap, 1) if cap is not None else None,
                    pitch=pitch, roll=roll, score=round(sc, 3))
    else:
        out = img.resize((1600, 900)) if img.size != (1600, 900) else img
        meta.update(cap=None, pitch=None, roll=None, score=None)
    out.save(fn, quality=85)
    meta["lum"] = round(luminance(out.resize((160, 90))), 1)
    return meta


def cmd_fetch(slug, a):
    tgt = load_targets(slug)
    items = list(tgt["streets"].items())
    if a.only:
        wanted = {x.strip() for x in a.only.split(",")}
        items = [(k, v) for k, v in items if k in wanted]
    if a.sample:
        items = items[:: max(1, len(items) // a.sample)][: a.sample]
    if a.limit:
        items = items[: a.limit]
    outdir = LAB / f"photo_proposals_{slug}"
    (outdir / "photos").mkdir(parents=True, exist_ok=True)
    banned = load_bans()

    # reprendre les propositions existantes (relance = complete, pas ecrase)
    pfile = outdir / "proposals.json"
    proposals = json.loads(pfile.read_text(encoding="utf-8")) if pfile.exists() else \
        {"slug": slug, "streets": {}}
    proposals.setdefault("streets", {})

    print(f"{len(items)} rues cibles -> {outdir}")
    done = 0
    for key, t in items:
        row = Row(key, t)
        prev = proposals["streets"].get(key, {}).get("candidates", [])
        known = {str(c.get("pic")) for c in prev}
        try:
            feats = search_cached(row, a.dist)
        except Exception as e:
            print(f"  {key} {t['name']}: search ERR {e}")
            continue
        cands, _ = pick_candidates(row, feats, a.dist, None, 0.0, banned)
        cands = [c for c in cands if str(c["id"]) not in known][: a.max_cand]
        metas = list(prev)
        for c in cands:
            used = {m.get("n") for m in metas}
            n = 1
            while n in used:
                n += 1
            m = fetch_one_pub(row, c, n, outdir)
            if not m:
                continue
            fn = outdir / "photos" / m["file"]
            try:
                m["qm"] = metrics(fn)
            except Exception:
                m["qm"] = None
            m["q"], m["qok"], m["qreasons"] = judge(m, {"bearing": row.bearing})
            metas.append(m)
            time.sleep(0.08)
        proposals["streets"][key] = dict(
            name=t["name"], bearing=t["bearing"], lat=t.get("lat"), lon=t.get("lon"),
            current_photo=t.get("photo"), credit=t.get("credit"), plink=t.get("plink"),
            candidates=metas)
        done += 1
        if done % 10 == 0:
            write_proposals(outdir, proposals)
            print(f"  {done}/{len(items)} rues traitees")
    write_proposals(outdir, proposals)
    n_cand = sum(len(v["candidates"]) for v in proposals["streets"].values())
    print(f"TERMINE : {len(proposals['streets'])} rues, {n_cand} photos candidates")
    print(f"relecture : {outdir / 'index.html'} — supprimer les .jpg refuses, "
          f"puis PR du dossier. Le mainteneur applique via apply.")


def write_proposals(outdir, proposals):
    (outdir / "proposals.json").write_text(
        json.dumps(proposals, ensure_ascii=False, indent=1), encoding="utf-8")
    # planche de contact : chaque rue = une ligne, candidates en vignettes
    cards = []
    for key, st in proposals["streets"].items():
        cands = st.get("candidates", [])
        thumbs = "".join(
            f'<figure><img src="photos/{c["file"]}" loading="lazy">'
            f'<figcaption>{c.get("q") or "?"} '
            f'{"OK" if c.get("qok") else "KO"} '
            f'{(c.get("qreasons") or [""])[0]}</figcaption></figure>'
            for c in cands if (outdir / "photos" / c["file"]).exists())
        cards.append(f'<section><h2>{key} — {st["name"]}</h2><div class="row">{thumbs}</div></section>')
    (outdir / "index.html").write_text(f"""<!doctype html><meta charset=utf-8>
<title>Propositions photos — {proposals['slug']}</title>
<style>body{{background:#0b1020;color:#eee;font-family:sans-serif;margin:2em}}
section{{margin-bottom:2em}} h2{{font-size:1rem;color:#9db4ff}}
.row{{display:flex;gap:.6em;flex-wrap:wrap}} figure{{margin:0;width:340px}}
img{{width:100%;border-radius:8px}} figcaption{{font-size:.75rem;color:#8aa}}</style>
<h1>Propositions photos — {proposals['slug']}</h1>
<p>Supprimez les .jpg refuses dans <code>photos/</code>, puis PR le dossier.</p>
{''.join(cards)}""", encoding="utf-8")


# ------------------------------------------------------------------ apply --

def cmd_apply(slug, propdir):
    propdir = pathlib.Path(propdir)
    pfile = propdir / "proposals.json"
    if not pfile.exists():
        sys.exit(f"{pfile} absent")
    proposals = json.loads(pfile.read_text(encoding="utf-8"))
    corpus_path = DATA / f"corpus_private_{slug}.json"
    if not corpus_path.exists():
        sys.exit(f"{corpus_path} absent — apply est reserve au mainteneur")
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    review_path = DATA / "photo_review.json"
    review = json.loads(review_path.read_text(encoding="utf-8")) if review_path.exists() else {}
    idx_path = CACHE / "photos_index.json"
    index = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {}

    # mapping sNN -> seckey : meme tri que publish.py + verification du nom
    ordered = sorted(corpus["sections"].items(), key=lambda kv: kv[1]["name"])
    key2seckey = {f"s{i:02d}": sk for i, (sk, _) in enumerate(ordered, 1)}
    dist_game = ROOT / "dist" / terr_dir(slug) / "data" / "game.js"
    dist_names = {}
    if dist_game.exists():
        raw = dist_game.read_text(encoding="utf-8")
        dist_names = {k: v.get("name") for k, v in
                      json.loads(raw.split("=", 1)[1].strip().rstrip(";")).get("streets", {}).items()}

    applied, skipped = 0, []
    for key, st in proposals.get("streets", {}).items():
        seckey = key2seckey.get(key)
        if seckey is None:
            skipped.append(f"{key} : absent du corpus")
            continue
        # verification nom corpus <-> proposition <-> dist
        cname = corpus["sections"][seckey]["name"]
        if st.get("name") and st["name"] != cname:
            skipped.append(f"{key} : nom « {st['name']} » != corpus « {cname} »")
            continue
        if dist_names.get(key) and dist_names[key] != cname:
            skipped.append(f"{key} : dist « {dist_names[key]} » != corpus « {cname} »")
            continue
        kept = [c for c in st.get("candidates", [])
                if (propdir / "photos" / c["file"]).exists()]
        if not kept:
            continue  # rue non retenue : rien ne change
        # installe chaque candidate retenue dans cache/photos + index
        entry = index.setdefault(seckey, dict(
            name=cname, tmja2=corpus["sections"][seckey]["tmja2"],
            bearing=corpus["sections"][seckey].get("bearing"),
            lon=corpus["sections"][seckey].get("lon"),
            lat=corpus["sections"][seckey].get("lat"),
            n_cand=0, photos=[]))
        photos = entry.setdefault("photos", [])
        existing_pics = {str(m.get("pic")) for m in photos}
        n0 = 1 + max([int(m.get("n") or 0) for m in photos] or [0])
        added = []
        for c in kept:
            if str(c.get("pic")) in existing_pics:
                continue
            n = n0
            while (CACHE / "photos" / f"{seckey}_{n}.jpg").exists():
                n += 1
            dst = CACHE / "photos" / f"{seckey}_{n}.jpg"
            dst.parent.mkdir(exist_ok=True)
            __import__("shutil").copy2(propdir / "photos" / c["file"], dst)
            m = dict(c)
            m.update(seckey=seckey, n=n, file=dst.name)
            photos.append(m)
            added.append(m)
            n0 = n + 1
        entry["n_cand"] = len(photos)
        if not added:
            continue
        # photo retenue = meilleure candidate ajoutee (qok d'abord, puis q)
        best = max(added, key=lambda m: (bool(m.get("qok")), m.get("q") or 0))
        review[seckey] = {"photo": best["file"], "ok": True, "auto": "public_photos"}
        applied += 1
        print(f"  {key} {cname} -> {best['file']} "
              f"(q={best.get('q')}, {len(added)} candidate(s) ajoutee(s))")

    idx_path.parent.mkdir(exist_ok=True)
    idx_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    review_path.write_text(json.dumps(review, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"TERMINE : {applied} rue(s) appliquee(s)" +
          (f" | ignores : {'; '.join(skipped)}" if skipped else ""))
    print("suite : .venv\\Scripts\\python.exe scripts\\publish.py --territoire " + slug)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export", help="dist -> cibles photo publiques")
    e.add_argument("slug")
    f = sub.add_parser("fetch", help="Panoramax -> dossier de proposals")
    f.add_argument("slug")
    f.add_argument("--limit", type=int, default=0)
    f.add_argument("--only", default=None, help="clés sNN séparées par des virgules")
    f.add_argument("--sample", type=int, default=0)
    f.add_argument("--dist", type=float, default=15)
    f.add_argument("--max-cand", type=int, default=2)
    p = sub.add_parser("apply", help="[mainteneur] proposals -> pipeline prive")
    p.add_argument("slug")
    p.add_argument("dir", help="dossier photo_proposals_<slug>")
    a = ap.parse_args()
    if a.cmd == "export":
        cmd_export(a.slug)
    elif a.cmd == "fetch":
        cmd_fetch(a.slug, a)
    else:
        cmd_apply(a.slug, a.dir)


if __name__ == "__main__":
    main()
