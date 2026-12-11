"""Fait evoluer les photos d'un territoire publie : moisson ciblee,
suppressions, puis republication — en une commande.

Modes :
  (defaut) moisson : scan + fetch_photos (filtre --communes optionnel,
    --target/--pop, --refetch) + photo_quality + republication
    (add_city --etapes corpus,staging,promote)
  --sync     reconcilie index <-> suppressions : cache/photos/ ET
             dist/<dir>/photos/ (photos publiees supprimees a la main).
             Si des photos ont saute : bans + republication automatique
             pour que le jeu reste coherent, puis rapport final.
  --export   exporte les photos candidates dans lab/review_photos/<slug>/
             (+ index.html) puis s'arrete
  --apply D  applique les suppressions faites dans l'export D, puis chaine
             complete (quality -> corpus -> staging -> promote)

Le rapport final (photos validees / rues / paires par territoire) est
affiche a chaque run via photo_admin.py report.

Usage : .venv\\Scripts\\python.exe scripts\\update_photos.py <slug> [options]
"""
import sys, json, pathlib, argparse, subprocess

sys.path.insert(0, str(pathlib.Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8")
CACHE = pathlib.Path("cache")


def run(cmd, capture=False):
    print(f"\n>>> {' '.join(str(c) for c in cmd)}", flush=True)
    r = subprocess.run([str(c) for c in cmd], capture_output=capture,
                       text=True, encoding="utf-8", errors="replace")
    if capture:
        sys.stdout.write(r.stdout or "")
        sys.stdout.flush()
    if r.returncode:
        sys.exit(f"\nABANDON — commande echouee (code {r.returncode})")
    return r.stdout or "" if capture else None


def py(script, *args, capture=False):
    return run([sys.executable, pathlib.Path("scripts") / script, *args],
               capture=capture)


def ensure_communes(slug, spec):
    """Couvre le geojson des communes demandees : lance build_communes.py
    pour les codes/noms manquants (le fichier peut deja exister)."""
    import unicodedata
    f = CACHE / f"communes_{slug}.geojson"
    feats = json.loads(f.read_text(encoding="utf-8"))["features"] \
        if f.exists() else []
    norm = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s.lower())
                           if not unicodedata.combining(c))
    parts = [t.strip() for t in spec.split(",") if t.strip()]
    missing = [w for w in parts
               if not any(ft["properties"]["code"] == w
                          or norm(w) == norm(ft["properties"].get("nom") or "")
                          or norm(w) in norm(ft["properties"].get("nom") or "")
                          for ft in feats)]
    if not missing:
        return
    codes = [t for t in missing if t.isdigit()]
    names = [t for t in missing if not t.isdigit()]
    print(f"communes a ajouter au contour : {', '.join(missing)}")
    if codes:
        py("build_communes.py", slug, "--codes", ",".join(codes))
    if names:
        py("build_communes.py", slug, "--names", ",".join(names))


def communes_pop(slug, spec):
    """Population cumulee des communes de la spec (approximation pour la
    cible photos automatique) — None si indisponible."""
    f = CACHE / f"communes_{slug}.geojson"
    if not f.exists():
        return None
    import unicodedata
    feats = json.loads(f.read_text(encoding="utf-8"))["features"]
    norm = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s.lower())
                           if not unicodedata.combining(c))
    tot = 0
    for w in [t.strip() for t in spec.split(",") if t.strip()]:
        hits = [ft for ft in feats
                if ft["properties"]["code"] == w
                or norm(ft["properties"].get("nom") or "") == norm(w)]
        if not hits:
            hits = [ft for ft in feats
                    if norm(w) in norm(ft["properties"].get("nom") or "")]
        tot += sum(ft["properties"].get("population") or 0 for ft in hits)
    return tot or None


def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def territories_dispo():
    try:
        import terrlib
        reg = terrlib.load_registry()
        return [(t, (reg["territories"].get(t) or {}).get("label") or t)
                for t in reg.get("order", [])
                if (CACHE / f"sections_{t}.pkl").exists()], \
               set(reg["territories"])
    except Exception:
        return [(p.stem.split("sections_", 1)[1], "")
                for p in sorted(CACHE.glob("sections_*.pkl"))], \
               {p.stem.split("sections_", 1)[1]
                for p in CACHE.glob("sections_*.pkl")}


