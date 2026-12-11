# Ajouter une ville à STREET — mode d'emploi

> **Deux publics.** Ce document décrit le parcours **mainteneur** (données
> Fluxelo brutes dans `data_fluxelo/`). Un contributeur externe **sans**
> données Fluxelo peut ajouter une ville via ses propres données de
> trafic : `scripts\build_sections_generic.py` + la chaîne manuelle —
> voir `CONTRIBUTING.md` lane 2. `add-city.cmd` reste réservé à
> l'instance qui détient les GeoPackages.

Une seule commande transforme un dossier de données Fluxelo + une emprise en
un nouveau territoire jouable publié dans `dist/`, avec garde-fous : si la
ville n'est pas jouable (couverture Fluxelo ou Panoramax insuffisante, corpus
trop pauvre), le script **s'arrête en l'expliquant et ne publie rien**.

## Prérequis

- Le venv du projet (`.venv\`) — déjà utilisé par `start.cmd`.
- Un dossier dataset au format Fluxelo contenant :
  `reseau.gpkg`, `reseau_mnt.gpkg`, `trafics*.csv`
  (ex. `data_fluxelo\tmja_cd86` — ou n'importe quel chemin).
- Une connexion réseau : Nominatim/geo.api.gouv.fr pour l'emprise,
  API Panoramax + téléchargements HD pour les photos.

## La commande

```
.\add-city.cmd --data <dossier-dataset> <emprise> [--slug <clé>] [--label "<Nom>"]
```

L'emprise (obligatoire, une seule option) :

| Option | Source | Quand l'utiliser |
|---|---|---|
| `--epci <SIREN ou nom>` | geo.api.gouv.fr — union des contours communaux officiels | intercommunalités / métropoles (recommandé) |
| `--insee <code>` | geo.api.gouv.fr — contour communal officiel | une seule commune |
| `--zone "<Nom, France>"` | Nominatim — 1er polygone `boundary` (`--pick N` pour un autre candidat) | cas général |
| `--geojson <fichier>` | votre fichier (Feature, FeatureCollection ou géométrie) | emprise sur mesure / secours hors API |

Exemples :

```
.\add-city.cmd --data data_fluxelo\tmja_cd86 --epci 200069854 --slug grand-poitiers --label "Grand Poitiers"
.\add-city.cmd --data data_fluxelo\tmja_cd31 --epci "Toulouse Métropole"
.\add-city.cmd --data D:\exports\tmja_xx --geojson emprise.geojson --slug maville --label "Ma Ville"
```

Sans argument, le script pose les questions essentielles. `--dry-run` affiche la
résolution (dataset, emprise, superficie) sans rien écrire.

## Ce que fait le script (et comment le refaire à la main)

| Étape | Rôle | Équivalent manuel |
|---|---|---|
| `emprise` | contour → `cache/territory_<slug>.geojson` | `scripts\fetch_territory.py <slug> "<req>"` |
| `sections` | arcs Fluxelo + TMJA dans l'emprise → `cache/sections_<slug>.pkl` | `scripts\build_sections.py <slug> --dataset <dossier>` |
| `preflight` | vivier ≥ `--min-rues` + sondage Panoramax réparti (≈1 section / maille ~1,5 km, sans téléchargement) | — |
| `photos` | jonctions, requêtes Panoramax, recadrage 360, juge qualité en ligne, sélection auto | `fetch_photos.py --territoire <slug> --wide --all-sections` puis `photo_quality.py` |
| `corpus` | sélection + paires étiquetées → `data/corpus_private_<slug>.json` | `select_corpus.py --territoire <slug> --train lyon_metropole` |
| `staging` | entrée registre `published:false` + build → `cache/_staging/<slug>/` + `check_dist` | `publish.py --territoire <slug> --out <dir>` |
| `promote` | staging → `dist/<slug>/`, `published:true` atomique, re-publication des autres territoires (liens croisés) | — |

## Garde-fous (abandon propre, rien n'est publié)

- **Dataset incomplet** : il manque `reseau.gpkg` / `reseau_mnt.gpkg` / `trafics*.csv`.
- **Emprise hors dataset** : < 50 arcs Fluxelo dans le contour.
- **Collision d'identifiants** : un `mnt_id` recoupe un autre territoire en cache.
- **Vivier trop pauvre** : < `--min-rues` (défaut 20) rues candidates.
- **Couverture Panoramax insuffisante** : < ~30 % des sections sondées ont un
  candidat ≤ `--dist` m — alerté **avant** tout téléchargement.
- **Photos validées insuffisantes** : < `--min-rues` rues après filtres qualité.
- **Corpus pauvre ou monotone** : < `--min-paires` (défaut 80), une seule
  étiquette, ou < 8 paires serré+surprise.
- **Régression** : une re-publication change le nombre de rues/paires d'un
  territoire existant → abandon avant promotion.
- `check_dist` doit être **VERT** sur chaque artefact avant sa promotion.

## Options utiles

```
--target N       cible de photos qualité (défaut : barème population — ≤150k:30,
                 ≤250k:40, >250k:50 ; population auto pour --epci/--insee)
--pop N          population utilisée pour le barème ci-dessus
--dist M         distance max photo↔tronçon (défaut 15)
--min-rues N     seuil de rues photo-validées (défaut 20)
--min-paires N   seuil de paires du corpus (défaut 80)
--train <slug>   territoire d'entraînement du modèle d'attente
                 (défaut : lyon_metropole puis villefranche)
--pick N         choisir le Nième candidat (--epci par nom / --zone)
--communes "c1,c2,…"  codes INSEE pour « Déjà jouable » (auto pour --epci/--insee)
--prep-of/--prep-in   prépositions (« du Grand Poitiers », « dans le Grand Poitiers »)
--etapes a,b,c   n'exécuter que certaines étapes (ex. --etapes corpus,staging,promote)
--force          régénérer un slug déjà publié
--dry-run        résoudre et afficher le plan sans écrire
```

## Reprendre après interruption

Relancer **la même commande** : sections, recherches Panoramax et photos déjà
téléchargées sont en cache — seules les étapes manquantes s'exécutent. Pour
sauter des étapes : `--etapes` (ex. `--etapes corpus,staging,promote`).

L'emprise n'est jamais régénérée silencieusement : pour la changer, supprimer
`cache\territory_<slug>.geojson` puis relancer.

## Après le succès

- `.\start.cmd` → la bascule d'accueil liste le nouveau territoire (liens
  relatifs : le nouvel artefact vit dans `dist/<slug>/`).
- Revue photo humaine optionnelle : `scripts\review_sheet.py --new` →
  `lab\contact_sheet.html` ; vetoes dans `data\photo_overrides.json`
  (`"<seckey>": "<fichier>"`), puis `--etapes staging,promote`.
- Déploiement : le contenu de `dist/` part tel quel (voir `DEPLOYMENT.md`) —
  `dist/<slug>/` est un artefact autonome.

## Faire évoluer un territoire publié — `update_photos.cmd`

Une fois le territoire en ligne, `add-city` n'est plus le bon outil (il
s'arrête sur « déjà publié »). Pour moissonner plus de photos ou en retirer,
utiliser :

```
.\update_photos.cmd <slug> [options]
```

Le `.cmd` affiche toute l'aide en en-tête. Modes :

| Option | Effet |
|---|---|
| *(défaut)* | moisson + juge qualité + republication complète (`corpus,staging,promote`) |
| `--sync` | réconcilie `photos_index.json` avec les suppressions : `.jpg` manquants dans `cache/photos/` **et** photos publiées `sNN.jpg` supprimées dans `dist/<dir>/photos/`. Si des photos ont sauté : bans + republication automatique (le jeu reste cohérent), puis rapport |
| `--export` | copie les photos candidates dans `lab/review_photos/<slug>/` + `index.html`, puis s'arrête |
| `--apply <dir>` | applique les suppressions faites dans l'export, puis chaîne complète |
| `--no-publish` | s'arrête après le juge qualité (pas de republication `dist/`) |

### Moisson ciblée sur une sous-partie

```
.\update_photos.cmd grenoble-alpes-metropole --communes "Grenoble" --target 40
```

- `--communes` accepte des **noms** et/ou des **codes INSEE** séparés par des
  virgules. Au premier usage, les contours sont récupérés via geo.api.gouv.fr
  dans `cache/communes_<slug>.geojson` (fusion idempotente ; ajout manuel :
  `scripts\build_communes.py <slug> --codes|--names|--epci ...`).
- Le filtre retient les sections dont le centroïde tombe dans le(s) polygone(s)
  communal(aux). `--target` compte alors les sections à photo qualité **dans ce
  périmètre uniquement** — les photos déjà validées comptent dans la cible,
  donc relancer ajoute seulement le manque.
- `--pop` (ou la population des communes filtrées) règle la cible automatique ;
  `--limit N` borne un test ; `--refetch` re-essaie aussi les sections déjà
  traitées en ne gardant que des candidats inédits.

### Supprimer des photos

Trois chemins, même sanction. Le plus simple : **supprimer les `.jpg` dans
`dist/<dir>/photos/`** (ce sont les photos effectivement jouées, une
vingtaine à quelques centaines selon le territoire), puis lancer `--sync`.
Le scan retablit le mapping `sNN → rue` via `data/game.js`, bannit chaque
photo disparue et **républie automatiquement** pour que le jeu reste
cohérent (photo de remplacement si la section en a d'autres, rue retirée
sinon).

1. **Dans `dist/`** (le plus simple) : supprimer les `photos/sNN.jpg`
   indésirées, puis `--sync`.
2. **Export** (pour choisir parmi les candidates) : `--export`, ouvrir
   `lab/review_photos/<slug>/index.html`, supprimer les `.jpg` refusés, puis
   `--apply lab/review_photos/<slug>`.
3. **Direct** : supprimer les `.jpg` dans `cache/photos/`, puis `--sync`.

Dans tous les cas, `photo_admin.py` retire les metas de l'index, inscrit la
photo dans `data/photo_ban.json` (par id Panoramax + URL HD) pour qu'**aucune
moisson ultérieure ne la reprenne**, et marque la revue `ok:false` —
`photo_quality.py` re-sélectionne alors une autre photo de la section si elle
existe. Pour « débannir », retirer l'entrée dans `photo_ban.json`.

À la fin de chaque run, un rapport affiche par territoire : sections du pool,
photos validées, rues corpus et paires. Le même scan est disponible pour
tous les territoires via le menu interactif (`update_photos.cmd` sans
argument → `[1]`) : il bannit les suppressions et republie automatiquement
les territoires touchés — bans et republication automatiques.

## Dépannage

- **Mauvais polygone** (Nominatim/EPCI) : les candidats sont listés →
  `--pick N` ; sinon `--geojson` avec un contour vérifié.
- **« vivier insuffisant » / « emprise quasi vide »** : le territoire est
  probablement hors de la couverture du dataset — vérifier `--data`.
- **« couverture Panoramax insuffisante »** : le territoire a peu de photos
  récentes ; retenter avec `--dist 25` ou accepter `--min-rues` plus bas.
- **Réseau capricieux** : les appels sont mis en cache (`cache/pano_search/`,
  `cache/photos/`) — relancer suffit, rien n'est retéléchargé.
