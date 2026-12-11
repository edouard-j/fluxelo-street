"""Synchronise l'UI (app/ -> dist/) sans regenerer les donnees.

publish.py regenere un artefact complet (photos, data/game.js...) depuis le
corpus prive. Quand seuls index.html / style.css / game.js / comprendre.html
changent, sync_ui.py les recopie dans dist/ racine et dans chaque
sous-artefact territoire (dist/<ville>/). Les donnees et photos existantes
sont conservees.

Usage : .venv\\Scripts\\python.exe scripts\\sync_ui.py [--dir dist]
"""
import shutil, pathlib, argparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = ROOT / "app"
UI_FILES = ["index.html", "style.css", "game.js", "comprendre.html"]


def is_artifact(d):
    return d.is_dir() and (d / "index.html").exists() and (d / "data" / "game.js").exists()


def sync(dst):
    n = 0
    for f in UI_FILES:
        src = APP / f
        if src.exists():
            shutil.copy2(src, dst / f)
            n += 1
    if (APP / "vendor").exists():
        shutil.copytree(APP / "vendor", dst / "vendor", dirs_exist_ok=True)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="dist")
    a = ap.parse_args()
    dist = ROOT / a.dir
    if not (dist / "index.html").exists():
        raise SystemExit(f"{dist} n'est pas un artefact (index.html absent)")
    targets = [dist] + sorted(d for d in dist.iterdir() if is_artifact(d))
    for t in targets:
        n = sync(t)
        print(f"  {t.relative_to(ROOT)} <- {n} fichiers UI")
    print(f"OK : {len(targets)} artefact(s) synchronise(s)")


if __name__ == "__main__":
    main()