def interactive(ap):
    """Lancement sans argument : aide, choix d'une ville dédiée ou actions
    globales multi-territoires. Retourne le namespace argparse."""
    print(__doc__.split("Usage :")[-1].strip() + "\n")
    print("  --communes \"Grenoble\"|codes   perimetre de moisson "
          "(noms et/ou INSEE)\n"
          "  --target N / --pop N          cible photos qualite / population\n"
          "  --export                      exporte lab/review_photos/<slug>/\n"
          "  --apply <dir>                 applique les suppressions de l'export\n"
          "  --sync                        reconcilie index + dist/ "
          "(bans) et republie si photos supprimees\n"
          "  --no-publish                  s'arrete apres photo_quality\n"
          "  --limit N --refetch --dist M --max-cand N --margin N --seuil F\n")
    avail, known = territories_dispo()
    print("Territoires disponibles :")
    for slug, label in avail:
        print(f"  {slug:<28} {label}")
    import shlex
    while True:
        c = ask("\nMAJ corpus d'une ville dediee ? (O/N) [N] : ").lower()
        if c in ("o", "y", "oui"):
            extra = ""
            while True:
                line = ask("Slug du territoire "
                           "(ou ligne complete ex. slug --communes \"X\" --target 40) : ")
                # tolere une ligne de commande complete : premier token = slug,
                # le reste devient les options
                toks = [t.strip("\"'") for t in shlex.split(line, posix=False)] \
                    if line else []
                slug = toks[0] if toks else ""
                if slug in known:
                    extra = " ".join(toks[1:])
                    break
                print(f"  « {slug or '?'} » inconnu du registre — "
                      f"choisis le slug exact dans la liste ci-dessus.")
            if extra:
                print(f"  options relevees : {extra}")
                opts = extra
            else:
                opts = ask("Options (Entree = moisson complete ; ex. "
                           "--communes \"X\" --target 40 | --export | "
                           "--apply <dir> | --sync | --no-publish) : ")
            toks = [t.strip("\"'") for t in shlex.split(opts, posix=False)] \
                if opts else []
            return ap.parse_args([slug] + toks)
        # N -> actions globales
        while True:
            print("\nActions globales :")
            print("  [1] sync — reconcilie cache/photos + dist/photos "
                  "(tous territoires) : bans + republication auto si besoin")
            print("  [2] rapport — photos validees / rues / paires")
            print("  [V] retour : MAJ corpus d'une ville")
            print("  [Q] quitter")
            g = ask("> ").lower()
            if g in ("q", "", "quit"):
                sys.exit(0)
            if g == "1":
                out = py("photo_admin.py", "scan", capture=True) or ""
                slugs = [ln.split(None, 1)[1] for ln in out.splitlines()
                         if ln.startswith("REPUBLISH ")]
                if slugs:
                    print(f"\n{len(slugs)} territoire(s) a republier : "
                          + ", ".join(slugs))
                    py("photo_quality.py", "--seuil", "0.45")
                    for s in slugs:
                        py("add_city.py", "--slug", s,
                           "--etapes", "corpus,staging,promote")
                    py("photo_admin.py", "report")
                else:
                    print("\naucune photo supprimee — rien a republier")
            elif g == "2":
                py("photo_admin.py", "report")
            elif g == "v":
                break
            else:
                print("choix invalide")


