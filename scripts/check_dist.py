"""Controle de non-exposition de dist/ (artefact public). Echoue (code != 0) si fuite evidente.

Verifie :
- extensions interdites (.gpkg .sqlite .db .csv .pkl .parquet .zip .env .ps1 .cmd .py) ;
- fichiers de donnees anormalement larges (> 500 Ko hors photos/vendor) et total > 30 Mo ;
- secrets evidents (api_key, token, secret, Bearer, glpat-, ghp_, AKIA, password) ;
- chemins prives (tmja_rhone, cache/, C:\\Users, .venv, experiments/) ;
- fuite de valeurs : aucun TMJA exact d'une section retenue ; aucun count_id (9 chiffres)
  ni id reseau_mnt (14 chiffres, prefixe 12500) dans game.js ;
- toutes les coordonnees publiees dans la bbox des sections du corpus.

Usage : .venv\\Scripts\\python.exe scripts\\check_dist.py
"""
import sys, json, re, pathlib, argparse
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
DATA, CACHE = pathlib.Path("data"), pathlib.Path("cache")
BAD_EXT = {".gpkg", ".sqlite", ".db", ".csv", ".pkl", ".parquet", ".zip", ".env", ".ps1", ".cmd", ".py", ".sh"}
SECRET_RE = re.compile(r"api[_-]?key|token|secret|Bearer |glpat-|ghp_|AKIA|password", re.I)
# exception documentee : la cle « anon » Supabase est publique par design
# (RLS = insert-only). On n'autorise le motif que sur les lignes qui
# referencement la variable SB_KEY — une cle litterale resterait detectee.
PUBLIC_OK = {"game.js": "SB_KEY"}
PATH_RE = re.compile(r"tmja_rhone|cache[\\/]|C:\\\\Users|\.venv|experiments[\\/]", re.I)
ID9 = re.compile(r"\b\d{9}\b")
ID14 = re.compile(r"\b1250\d{10}\b")

def fail(msg, errs):
    errs.append(msg)
    print("  KO", msg)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="dist", help="artefact a controler")
    a = ap.parse_args()
    DIST = pathlib.Path(a.dir)
    errs = []
    if not (DIST / "index.html").exists():
        sys.exit(f"{DIST}/index.html absent : rien a controler")

    # un sous-dossier qui est lui-meme un artefact (data/game.js + index.html)
    # est controle separement via --dir
    def is_nested_artifact(p):
        for anc in p.relative_to(DIST).parents[:-1]:
            if (DIST / anc / "data" / "game.js").exists() and (DIST / anc / "index.html").exists():
                return True
        return False
    files = [p for p in DIST.rglob("*") if p.is_file() and not is_nested_artifact(p)]
    total = 0
    for p in files:
        total += p.stat().st_size
        rel = p.relative_to(DIST).as_posix()
        if p.suffix.lower() in BAD_EXT:
            fail(f"extension interdite : {rel}", errs)
        if p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".js", ".css", ".html", ".md"} \
                and p.stat().st_size > 500_000:
            fail(f"fichier de donnees > 500 Ko : {rel}", errs)
        if p.suffix.lower() in {".js", ".css", ".html", ".md", ".json", ".txt"}:
            t = p.read_text(encoding="utf-8", errors="ignore")
            if SECRET_RE.search(t):
                ok = PUBLIC_OK.get(rel)
                bad = [l for l in t.splitlines()
                       if SECRET_RE.search(l) and (ok is None or ok not in l)]
                if bad:
                    fail(f"secret potentiel dans {rel}", errs)
            if PATH_RE.search(t):
                fail(f"chemin prive dans {rel}", errs)
    if total > 30e6:
        fail(f"{DIST}/ trop lourd : {total/1e6:.1f} Mo", errs)

    gjs = (DIST / "data" / "game.js")
    txt = gjs.read_text(encoding="utf-8", errors="ignore") if gjs.exists() else ""
    game = json.loads(txt.split("=", 1)[1].strip().rstrip(";"))
    corpus = json.loads((DATA / f"corpus_private_{game.get('terr', 'villefranche')}.json").read_text(encoding="utf-8"))

    def pub_round(v):
        v = float(v)
        if v <= 0:
            return 0
        step = 200 if v < 2000 else 500 if v < 5000 else 1000 if v < 10000 else 2000
        return int(np.floor(v / step + 0.5) * step)
    # les valeurs publiees doivent etre exactement l'arrondi par paliers des valeurs privees
    pmap = {v["name"]: v["tmja"] for v in game["streets"].values()}
    for seckey, s in corpus["sections"].items():
        if s["name"] in pmap and pmap[s["name"]] != pub_round(s["tmja2"]):
            fail(f"TMJA non degrade pour « {s['name']} » (publie {pmap[s['name']]}, attendu {pub_round(s['tmja2'])})", errs)
    # aucun TMJA exact non arrondi ne doit apparaitre tel quel dans le fichier
    exact = {int(round(s["tmja2"])) for s in corpus["sections"].values()
             if int(round(s["tmja2"])) != pub_round(s["tmja2"])}
    # la valeur exacte ne doit pas apparaitre dans les donnees jouables
    # (streets/pairs) ; les km de stats et les decimals sont des contextes
    # legitimes exclus du controle
    # champs jouables uniquement : exclut plink (uuids panoramax) et coords,
    # qui produisent des collisions numeriques sans rapport avec le TMJA
    frag = json.dumps(
        [{k: s.get(k) for k in ("name", "photo", "credit", "facts", "tmja")}
         for s in game["streets"].values()], ensure_ascii=False) \
        + json.dumps(game["pairs"], ensure_ascii=False)
    leaked = [str(v) for v in exact if re.search(rf"(?<![\d.,]){v}(?![\d.,])", frag)]
    if leaked:
        fail(f"TMJA exact(s) dans game.js : {leaked[:5]}", errs)
    ids9 = set(ID9.findall(txt))
    csv_ids = set()
    for csv in list(pathlib.Path("tmja_rhone").glob("trafics*.csv")) + \
            list(pathlib.Path("data_fluxelo").glob("*/trafics*.csv")):
        csv_ids.update(pd.read_csv(csv, usecols=["count_id"]).count_id.astype(str))
    inter = ids9 & csv_ids
    if inter:
        fail(f"count_id Fluxelo dans game.js : {sorted(inter)[:5]}", errs)
    if ID14.search(txt):
        fail("id reseau_mnt (14 chiffres) dans game.js", errs)

    secs = corpus["sections"]
    xs = [c[1] for s in secs.values() for c in s["line"]]
    ys = [c[0] for s in secs.values() for c in s["line"]]
    bbox = (min(ys) - .01, min(xs) - .01, max(ys) + .01, max(xs) + .01)
    for pid, st in game["streets"].items():
        for la, lo in st["line"] + [[st["lat"], st["lon"]]]:
            if not (bbox[0] <= la <= bbox[2] and bbox[1] <= lo <= bbox[3]):
                fail(f"coordonnee hors bbox corpus : {pid} ({la},{lo})", errs)
                break
    n_pairs_ok = all(p["a"] in game["streets"] and p["b"] in game["streets"] for p in game["pairs"])
    if not n_pairs_ok:
        fail("paire(s) referencant une rue absente", errs)

    print(f"\ncontrole {DIST}/ : {len(files)} fichiers, {total/1e6:.1f} Mo, "
          f"{len(game['streets'])} rues, {len(game['pairs'])} paires")
    if errs:
        sys.exit(f"ECHEC : {len(errs)} fuite(s) evidente(s)")
    print("check_dist : VERT")

if __name__ == "__main__":
    main()
