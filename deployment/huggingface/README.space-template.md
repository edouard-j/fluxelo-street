# Configuration du Space Hugging Face

Space : `edouard-fluxelo/street` (`sdk: static`).

## URL canonique (à partager)

**https://edouard-fluxelo-street.static.hf.space**

Toujours partager cette URL directe, jamais `huggingface.co/spaces/...` :
la page du Space embarque le jeu en iframe, que Firefox (Android notamment)
refuse d'afficher. L'URL `*.static.hf.space` sert l'application directement,
sans interface Hugging Face.

## Front-matter YAML du `README.md` du Space

```yaml
---
title: Fluxelo Street
emoji: 🚦
colorFrom: pink
colorTo: indigo
sdk: static
pinned: false
license: cc-by-4.0
short_description: Un jeu pour se familiariser avec les niveaux de trafic
---
```

(emoji : feu tricolore ; couleurs : rose corail et bleu nuit du jeu)

## Contenu à publier

Le Space sert le contenu de `dist/` tel quel :

- `index.html`, `style.css`, `game.js`, `comprendre.html`
- `data/`, `photos/`, `vendor/`
- `lyon/` (second territoire, optionnel — le jeu détecte sa présence)

## Mini-BDD — Supabase (statistiques + suggestions)

Depuis ~mi-2026, un Space Docker/Gradio exige un plan payant (HTTP 402) ;
le jeu utilise donc **Supabase** (tier gratuit, PostgREST — aucun serveur) :

- `deployment/supabase/setup.sql` — à exécuter dans le SQL Editor du projet :
  `street_events` + `street_suggestions` (insert-only via clé anon, RLS),
  vue publique `street_stats` (totaux uniquement). Puis, dans l'ordre :
  `migration_v2.sql` (journal, signalements, compteur) et
  `migration_v3.sql` (demandes de villes : `street_city_requests`,
  RPC `street_support_city`, vue `street_city_ranking`).
- Front : constantes `SB_URL` / `SB_KEY` en tête de `app/game.js`
  (la clé anon est publique par design, RLS fait la police).
  Overrides : `?api=` / `?key=`.
- Sans configuration, tout se dégrade proprement : stats masquées,
  suggestion → presse-papier.

Repli documenté : `deployment/huggingface/api/` (Flask + Dataset HF) reste
utilisable sur tout hôte Python si Supabase ne convient plus.

Regénérer avant chaque déploiement :

```powershell
.venv\Scripts\python.exe scripts\publish.py
.venv\Scripts\python.exe scripts\publish.py --territoire lyon_metropole --out dist\lyon
.venv\Scripts\python.exe scripts\check_dist.py
.venv\Scripts\python.exe scripts\check_dist.py --dir dist\lyon
```

Puis pousser le contenu de `dist/` (pas le dossier lui-même : `index.html`
doit être à la racine du dépôt du Space).