def main():
    ap = argparse.ArgumentParser(
        description="Fait evoluer les photos d'un territoire (moisson ciblee / "
                    "suppressions) puis republie l'artefact.",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", nargs="?", help="cle du territoire (registre data/territories.json)")
    ap.add_argument("--communes", help="perimetre de moisson : codes INSEE et/ou "
                    "noms separes par des virgules (ex. \"Grenoble\" ou "
                    "\"38185,38102\") — requiert cache/communes_<slug>.geojson "
                    "(construit auto si absent)")
    ap.add_argument("--target", type=int, help="cible de sections a photo qualite "
                    "dans le perimetre (defaut : bareme population)")
    ap.add_argument("--pop", type=int, help="population -> cible auto "
                    "(<=150k:30, <=250k:40, >250k:50 ; defaut : population des "
                    "communes filtrees si --communes, sinon 30)")
    ap.add_argument("--dist", type=float, default=15)
    ap.add_argument("--max-cand", type=int, default=2)
    ap.add_argument("--margin", type=int, default=None,
                    help="marge au-dela de --target (defaut fetch_photos : proportionnelle)")
    ap.add_argument("--limit", type=int, default=0, help="borne de test")
    ap.add_argument("--seuil", type=float, default=0.45)
    ap.add_argument("--refetch", action="store_true",
                    help="reessaie aussi les sections deja traitees (candidats inedits)")
    ap.add_argument("--train", help="territoire d entrainement du modele d attente")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--sync", action="store_true",
                      help="scan seul : reconcilie index <-> suppressions manuelles")
    mode.add_argument("--export", action="store_true",
                      help="exporte lab/review_photos/<slug>/ puis s arrete")
    mode.add_argument("--apply", metavar="DIR",
                      help="applique les suppressions de l export DIR puis chaine complete")
    ap.add_argument("--no-publish", action="store_true",
                    help="s arrete apres photo_quality (pas de republication)")
    if len(sys.argv) == 1 and sys.stdin.isatty():
        a = interactive(ap)
    else:
        a = ap.parse_args()
    if not a.slug:
        sys.exit("slug requis : update_photos.cmd <slug> [options]")

    print("== update_photos ==")
    print(f"territoire : {a.slug}")
    if not (CACHE / f"sections_{a.slug}.pkl").exists():
        avail = sorted(p.stem.split("sections_", 1)[1]
                       for p in CACHE.glob("sections_*.pkl"))
        sys.exit(f"territoire inconnu « {a.slug} » — disponibles : "
                 + ", ".join(avail))
    # le slug doit etre un territoire du registre : les sections_*.pkl
    # contiennent aussi des experiences hors pipeline (ex. « grenoble »)
    try:
        import terrlib
        if a.slug not in terrlib.load_registry()["territories"]:
            avail = sorted(terrlib.load_registry()["territories"])
            sys.exit(f"« {a.slug} » absent du registre — disponibles : "
                     + ", ".join(avail))
    except ImportError:
        pass

    if a.export:
        py("photo_admin.py", "export", a.slug)
        py("photo_admin.py", "report")
        return

    # scan : toujours en premier (gratuit) — index coherent avant tout travail.
    # Il reconcilie aussi dist/<dir>/photos/ (photos publiees supprimees a la
    # main) et annonce le total via « RESULT deleted=N ».
    out = py("photo_admin.py", "scan", "--territoire", a.slug,
             capture=a.sync or a.apply)

    def republier():
        py("photo_quality.py", "--seuil", str(a.seuil))
        if not a.no_publish:
            args = ["--slug", a.slug, "--etapes", "corpus,staging,promote"]
            if a.train:
                args += ["--train", a.train]
            py("add_city.py", *args)

    if a.sync:
        # des photos ont saute (cache ou dist) -> republier pour que le jeu
        # reste coherent ; sinon simple rapport
        deleted = 0
        for line in (out or "").splitlines():
            if line.startswith("RESULT deleted="):
                deleted = int(line.split("=", 1)[1])
        if deleted:
            print(f"\n{deleted} photo(s) supprimee(s) — republication...")
            republier()
        py("photo_admin.py", "report")
        return

    if a.apply:
        py("photo_admin.py", "apply", a.slug, a.apply)
    elif not a.sync:
        # ---------- moisson ----------
        if a.communes:
            ensure_communes(a.slug, a.communes)
        args = ["--territoire", a.slug, "--wide", "--all-sections",
                "--dist", str(a.dist), "--max-cand", str(a.max_cand)]
        if a.margin is not None:
            args += ["--margin", str(a.margin)]
        if a.communes:
            args += ["--communes", a.communes]
        if a.target is not None:
            args += ["--target", str(a.target)]
        elif a.pop is not None:
            args += ["--pop", str(a.pop)]
        elif a.communes:
            pop = communes_pop(a.slug, a.communes)
            if pop:
                args += ["--pop", str(pop)]
                print(f"cible auto : population ~{pop} -> bareme fetch_photos")
        if a.limit:
            args += ["--limit", str(a.limit)]
        if a.refetch:
            args += ["--refetch"]
        py("fetch_photos.py", *args)

    republier()

    py("photo_admin.py", "report")


if __name__ == "__main__":
    main()
