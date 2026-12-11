# POC REPORT — STREET

## Hypothèse

> Peut-on transformer des données de trafic Fluxelo en une expérience
> locale, ludique, pédagogique et ponctuellement surprenante, permettant
> de développer une intuition des ordres de grandeur du trafic ?

## Verdict

**Oui.** Le Duel est réellement amusant (retour PM : « on tient un jeu »).
La version actuelle est une partie de 6 duels « quelle rue est la plus
circulée ? » sur des rues réelles, photos Panoramax, carte consultable à la
demande, révélation en grands chiffres + contraste factuel, écran final
éditorial. Un second mode, Estimation (4 tranches), enseigne les ordres de
grandeur. Le tout tourne en statique sur deux territoires
(Villefranche-sur-Saône, Métropole de Lyon).

## Ce qui a été construit

- **Chaîne de données** : GeoPackage Fluxelo (TMJA 2 sens) → sections
  nommées (OSM) → photos Panoramax (recadrages 360°, filtre qualité
  automatique : carrefour, plongée, ciel, végétation, véhicule de relevé)
  → corpus → paires étiquetées par un modèle de contraste (ridge sur
  indices morphologiques) → artefact public `dist/`.
- **Duel** : photo A + photo B, carte commune à la demande (geste volontaire
  Carte↔Photos), progression 6 manches (entrée accessible → cœur mélangé →
  final serré/piégeux), « pourquoi » strictement factuels, ★ coup de maître.
- **Estimation** : une rue, 4 tranches, 1 point / ¼ voisine.
- **Écran final éditorial** : performance → une découverte calculée (km à
  fort trafic, médiane, record de la partie, pièges déjoués…) → rejouer →
  Fluxelo discret. Anti-répétition localStorage.
- **Garde-fou public/privé** : `check_dist.py` (extensions, secrets, TMJA
  exacts, ids internes, chemins privés).

## Ce que montre le POC

- La **carte comme information optionnelle** fonctionne : photo dominante,
  carte consultable — bon pour mobile, bon pour le jeu (le raisonnement
  reste le cœur).
- Le **contraste factuel** enseigne sans leçon : « 2 voies, 50 km/h des deux
  côtés. Pourtant ×6 » fait le point pédagogique (morphologie ≠ trafic)
  sans affirmation causale non démontrée.
- La **généralisation** est validée : le même pipeline produit Lyon
  (137 rues / 4 281 paires) sans code spécifique.
- Les limites : vivier photo contraint par la couverture Panoramax récente ;
  les labels « surprise » sont des instruments de sélection, pas une mesure
  d'expérience humaine ; les paires ne sont pas encore filtrées par
  proximité géographique (« rues proches » = prochain axe prometteur).

## Suites naturelles (non faites aujourd'hui)

1. Duels de rues proches (< ~1 km) — confrontations plus tangibles.
2. Page « Comprendre le trafic routier » comme incrément pédagogique lié.
3. Enrichissement corpus Lyon (couverture photo, sélection de paires).
4. Estimation v2 (curseur logarithmique) si le mode prouve son intérêt.
