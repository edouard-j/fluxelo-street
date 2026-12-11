# Déploiement — artefact statique `dist/`

`dist/` est un artefact **autonome** : HTML + CSS + JS + Leaflet vendorisé +
photos JPEG + `data/game.js` (données publiques dégradées : valeurs arrondies,
ids séquentiels, aucun identifiant interne).

## Ce qu'il faut servir

Tout le contenu de `dist/` tel quel, à la racine du site ou d'un sous-chemin.
Aucun backend, aucune variable d'environnement.

- `index.html`, `style.css`, `game.js`, `comprendre.html`
- `vendor/leaflet/*`
- `photos/*.jpg`, `data/game.js`
- sous-artefacts par territoire : `lyon/` (Métropole de Lyon), `besancon/`
  (Grand Besançon), etc. — le lien « Jouer ailleurs » n'apparaît que
  si le sous-dossier est présent.

⚠️ HF static ne résout PAS `dir/` vers `dir/index.html` (seul `/` est
servi ; un chemin dossier inconnu redirige vers `huggingface.co/<dir>`,
ce qui casse la nav en iframe). Les liens inter-territoires ciblent
donc explicitement `dir/index.html` — fonctionne sur HF et en local.

## Tuiles et connexion

Les cartes à la demande utilisent des tuiles distantes (OSM, Esri) — le jeu
fonctionne sans carte si le réseau les bloque, mais les tuiles enrichissent
l'expérience. Photos et données : locales.

## Hébergement compatible

Tout hébergement statique : GitHub Pages, Hugging Face Space « static »
(`index.html` à la racine), S3+CDN, simple `python -m http.server`
sur `127.0.0.1`.

### Hugging Face Space — URL canonique

Space : `edouard-fluxelo/street`. URL publique à partager :

**https://edouard-fluxelo-street.static.hf.space**

Ne pas partager `huggingface.co/spaces/edouard-jourdan/fluxelo-street` :
cette page embarque le jeu en iframe (refusée par Firefox Android) et
ajoute le chrome Hugging Face. L'URL `*.static.hf.space` arrive
directement sur l'application. Configuration du Space : voir
`deployment/huggingface/README.space-template.md`.

Vérifier après publication :

```
.venv\Scripts\python.exe scripts\check_dist.py [--dir dist/lyon]
```

Le script contrôle : extensions autorisées, taille, absence de secrets /
chemins privés / TMJA exacts / ids internes, paires cohérentes.

## Ne pas publier

`tmja_rhone/`, `data/corpus_private_*`, `data/photo_review.json`,
`data/photo_overrides.json`, `data/photo_ban.json`, `cache/`, `lab/`,
`.venv/`, `.devin/` — sources et diagnostics privés. `check_dist.py`
échoue si un élément privé se glisse dans l'artefact, et
`scripts/check_public.py` audite l'ensemble des fichiers suivis par Git
avant tout push vers un repo public.

## Export d'un snapshot public (repo sans historique)

Le repo public ne partage **pas** l'historique du dépôt de travail
(l'historique contient d'anciens fichiers privés). Pour publier une
version propre :

```
:: 1. depuis la branche de dev, arbre sanitisé (check_public.py OK)
.venv\Scripts\python.exe scripts\check_public.py

:: 2. créer le commit snapshot sans historique
git checkout --orphan public-snapshot
git add -A
git commit -m "STREET — snapshot public"

:: 3. pousser vers le repo public (une seule fois pour créer le remote)
git remote add public <url-du-nouveau-repo>
git push public public-snapshot:main

:: 4. revenir à la branche de dev
git checkout main
```

**Refresh** (nouvelle version publique) : refaire les étapes 2-3 puis
`git push public public-snapshot:main --force` — le repo public n'a
qu'un commit, l'écraser est le fonctionnement normal. Alternative :
merge de `main` dans `public-snapshot` si vous préférez conserver les
versions.

> Les contributeurs externes ne peuvent pas régénérer `dist/` (données
> privées requises) : leurs PR apportent `app/`, des propositions de
> photos (`proposals/`) ou un `dist/<slug>/` produit via
> `build_sections_generic.py`. Le mainteneur promeut. Voir
> `CONTRIBUTING.md`.

CI possible (cible GitHub) : un workflow lançant
`check_public.py` + `check_dist.py` sur chaque PR.

## Supabase (mini-BDD optionnelle)

Le jeu fonctionne sans ; la base ajoute compteur de parties, stats d'accueil,
suggestions et signalements photo.

- `deployment/supabase/setup.sql` — tables + vue `street_stats` (v1, rejouable).
- `deployment/supabase/migration_v2.sql` — compteur métier via RPC
  `street_end_game`, journal `street_game_events`, `street_photo_reports`,
  suggestions structurées (+`status` interne), lectures brutes révoquées.

À exécuter en entier dans le SQL Editor du projet. La clé `sb_publishable_…`
embarquée dans `app/game.js` est publique par design : RLS + grants la
limitent à l'insertion (et aux seules colonnes clientes pour les suggestions).
Ne jamais mettre de clé `service_role`/`sb_secret_…` dans le code ou `dist/`.
