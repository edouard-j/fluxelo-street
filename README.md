# STREET — un jeu Fluxelo

> Vous connaissez la rue. Connaissez-vous son trafic ?

Serious game local autour du trafic routier réel (estimations Fluxelo, photos
Panoramax, cartes OpenStreetMap). Le joueur développe une intuition des
ordres de grandeur : deux rues à l'apparence proche peuvent porter ×10
de trafic.

## Lancer

```
.\start.cmd            # Windows — sert dist/ sur 127.0.0.1 et ouvre le jeu
```

Fallback : `.venv\Scripts\python.exe scripts\serve.py` (même chose, sans
`.cmd`), plan C : ouvrir `dist\index.html` directement (file://).

Version publique (Hugging Face Space) :
**https://edouard-fluxelo-street.static.hf.space** — c'est l'URL
directe à partager (la page `huggingface.co/spaces/...` embarque le jeu en
iframe, que Firefox Android refuse ; voir `DEPLOYMENT.md`).

## Jouer

- **Duel** (6 manches) : deux photos de rues, « quelle rue est la plus
  circulée ? ». Bouton rond **[Carte]** entre A et B : la carte commune
  s'ouvre à la demande (tracés des deux rues, contexte, direction de prise
  de vue) — une information volontaire, pas un décor. Révélation : grands
  chiffres sur les photos, verdict + contraste factuel (« 2 voies, 50 km/h
  des deux côtés. Pourtant ×6 de trafic. »). ★ « Coup de maître » sur les
  duels serrés ou piégeux.
- **Estimation** (6 manches) : une rue, 4 tranches de véhicules / jour ;
  1 point si exact, ¼ si tranche voisine.
- Fin de partie : score, titre, **une** découverte calculée sur les vraies
  stats du territoire, « Encore une partie », signature Fluxelo discrète.

Territoires publiés : **Villefranche-sur-Saône** (35 rues, 311 paires) et
**Métropole de Lyon** (`dist/lyon/`, 137 rues, 4 281 paires) — lien
« Jouer ailleurs » sur l'accueil.

## Contribuer

Le dépôt est public mais le pipeline de données Fluxelo reste privé.
Trois lanes pour contribuer sans accès aux données sources — voir
**`CONTRIBUTING.md`** :

1. **Front / mécaniques** : éditer `app/`, `sync_ui.py`, PR.
2. **Nouvelle ville** avec vos propres données de trafic (GeoJSON/CSV →
   `build_sections_generic.py` → chaîne standard → `dist/`).
3. **Photos** sur un territoire existant : `public_photos.py`
   export/fetch → propositions relues → le mainteneur applique.

Clavier : A/←/↑ = rue A · B/→/↓ = rue B · C = carte · 1-4 = estimation ·
Entrée/Espace = suite.

## Structure

| Chemin | Rôle |
|---|---|
| `app/` | front-end source (`index.html`, `style.css`, `game.js`, `comprendre.html`, `vendor/leaflet`) |
| `dist/` | artefact public autonome (données dégradées, photos recompressées, crédits) |
| `scripts/` | pipeline privé : sections → photos Panoramax → qualité → corpus → `publish.py` → `dist/` |
| `data/` | `territories.json` public ; `corpus_private_*`, revues photos = **privé** (non publié) |
| `cache/` | caches pipeline (sections, photos) |
| `lab/` | laboratoire : captures, `cdp_shot.py` (tests navigateur via CDP) |
| `tmja_rhone/` | données source Fluxelo — **lecture seule, jamais publiées** |

## Pipeline (régénérer dist/)

```
.venv\Scripts\python.exe scripts\publish.py --territoire villefranche
.venv\Scripts\python.exe scripts\publish.py --territoire lyon_metropole --out dist/lyon
.venv\Scripts\python.exe scripts\check_dist.py        # garde-fou public/privé
```

## Hooks de test (navigateur)

`?auto=1` partie auto · `&pick=a|b` répond · `&map=1` ouvre la carte ·
`?selftest=1|estim` partie complète aléatoire (résultat dans le titre) ·
`?instant=1` sans animations · `?rounds=N` override · `?enddemo[=score]&endn=N`
écran de fin synthétique · `?debug=1` métriques de layout.

## États connus / limites

- Estimation : tranche voisine = ¼ point (version curseur envisagée, non retenue).
- La sélection photo est filtrée automatiquement + vetoes humains
  (`data/photo_overrides.json`, appliqués à la publication).
- « Comprendre le trafic routier » : page secondaire existante — prochain
  incrément produit.
