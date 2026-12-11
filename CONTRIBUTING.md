# Contribuer à STREET

STREET est un jeu de la suite **Fluxelo** : deviner le trafic routier réel
d'une rue à partir de sa photo, de son nom et de sa carte. Ce dépôt est
public ; une partie des données et du pipeline reste **privée** (chez le
mainteneur). Ce guide explique qui peut faire quoi, et comment.

## Carte du dépôt

| Chemin | Public ? | Rôle |
|---|---|---|
| `app/` | ✅ | front-end source : `index.html`, `style.css`, `game.js`, `comprendre.html`, `vendor/leaflet` |
| `dist/` | ✅ | artefact jouable autonome (HTML+JS+photos+`data/game.js` par territoire) — **régénéré par scripts, jamais édité à la main** |
| `scripts/` | ✅ | pipeline de génération (sections → photos → corpus → publish) + outils |
| `data/territories.json` | ✅ | registre des territoires (labels, dossiers, communes) |
| `experiments/` | ✅ | sondes one-shot de la phase discovery — **non maintenues**, voir `experiments/README.md` |
| `deployment/` | ✅ | templates Hugging Face Space + migrations Supabase |
| `data_fluxelo/`, `tmja_rhone/` | ❌ privé | GeoPackages et CSV de trafic sources — **jamais dans le repo** |
| `cache/`, `lab/`, `.venv/` | ❌ privé | caches et sorties de travail du pipeline |
| `data/corpus_private_*.json`, `data/photo_review.json`, `data/photo_overrides.json`, `data/photo_ban.json` | ❌ privé | corpus de travail : TMJA exacts, ids internes, revues photo |

> Le fichier `.gitignore` est la référence : si un chemin n'y figure pas
> explicitement, il est censé être public. En cas de doute, ne committe pas.

## Règle d'or

1. **Jamais de donnée privée dans un commit** — ni corpus, ni cache, ni
   GeoPackage, ni secret. `scripts/check_public.py` doit passer avant tout
   push : `.venv\Scripts\python.exe scripts\check_public.py`.
2. **`dist/` ne s'édite pas à la main** — il est produit par les scripts.
   Pour le front : éditer `app/` puis `sync_ui.py`. Pour les données :
   voir les lanes ci-dessous.
3. **Pas de secret** — la seule clé embarquée (`sb_publishable_…` dans
   `app/game.js`) est publique par design (Supabase RLS, insert-only).

## Lane 1 — Front-end et mécaniques de jeu

La plus simple, aucun accès privé requis.

- Le jeu lit ses données depuis `window.STREET_GAME` (voir
  `dist/<territoire>/data/game.js` pour le format : `streets`, `pairs`,
  `stats`). Les mécaniques vivent dans `app/game.js` (JS vanilla, pas de
  build).
- Modifiez `app/index.html`, `app/style.css`, `app/game.js`,
  `app/comprendre.html`, puis synchronisez vers tous les artefacts :

  ```
  .venv\Scripts\python.exe scripts\sync_ui.py
  ```

- Vérifiez : `.venv\Scripts\python.exe scripts\check_dist.py` puis
  `start.cmd` pour jouer.
- Les hooks de test (`?auto=1`, `?selftest=1`, `?instant=1`…) sont
  documentés dans `README.md` — ils permettent de vérifier une mécanique
  sans jouer à la main.
- Poussez une PR avec `app/` **et** `dist/` regénéré.

## Lane 2 — Nouvelle ville avec vos propres données de trafic

Si vous avez une source de TMJA autre que Fluxelo (Avatar, données
ouvertes, modèle maison…), vous pouvez produire un territoire complet.
Toute la chaîne ne consomme qu'**un seul fichier intermédiaire** :
`cache/sections_<slug>.pkl`.

### Étape 0 — produire `sections_<slug>.pkl`

Depuis un GeoJSON de LineString (WGS84) ou un CSV avec colonne `wkt` :

```
.venv\Scripts\python.exe scripts\build_sections_generic.py mon-ville --input rutes.geojson
```

Propriétés attendues par feature : `name` + `tmja` (requis) ; `lanes`,
`speed`, `oneway`, `frc`, `fow` optionnels (défauts documentés dans le
script). Le pkl produit a exactement le schéma attendu par la suite —
colonnes Fluxelo-only neutralisées, `mnt_id` = hash stable anti-collision.

### Étapes suivantes — la chaîne standard

