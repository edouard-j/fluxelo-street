"""Registre des territoires Street : data/territories.json.

Source unique de verite pour publish.py (labels, liens relatifs entre
artefacts, communes couvertes, prepositions) et pour add_city.py (ajout
atomique : l'entree n'est exposee aux liens qu'apres bascule published=true).

Format :
{
  "order": ["villefranche", "lyon_metropole", ...],      # ordre canonique
  "territories": {
    "<slug>": {
      "label": "Grand Poitiers",       # libelle affiche
      "dir": "grand-poitiers/",        # dossier sous dist/ ("" = racine)
      "dataset": "tmja_cd86",          # dossier source Fluxelo (informatif)
      "communes": ["86019", ...],      # codes INSEE -> marquage « Déjà jouable »
      "prep": {"of": "du Grand Poitiers", "in": "dans le Grand Poitiers"},
      "published": false               # visible dans les liens seulement si true
    }
  }
}
"""
import json, os, pathlib, unicodedata

DATA = pathlib.Path("data")
REG_PATH = DATA / "territories.json"

# Repli quand le registre n'existe pas : les deux territoires historiques.
DEFAULT_REGISTRY = {
    "order": ["villefranche", "lyon_metropole"],
    "territories": {
        "villefranche": {
            "label": "Villefranche-sur-Saône", "dir": "", "dataset": "tmja_rhone",
            "communes": ["69264"],
            "prep": {"of": "de Villefranche-sur-Saône", "in": "à Villefranche-sur-Saône"},
            "published": True,
        },
        "lyon_metropole": {
            "label": "Métropole de Lyon", "dir": "lyon/", "dataset": "tmja_rhone",
            # geo.api.gouv.fr/epcis/200046977/communes (58 communes, stable 2015+)
            "communes": [
                "69003", "69029", "69033", "69034", "69040", "69044", "69046", "69063",
                "69068", "69069", "69071", "69072", "69081", "69085", "69087", "69088",
                "69089", "69091", "69096", "69100", "69116", "69117", "69123", "69127",
                "69142", "69143", "69149", "69153", "69163", "69168", "69191", "69194",
                "69199", "69202", "69204", "69205", "69207", "69233", "69244", "69250",
                "69256", "69259", "69260", "69266", "69271", "69273", "69275", "69276",
                "69278", "69279", "69282", "69283", "69284", "69286", "69290", "69292",
                "69293", "69296",
            ],
            "prep": {"of": "de la Métropole de Lyon", "in": "dans la Métropole de Lyon"},
            "published": True,
        },
    },
}


def load_registry():
    """Registre courant ; DEFAULT_REGISTRY si le fichier est absent."""
    if REG_PATH.exists():
        return json.loads(REG_PATH.read_text(encoding="utf-8"))
    return json.loads(json.dumps(DEFAULT_REGISTRY))


def save_registry(reg):
    """Ecriture atomique (tmp + replace) : jamais de registre a moitie ecrit."""
    DATA.mkdir(exist_ok=True)
    tmp = REG_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, REG_PATH)


def slugify(name):
    """« Grand Poitiers » -> « grand-poitiers » (ascii, minuscule, tirets)."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    s = "".join(c if c.isalnum() else "-" for c in s.lower())
    while "--" in s:
        s = s.replace("--", "-")
    return s.strip("-")


def default_prep(label):
    """Prepositions FR par defaut pour un libelle de territoire.
    « Mâcon » -> de/à ; « Grand Poitiers » -> du/dans le ; « La Roche » -> de la/dans la."""
    for art, of, ins in (("Grand ", "du ", "dans le "), ("Grande ", "de la ", "dans la "),
                         ("Le ", "du ", "au "), ("La ", "de la ", "dans la "),
                         ("Les ", "des ", "aux "), ("Métropole ", "de la ", "dans la ")):
        if label.startswith(art):
            return {"of": of + label, "in": ins + label}
    if label.endswith(" Métropole"):
        return {"of": "de " + label, "in": "dans " + label}
    return {"of": "de " + label, "in": "à " + label}


def rel_dir(entry_dir):
    """dir canonique normalise : "" ou "sous/dossier/" (toujours termine par /)."""
    d = (entry_dir or "").strip("/")
    return (d + "/") if d else ""


def rel_link(from_dir, to_dir):
    """Lien relatif d'un artefact vers un autre, racine dist = "".
    "" -> "lyon/" : "lyon/" ; "lyon/" -> "" : "../" ; "a/" -> "b/" : "../b/"."""
    depth = rel_dir(from_dir).count("/")
    return "../" * depth + rel_dir(to_dir)


def published_territories(reg, current=None):
    """Territoires exposables en liens : published=true, + current (l'artefact
    en cours de construction s'inclut toujours pour ses propres communes)."""
    out = {}
    for slug in reg.get("order", []):
        e = reg["territories"].get(slug)
        if e and (e.get("published") or slug == current):
            out[slug] = e
    return out
