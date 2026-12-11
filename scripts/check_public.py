"""Audit anti-fuite pour la publication publique du depot.

Le repo public ne doit contenir QUE : app/, scripts/, dist/ (artefact deja
controle par check_dist.py), docs et experiments/. Ce script verifie que
`git ls-files` ne contient rien de prive :

- chemins denies : data_fluxelo/, tmja_rhone/, cache/, lab/, .venv/, .devin/,
  data/corpus_private*, data/photo_review.json, data/photo_overrides.json,
  data/photo_ban.json ;
- extensions de donnees brutes (.gpkg .csv .pkl .parquet .sqlite .db .zip
  .env .pem .key .pt .feather .shp .tif ...) ;
- secrets evidents dans les fichiers texte ;
- chemins personnels (C:\\Users, D:\\Fluxelo-dev, edouard.jourdan).

Exception documentee : la cle « anon » Supabase est publique par design
(RLS = insert-only) — les motifs de secret sont ignores sur les lignes
referencant SB_KEY, comme dans check_dist.py.

Usage : .venv\\Scripts\\python.exe scripts\\check_public.py
Sortie : OK ou liste des fuites, code retour != 0 si au moins une fuite.
"""
import re, subprocess, sys, pathlib

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent

# --- denylist de chemins (regex sur le chemin relatif git, / comme separateur) ---
DENY_PATH = re.compile(
    r"^(data_fluxelo|tmja_rhone|cache|lab|\.venv|\.devin)/"
    r"|^data/corpus_private"
    r"|^data/photo_(review|overrides|ban)\.json$"
)

# --- extensions de donnees brutes interdites dans un repo public ---
DENY_EXT = {
    ".gpkg", ".sqlite", ".sqlite3", ".db", ".csv", ".pkl", ".pickle",
    ".parquet", ".feather", ".zip", ".env", ".pem", ".key", ".p12",
    ".pt", ".pth", ".onnx", ".ckpt", ".shp", ".shx", ".dbf", ".prj",
    ".tif", ".tiff", ".gpkg-journal",
}

# --- extensions scannees pour secrets / chemins perso (texte uniquement) ---
TEXT_EXT = {
    ".py", ".js", ".mjs", ".html", ".css", ".md", ".txt", ".json",
    ".yml", ".yaml", ".sql", ".cmd", ".ps1", ".geojson", ".gitignore",
    ".gitlab-ci", ".example", ".cfg", ".ini", ".toml",
}

SECRET_RES = [
    re.compile(r"sb_secret_[A-Za-z0-9]", re.I),
    re.compile(r"service_role[\"'`\s]*[:=]", re.I),
    re.compile(r"glpat-[A-Za-z0-9_-]{15,}"),
    re.compile(r"ghp_[A-Za-z0-9]{30,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{30,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"api[_-]?key[\"'\s]*[:=][\"'\s]*[A-Za-z0-9_\-]{20,}", re.I),
    re.compile(r"password[\"'\s]*[:=][\"'\s]*[^\s\"']{8,}", re.I),
]

PERSONAL_RES = [
    re.compile(r"[A-Za-z]:\\\\Users\\\\", re.I),
    re.compile(r"[A-Za-z]:/Users/", re.I),
    re.compile(r"/home/[a-z]"),
    re.compile(r"Fluxelo-dev", re.I),
    re.compile(r"edouard\.jourdan", re.I),
]

# lignes legitimes : la cle anon Supabase est publique par design
OK_LINE = re.compile(r"SB_KEY|sb_publishable_")

# ce script contient les motifs qu'il cherche : il est exempte du scan
# de contenu (son chemin reste soumis a la denylist comme les autres)
SELF = "scripts/check_public.py"


def tracked_files():
    out = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if out.returncode != 0:
        sys.exit("git ls-files a echoue : " + out.stderr.strip())
    return [l.strip() for l in out.stdout.splitlines() if l.strip()]


def main():
    files = tracked_files()
    leaks = []

    for rel in files:
        norm = rel.replace("\\", "/")
        if DENY_PATH.search(norm):
            leaks.append(f"chemin prive tracke : {rel}")
            continue
        ext = pathlib.PurePosixPath(norm).suffix.lower()
        if ext in DENY_EXT:
            leaks.append(f"extension de donnee brute : {rel}")
            continue
        if ext not in TEXT_EXT and ext != "":
            continue  # binaire non texte : pas de scan de contenu
        if norm == SELF:
            continue
        p = ROOT / rel
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            leaks.append(f"illisible : {rel} ({e})")
            continue
        if len(text) > 2_000_000:
            continue  # trop gros pour un scan ligne a ligne fiable
        for i, line in enumerate(text.splitlines(), 1):
            if OK_LINE.search(line):
                continue
            for rx in SECRET_RES:
                if rx.search(line):
                    leaks.append(f"secret probable {rel}:{i} [{rx.pattern[:30]}...]")
                    break
            else:
                for rx in PERSONAL_RES:
                    if rx.search(line):
                        leaks.append(f"chemin personnel {rel}:{i}")
                        break

    if leaks:
        print(f"ECHEC : {len(leaks)} fuite(s) potentielle(s) dans les fichiers trackes :\n")
        for l in leaks[:60]:
            print("  -", l)
        if len(leaks) > 60:
            print(f"  ... et {len(leaks) - 60} autre(s)")
        print("\nCes fichiers ne doivent PAS etre publies. Voir .gitignore et CONTRIBUTING.md.")
        return 1
    print(f"OK : {len(files)} fichiers trackes, aucune fuite evidente.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