```
:: 1. emprise (API publiques : geo.api.gouv.fr / Nominatim)
.venv\Scripts\python.exe scripts\fetch_territory.py mon-ville "Nom de la zone, France"

:: 2. photos Panoramax (vivier + recadrage + juge qualité en ligne)
.venv\Scripts\python.exe scripts\fetch_photos.py --territoire mon-ville --wide --all-sections
.venv\Scripts\python.exe scripts\photo_quality.py

:: 3. sélection du corpus + paires étiquetées
.venv\Scripts\python.exe scripts\select_corpus.py --territoire mon-ville --train lyon_metropole

:: 4. artefact public + garde-fou
.venv\Scripts\python.exe scripts\publish.py --territoire mon-ville --out cache/_staging/mon-ville
.venv\Scripts\python.exe scripts\check_dist.py --dir cache/_staging/mon-ville
```

Puis ajouter l'entrée dans `data/territories.json` (copier une entrée
existante : `label`, `dir`, `dataset` = nom de votre source, `communes`,
`prep`, `published: false` le temps de la revue) et ouvrir une PR avec
`dist/mon-ville/` + le registre.

> **Limites connues** : le modèle d'attente de `select_corpus` est calibré
> sur le corpus Fluxelo — avec une autre source, les étiquettes de paires
> (confirme/serré/surprise) restent des heuristiques. Le jeu reste valide
> (TMJA réels), la « surprise » est simplement moins calibrée. Les colonnes
> `fow`/`frc`/`ft_/tf_` sont des attributs Fluxelo : les défauts de
> `build_sections_generic.py` suffisent pour démarrer, affinez depuis OSM
> si besoin.

Le mainteneur peut aussi intégrer votre territoire via son pipeline
privé (`add-city.cmd`) s'il dispose de la source Fluxelo correspondante.

## Lane 3 — Nouvelles photos sur un territoire existant

Vous n'avez pas les données privées, mais `dist/` contient déjà tout ce
qu'il faut pour chasser de meilleures photos Panoramax.

### Côté contributeur (vous)

```
.venv\Scripts\python.exe scripts\public_photos.py export villefranche
.venv\Scripts\python.exe scripts\public_photos.py fetch villefranche --limit 10
```

- `export` lit `dist/<dir>/data/game.js` (public) → cibles photo.
- `fetch` produit `lab/photo_proposals_<slug>/` : photos candidates
  recadrées + `proposals.json` + planche `index.html`.
- **Relecture** : ouvrez la planche, supprimez les `.jpg` refusés dans
  `photos/`, puis PR le dossier `lab/photo_proposals_<slug>/`…

> `lab/` est gitignoré : pour la PR, copiez le dossier de proposals dans
> `proposals/<slug>/` à la racine (ou demandez au mainteneur de l'appliquer
> depuis votre fork). Le format `proposals.json` + `photos/` est stable.

### Côté mainteneur

```
.venv\Scripts\python.exe scripts\public_photos.py apply <slug> lab/photo_proposals_<slug>
.venv\Scripts\python.exe scripts\publish.py --territoire <slug>
```

`apply` mappe `sNN → seckey` via le corpus privé (vérifié par nom),
installe les photos retenues dans `cache/photos/`, met à jour
`photos_index.json` et `photo_review.json`, puis `publish.py` régénère
l'artefact. Les photos déjà connues et rejetées sont dédupliquées
automatiquement.

## Checks avant de pousser

```
.venv\Scripts\python.exe scripts\check_public.py   # aucune fuite privée dans git ls-files
.venv\Scripts\python.exe scripts\check_dist.py     # dist/ = artefact public sain
```

## Environnement

- Python 3.12+, `pip install -r` des dépendances listées dans les imports
  (`geopandas`, `shapely`, `pyogrio`, `pandas`, `numpy`, `Pillow`,
  `scipy`, `requests`, `pyproj`) — le plus simple : demander au
  mainteneur le `requirements.txt` de son `.venv`, ou recréer via les
  imports de `scripts/`.
- `start.cmd` / `start.ps1` lancent le jeu depuis `dist/` en local.
- Réseau requis pour : Nominatim/geo.api.gouv.fr (emprises), Panoramax
  (photos), Overpass (compléments OSM). Les caches `cache/` rendent les
  relances bon marché.

## Ce qui reste réservé au mainteneur

- `data_fluxelo/`, `tmja_rhone/` : sources de trafic brutes.
- `add-city.cmd`, `update_photos.cmd` : pipeline complet Fluxelo.
- `data/corpus_private_*`, `photo_review.json`, `photo_ban.json` :
  vérité terrain privée.
- La régénération de `dist/` **données** (`publish.py` complet) : les
  contributeurs proposent via les lanes 2/3, le mainteneur promeut.
