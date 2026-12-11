# PLAN — POC TMJA « STREET » : du dépôt à PM TEST READY

Rédigé en mode DISCOVERY : aucun produit n'a été développé. Tous les chiffres ont été **mesurés le 2026-11-20 sur les vrais fichiers et les vraies API** ; les sondes sont rejouables dans `experiments/discovery/` (lecture seule sur `tmja_rhone/`, SHA-256 des 4 fichiers identiques avant/après). `AGENTS.md` reste le contrat.

## Verdict

**GO.** La chaîne *tronçon Fluxelo → TMJA 2 sens → nom → photo Panoramax < 3 ans → carte → question* a été exécutée pour de vrai sur Villefranche. Seuls maillons non vérifiés : l'historique OSM (Overpass instable) et Avatar (accès par compte) — ni l'un ni l'autre sur le chemin critique.

Six constats qui changent le plan, par ordre d'impact :

1. **~90-98 % des photos Panoramax proches sont des 360°** (Villefranche 98 %, Métropole 89 %). Seules 12-15 % des sections ont une photo plate bien orientée. → **recadrer les 360° en vue perspective** (validé visuellement avec 2 producteurs : IGN, « caboulot »). Sans cela, pas assez de situations.
2. **Un duel tiré au hasard est trivial.** 76-77 % des paires ont un ratio ≥ 1,6 ; un bot qui ne connaît que la classe de la voie (`frc`) gagne 89-98 % à ratio 5-10 et ≥ 97 % à ratio ≥ 10. La valeur du jeu est dans la **construction des paires** (ratio borné + part de contre-intuitif), pas dans le tirage.
3. **Jointure GPKG par clé arithmétique (fournie par le PM, vérifiée)** : `reseau` = POINTS (milieux de tronçons) portant `count_id` ; `reseau_mnt` = LIGNES sans `count_id` mais avec `id` ⇒ `count_id = id − 12 500 000 000 000 + 123 456 789`. Couvre 100 % des points et concorde à 100 % (0 écart) avec une jointure géométrique indépendante (milieu de ligne) sur 112 219 arcs.
4. **Le bas de la distribution est inexploitable** (médiane 86 véh/j, 204 k lignes à 50) et **les arcs sont très courts** (médiane ≈ 35-40 m sur les voies fréquentées) → filtres de départ : longueur ≥ 100 m, TMJA ≥ 500.
5. **`.\start.ps1` est bloqué sur cette machine** : politique d'exécution effective `Restricted` (testé : « l'exécution de scripts est désactivée »). **Aucun contournement** (ni `Set-ExecutionPolicy`, ni `-ExecutionPolicy Bypass`) : lancement officiel sur ce poste = `.venv\Scripts\python.exe scripts\serve.py` (fallback testé : écoute **127.0.0.1 uniquement**, port libre automatique, MIME corrects, pas de listing). `start.ps1` reste fourni pour les postes qui l'autorisent.
6. **Pas de Python dans le PATH** (ni Node, ni GDAL) mais `uv` est installé → `.venv` (CPython 3.12.16) est déjà créé dans le dépôt : toujours appeler `.venv\Scripts\python.exe`. `dist/` reste un site 100 % statique (aucun runtime pour l'héberger ; il s'ouvre aussi en `file://`).

**Territoire : Villefranche d'abord.** Lyon = même code, autre config, après PM TEST READY (voir § Territoires).

---

## Données réellement observées

### Fichiers (`tmja_rhone/`)

| Fichier | Contenu réel | Clé / piège |
|---|---|---|
| `reseau.gpkg` (couche `reseau`) | 718 595 **POINTS** EPSG:2154. `count_id` (unique), `routename` (nom de rue ; null 30 % global, ~5 % sur les tronçons ≥ 1 000 v/j), `fow`, `sens` (1/2 = sens unique, vide = double sens), `azimut_s1/s2`, `length_seg` (m), `part_res` (15/30/50/100, sens inconnu, ignoré), `emprise` (toujours vide) | Chaque point est le **milieu exact (position 0,5000)** d'une ligne de `reseau_mnt` ; `length_seg` = longueur de la ligne ±1 m |
| `reseau_mnt.gpkg` (couche `reseau_mnt`) | 719 976 **LIGNES** : `id` (float64, 14 chiffres, ≠ `reseau.id`), `frc` 0-8, `net2class`, `ft/tf_speed`, `ft/tf_lanes`, `ft/tf_capa` | **Pas de `count_id`** : clé `id − 12 500 000 000 000 + 123 456 789` (ids de 12 500 005 762 562 à 12 500 024 247 511). Doublons : 605 lignes en trop (605 `id` en double ; 3/3 à géométrie identique à Villefranche) → `drop_duplicates("id")`. 776 lignes sans point `reseau` (0,11 %) |
| `trafics_…csv` | 526 561 lignes : `count_id` (unique), `dep`, `s1_tmja`, `s2_tmja`, `s12_tmja`, `2s_tmja`, `emprise` | 100 % des `count_id` sont dans `reseau` ; 192 034 points de `reseau` (27 %) n'ont **pas** de TMJA |
| `emprises.gpkg` | 3 polygones : départements Ain (01), Loire (42), Rhône (69) | Pas de polygone commune/Métropole → Nominatim : OSM relation **74082** (Villefranche), **4850450** (Métropole) |

**Jointure validée** : `count_id = reseau_mnt.id.astype("int64") − 12_500_000_000_000 + 123_456_789`. Nombre de zéros vérifié : 14 chiffres (« 125 » + 11 zéros) ; **un zéro de plus ou de moins, un offset omis ou un signe inversé → 0 % de match**. Après `drop_duplicates("id")` : 719 371 lignes uniques → **718 595 clés présentes dans `reseau` (100 % des points couverts)**, 776 lignes orphelines, 526 561 clés présentes dans le CSV (= tout le CSV). L'écart 719 976 − 718 595 = 1 381 s'explique entièrement : 605 doublons + 776 orphelines. **Recoupement** : sur les 3 222 arcs de Villefranche et 108 997 de la Métropole, la clé donne exactement la même paire (point, ligne) que la jointure géométrique indépendante (clé du milieu de ligne, position 0,5000 ; 3 508/3 508 et 140 681/140 681 points) : 0 écart. → utiliser la clé du PM dans `build_sections.py` ; garder « point = milieu de ligne » comme assertion de test, pas comme méthode. Pas de `sjoin_nearest`.

### Règle TMJA 2 sens (décision PM, vérifiée)

```
tmja_2sens = max(s12_tmja, 2s_tmja)
```

* Identique à « `2s_tmja` si > 0 sinon `s12_tmja` » sur **les 526 561 lignes** (`2s_tmja` n'est jamais dans ]0 ; `s12`[). `max()` choisit `2s` sur 39 141 lignes (7,4 %).
* `2s_tmja > 0` uniquement sur `fow` 1 (100 %) et 2 (99,3 %) = autoroutes / chaussées séparées, où `s12` ne compte qu'une chaussée. Contrôle sur 10 618 paires de chaussées opposées (Métropole) : `2s` identique des deux côtés et = `s12_A + s12_B` (médiane 1,0000 ; 90 % à ±5 %).
* `s12 = s1 + s2` (±1) sur 100 % des lignes.
* **Garde-fou d'éligibilité** (pas une autre règle) : écarter les tronçons où `2s/s12 ∉ [1,6 ; 2,6]` quand `2s > 0` (ronds-points, places, bretelles : valeur ambiguë ; 86 cas en Métropole, 0 à Villefranche).
* Distribution (CSV complet) : p50 = 86 · p75 = 1 216 · p90 = 4 609 · p99 = 21 713 · max `s12` 74 710 · max `2s` 148 555. Valeurs plancher 25/50 et valeurs de classe répétées (64, 77, 95, 112…) : **sous ~500, deux rues différentes ont le même chiffre**.
* Ce sont des valeurs **modélisées** (« comptages virtuels » Fluxelo ; fichier `emt2307`, millésime probable 2023, non vérifié) → libellé UI **« TMJA estimé »**. Toutes les photos autorisées (≥ 2023-11-20) postdatent le modèle : la fenêtre pertinente du futur `change_risk_score` est « depuis le millésime », pas « 3 ans ».

### Territoires (mesuré)

| | Villefranche | Métropole de Lyon |
|---|---|---|
| Polygone | OSM rel. 74082 · 9,4 km² | OSM rel. 4850450 · 537,6 km² |
| Arcs avec TMJA | 3 222 | 108 997 |
| **Vivier strict**¹ | **112 sections / 61 rues** | 4 828 / 1 797 |
| Vivier large² | 221 / 91 | 8 459 / 2 592 |
| TMJA médiane · p90 · max | 2 460 · 14 381 · ≈ 18 000 | 3 246 · 15 046 · 148 425 |
| ≥ 1 photo < 3 ans à ≤ 20 m (n = 40) | 82 % | 72 % |
| … dont photo **plate** alignée ≤ 30° | 12 % | 15 % |
| Dates des photos proches | 100 % 2024-2026 (504 photos) | 2024-2026 (relevé partiel) |

¹ strict : `fow` 2-3, `frc` ≥ 1 (hors autoroutes), nom présent et ≠ code de route (`^[A-Z]{1,2}\d+[a-z]?(\s|$)` : `D92`, `N346` = 4,6 % de la Métropole, 0 à Villefranche), longueur ≥ 100 m, TMJA ≥ 500, garde-fou `2s/s12`. ² large : ≥ 80 m et ≥ 300. n = 40 par territoire → ±12-15 points d'incertitude.
Sens uniques « jumeaux » (même nom, sens opposé, ≤ 60 m) dans le vivier strict : 0/22 à Villefranche, 21/1 406 en Métropole → les **exclure**, pas de fusion.

### Photos Panoramax (testé)

* `GET https://api.panoramax.xyz/api/search?bbox=…&datetime=<aujourd'hui−3 ans>T00:00:00Z/..&limit=200` (pagination `links[rel=next]`) ; `place_position=lon,lat&place_distance=1-30` marche aussi. ~0,1 s/appel, sans clé.
* Item STAC : `assets.hd|sd|thumb` (HD sur l'instance d'origine : 2,7-5,7 Mo, 5760×2880 ou 7680×3840, ~0,5 s), `properties.datetime`, `view:azimuth`, `pers:interior_orientation.field_of_view` (**360 ⇒ équirectangulaire**), `license`, `geovisio:producer`.
* **Licences hétérogènes** (CC-BY-SA-4.0, etalab-2.0 vus) → stocker licence + producteur + date + lien **par photo** et les afficher.
* **Recadrage 360 → perspective validé** : `panolib.persp()` (numpy + scipy + Pillow), 0,2 s, JPEG 1600×900 ≈ 200 Ko. `yaw = cap du tronçon − view:azimuth` (convention confirmée chez IGN **et** « caboulot »). Réglages : `hfov = 90°`, `pitch = +8°` (cache le capot/gyrophare du véhicule IGN).
* Villefranche (504 photos 360° à ≤ 15 m) : 74 % d'un seul contributeur (« caboulot », GoPro Max) ; le reste : IGN (10 %), « Lejun » (14 %), autres.
* ⚠ **Les métadonnées d'inclinaison ne garantissent rien** : 1 des 3 photos testées donnait surtout du ciel (`cache/crop_test2_0_fwd.jpg`) alors que `pers:pitch/roll = 0.0` (probablement une valeur par défaut : aucune mesure `panoflat` dans `semantics`, contrairement à une photo « Lejun » qui porte 2,5° / 0,4°). → **revue visuelle obligatoire** (planche contact). Bons exemples : `cache/crop_test2_1_fwd.jpg` (Rue Condorcet), `cache/crop_test_fwd.jpg` (Bd Burdeau, IGN, avant `pitch +8`).

### OSM, Avatar, assets

* **OSM / Overpass** : requête commune entière (`out tags geom`, 4 989 voies, 3 Mo) OK en 32 s, puis **502/504/timeouts sur 3 instances** (requêtes `[date:…]` et `out meta`). Instable → cache agressif, retries espacés. Appariement géométrique : 127/127 sections à ≤ 15 m ; nom OSM = `routename` pour 91 % (le reste = variantes d'écriture) ; `maxspeed` 95 %, `lanes` 69 %, `oneway` 44 % ; `highway` ≈ `frc` (aucune information de classe nouvelle). ⚠ le plus proche voisin tombe parfois sur un `footway` : ne matcher que des voies carrossables. **OSM n'est pas nécessaire à PM TEST READY** (nom, classe, voies, vitesse viennent du GPKG).
* **Avatar** = plateforme Cerema de comptages **mesurés** (API sur compte « Orion » ; données ouvertes par territoire). Ni URL ni identifiants dans le dépôt, création de compte interdite → **non explorée**. Utile *après* comme contrôle de crédibilité (quelques stations proches de sections jouables). Non bloquant.
* **Assets Fluxelo : aucun dans le dépôt** (vérifié : `.gitignore`, `.gitlab-ci.yml`, `AGENTS.md`, `README.md` gabarit GitLab, `tmja_rhone/`). Le fichier de `fluxelo_studio` affiché dans l'IDE est hors dépôt : **non ouvert** (AGENTS §12). Direction de repli : fond bleu nuit, blanc cassé, **un** accent corail, polices système, très gros chiffres. Si le PM veut l'identité réelle : déposer logo SVG + palette dans `assets/fluxelo/` (non bloquant).

### Pièges rencontrés (et parade)

| Piège | Parade |
|---|---|
| Venv : `Activate.ps1` bloqué | Appeler `.venv\Scripts\python.exe` directement |
| Windows PowerShell 5.1 uniquement (pas de `&&`, `??`) ; `2>&1` sur un exécutable natif → faux `NativeCommandError` | Syntaxe 5.1 ; ignorer ce bruit ou rediriger dans le script ; `sys.stdout.reconfigure(encoding="utf-8")` |
| `reseau_mnt.id` en float64 (14 chiffres) | Convertir en int64 (< 2^53, exact) **avant** l'arithmétique de la clé |
| `azimut_s1` ≠ cap local pour ~16 % des arcs ; `ft/tf_lanes` pas toujours cohérents avec `s1/s2` | Recalculer le cap depuis la géométrie ; ne pas afficher « n voies » sans prudence |
| Arcs de ~35-40 m | `len ≥ 100 m` ; la carte doit surligner le tronçon et zoomer |
| Noms-codes (`D92`, `N346`) | Exclus par regex |
| Libellés `frc` | Échelle type TomTom/HERE supposée (0 autoroute … 7 desserte) **non vérifiée** : n'afficher que des faits (voies, vitesse) |
| HD de 3-6 Mo × N | Ne garder que les recadrages (≈ 200 Ko) et le JSON brut des API |

---

## Premier vertical slice

Déjà exécuté en sondes ; SWE2 le **promeut en code** (copier, pas réécrire) :

1. `07_build_sections.py` (à porter vers la clé PM) : points ⨝ CSV (`count_id`) ⨝ lignes (`id − 12_500_000_000_000 + 123_456_789`) → 1 ligne par arc avec `tmja2 = max(s12, 2s)`, géométrie, cap local, lon/lat.
2. Vivier strict (filtres ci-dessus).
3. `panolib.search_line()` → candidats ≤ 12-15 m → HD → `persp()` → JPEG.
4. JSON de situation + page Leaflet (tuiles CARTO `dark_all`/`dark_nolabels`, testées : HTTP 200) avec la ligne surlignée.

Situations réelles vérifiées : **Rue Condorcet** (4 067 véh/j ; photo « caboulot » 2025-04-12, CC-BY-SA-4.0, crop net — la référence de qualité) ; **Boulevard Burdeau** (≈ 12 400 véh/j ; photo IGN 2025-11-17, etalab-2.0).

---

## Game design à essayer (2 mécaniques, ordre recommandé)

1. **Duel** — « Laquelle est la plus circulée ? » 8 manches. Deux cartes (photo dominante + nom + mini-carte). Révélation : TMJA arrondis très gros, barres proportionnelles, **ratio « ×2,7 »** (le « Rapport » est la révélation du duel, pas un mode), une phrase factuelle (voies, vitesse). CTA « Manche suivante ».
2. **Estimation** — même UI, un curseur **log** (≈ 300 → 150 000). Score sur `|log10(erreur)|` : ≤ 0,15 « dans le mille » (×1,4) · ≤ 0,30 « bien » (×2) · ≤ 0,50 « correct » (×3). Repère mesuré : le bot « contexte » est à ×2 près dans 70-71 % des cas (« classe seule » : 62-67 %) → ×2 est un seuil « bon joueur » naturel.
3. *(Après retour PM)* **Intrus** (3 rues dont 1 aberrante — réutilise l'étiquette `surprise`) ; Classement ensuite. Pas avant.

Paramètres à tester vite (tous dans un `config.yml`) : `RATIO_MIN`/`RATIO_MAX` (départ 1,6 / 10), mix par partie (départ 4 confirmé / 2 serré / 2 surprise), nombre de manches (8 duel / 6 estimation), seuils de score. Méthode : regénérer le corpus, relancer les bots (§ suivant), lire la précision par étiquette.

---

## Génération des situations

**Minimum viable (avant PM TEST READY)** — tout est déjà prototypé dans `13_mini_sim.py` :

1. **Vivier strict** → **porte photo** (≥ 1 candidat ≤ 12-15 m, < 3 ans ; plat : `|az − cap| mod 180 ≤ 30°`, sinon 360 recadré ; luminosité moyenne du crop ∈ [60, 200] ; max 3 candidats/section) → **revue humaine** sur planche contact (`lab/contact_sheet.html`, hors `dist/`) → `data/photo_review.json` (OK/KO). Rendement après revue : *hypothèse* 50-60 % de 112 ≈ 55-65 sections (à mesurer ; cible ≥ 40).
2. **Modèle d'attente `ŷ`** (log10 TMJA) : ridge sur `frc` (one-hot), `fow`, nb de voies, vitesse, log longueur, type de nom (Rue/Avenue/Boulevard/Route/Chemin/Impasse…). Entraîné sur la Métropole (4 828 sections), évalué hors échantillon sur Villefranche : **R² 0,68, erreur absolue moyenne ≈ 0,22 dex (≈ ×1,6)** (classe seule : R² 0,64). Ce sont des indices **visibles du joueur** (pas la cible) → pas de circularité ; le résidu `y − ŷ` = « écart à l'intuition ».
3. **Étiquettes de paires** : `confirmé` (ratio 1,6-10, `ŷ` désigne le bon gagnant avec écart ≥ 0,25 dex) · `serré` (ratio 1,6-2,5 et |Δŷ| < 0,15 dex) · `surprise` (ratio ≥ 1,6 et `ŷ` désigne le mauvais gagnant). 13-15 % des paires aléatoires de ratio ≥ 1,6 sont des `surprise` → ≈ 600 paires à Villefranche : largement assez.
4. **Partie** : 8 manches ≈ 4 confirmé / 2 serré / 2 surprise ; la 1re = confirmé ; jamais deux `surprise` d'affilée ; interdits : même rue, tronçons adjacents, rue déjà vue.

**Précision d'un bot « classe seule » par bande de ratio (paires aléatoires, mesuré)** :

| ratio | < 1,3 | 1,3-1,6 | 1,6-2 | 2-3 | 3-5 | 5-10 | ≥ 10 |
|---|---|---|---|---|---|---|---|
| Villefranche | 0,57 | 0,55 | 0,64 | 0,79 | 0,89 | 0,98 | 1,00 |
| Métropole | 0,53 | 0,59 | 0,64 | 0,71 | 0,80 | 0,89 | 0,97 |

→ zone intéressante = ratio 1,6-5 ; au-delà c'est une évidence, en deçà un tirage à pile ou face (un arrondi à 2 chiffres change le gagnant dans ≤ 5 % des paires de ratio < 1,3, 0 % au-dessus).

**Simulation minimale avant PM TEST READY** (≈ 40 lignes, pas quatre bots) : `hasard`, `hiérarchie` (moyenne par `frc`), `contexte` (le ridge). À lancer sur **le jeu de questions généré**, pas sur des paires aléatoires. Alertes : `hiérarchie` > 85 % au global ⇒ trop facile ; `contexte` ≈ hasard sur `serré` ⇒ normal (le pari « un humain voit autre chose » est précisément ce que le PM teste) ; tout résidu |rés| > 0,8 dex ⇒ **à regarder à la main** (les plus gros résidus concentrent les artefacts : ex. « Chemin de Brigneux » à 88 943 véh/j en Métropole).

**Plus tard (après le 1er test humain)** : features réseau (degré aux extrémités, continuité d'axe), `lanes/maxspeed` OSM, calibrage sur les réponses du PM, `change_risk_score` (piste bon marché : `out meta` → `version`/`timestamp` par voie, à tenter quand Overpass répond), fusion d'arcs, libellés « entre X et Y » (noms des arcs voisins, déjà dans le GPKG).

---

## Architecture recommandée

```
tmja_rhone/ (privé, lecture seule) ─┐
                                     ▼
scripts/ (Python .venv, PRIVÉ)       cache/ (git-ignoré)
  build_sections.py   GPKG+CSV → sections_<territoire>.pkl
  select_corpus.py    vivier → modèle d'attente → paires/étiquettes → corpus_private.json
  fetch_photos.py     Panoramax → recadrage → photos/*.jpg + crédits (JSON brut en cache)
  review_sheet.py     → lab/contact_sheet.html (candidats, rejets, résidus ; HORS dist/)
  publish.py          corpus_private → dégradation TMJA → dist/   (liste blanche)
  check_dist.py       échoue (code ≠ 0) s'il détecte une fuite
app/                  front statique : index.html, game.js, style.css (JS/CSS vanille, Leaflet vendorisé)
dist/                 PUBLIC : index.html, assets, vendor/leaflet, photos/NNN.jpg, data/game.js, crédits
scripts/serve.py      OFFICIEL : sert dist/ sur 127.0.0.1 uniquement (port libre dans 8765-8785), ouvre le navigateur
start.cmd             raccourci pur cmd : .venv\Scripts\python.exe scripts\serve.py (aucun PowerShell)
start.ps1             confort pour les postes qui autorisent les scripts : appelle le même serve.py
```

* **Données du jeu en `data/game.js`** (`window.STREET_GAME = {…}`), pas de `fetch` : `dist/` marche en `file://`, via `scripts/serve.py`, et tel quel en Static Space (`sdk: static`) ou Cloudflare Pages.
* **`scripts/serve.py`** (base : `experiments/discovery/22_serve_probe.py`, **testé ici**) : `ThreadingHTTPServer` lié à `127.0.0.1` **en dur**. ⚠ `python -m http.server` seul écoute sur **toutes les interfaces** par défaut (doc officielle) : exposé au LAN et sujet au pare-feu, donc interdit (AGENTS §2) ; si on l'utilise quand même, `--bind 127.0.0.1` obligatoire. `allow_reuse_address = False` : sous Windows, `SO_REUSEADDR` laisserait deux processus partager un port (deux instances successives ont bien pris 8765 puis 8766). MIME explicites (`.js` → `text/javascript`), pas de listing de dossier (404), `../` et `%2e%2e` bloqués (404), `Cache-Control: no-store`, `--no-browser`, message clair si `dist/index.html` manque. Port occupé ⇒ port suivant ; **jamais** d'arrêt d'un processus tiers.
* **`start.ps1`** = fine enveloppe : cherche `.venv\Scripts\python.exe` puis lance `scripts\serve.py`. **Plan C sans Python** : `12_ps_static_server_probe.ps1` (HttpListener PS 5.1, testé, 127.0.0.1 sans admin ; seulement sur un poste qui autorise les scripts) ou double-clic sur `dist/index.html` (`file://`).
* **Fond de carte** : Leaflet + CARTO raster (Internet requis, OK aujourd'hui). Si KO le jour J : fond uni + ligne surlignée (le jeu reste jouable). Cartes PNG statiques = après PM TEST READY.

### Sécurité de `dist/` (comment la garantir)

1. **Construction par liste blanche** : `publish.py` n'écrit que `index.html`, `assets/`, `vendor/`, `photos/NNN.jpg`, `data/game.js` ; il ne copie jamais un dossier entier.
2. **Une seule fonction `publish_tmja(v)`** = arrondi à **2 chiffres significatifs** (12 378 → 12 000 ; 4 067 → 4 100). Mesuré : déformation ≤ 4,8 % sur tout le vivier, et le gagnant ne change que dans ≤ 5 % des paires de ratio < 1,3 (0 % au-dessus). Le « millier » déformerait de > 10 % 46 % du vivier de Villefranche (39 % en Métropole ; jusqu'à 86 %) car 64-70 % des valeurs sont < 5 000. Jamais publiés : `count_id`, `mnt_id`, `frc`, scores, résidus, TMJA exact. Géométries : seulement les tronçons retenus, simplifiés ≈ 1 m, 5 décimales.
3. **`check_dist.py`** : extensions interdites (`.gpkg .sqlite .db .csv .pkl .parquet .zip .env`) ; tailles (fichier de données > 500 Ko, total > 30 Mo) ; secrets (`api[_-]?key|token|secret|Bearer |glpat-|ghp_|AKIA|password`) ; chemins privés (`tmja_rhone`, `cache/`, `C:\Users`) ; **fuite de valeurs** : recharger CSV + corpus privé ⇒ aucun TMJA exact d'une section retenue (≠ valeur publiée), aucun entier à 9 chiffres égal à un `count_id` du CSV ni à 14 chiffres égal à un `id` de `reseau_mnt` (préfixe 125000…), nombre de sections de `dist/` = nombre du corpus, toutes les coordonnées dans la bbox des sections retenues.
4. **Test d'autonomie** : copier `dist/` ailleurs dans le dépôt, le servir, jouer une partie complète.
5. **Crédits photo** (`producteur`, licence, date, lien Panoramax) dans les données et visibles dans l'UI : un recadrage est une adaptation (CC-BY-SA) ; la décision de publication reste au PM.

---

## PM TEST READY — définition concrète

* Commande officielle sur ce poste : `.venv\Scripts\python.exe scripts\serve.py` (raccourci : `.\start.cmd` ; `.\start.ps1` sur un poste qui autorise les scripts) → navigateur sur `http://127.0.0.1:8765/` (ou le port libre suivant), **sans autre manipulation**.
* Territoire Villefranche ; **≥ 40 sections validées à l'œil** (photo recadrée + nom + carte surlignée) ; vraies données TMJA 2 sens (`max(s12, 2s)`), affichées arrondies à 2 chiffres, libellées « estimé ».
* **Duel complet** (8 manches, mix d'étiquettes, révélation 400-700 ms : gros chiffres, barres, ratio, phrase factuelle, score final, « Encore une »). **Estimation** si le temps le permet.
* `dist/` généré, `check_dist.py` vert, partie jouée depuis une copie de `dist/`.
* `PROGRESS.md` : `PM TEST READY`, commande, ce qui est jouable, et **3 questions** : (1) ratios et part de surprise : trop facile / trop dur ? (2) photo + nom + carte suffisent-ils à raisonner — la carte aide-t-elle ou donne-t-elle la réponse ? (3) la révélation donne-t-elle envie de rejouer, et les surprises paraissent-elles des découvertes ou des erreurs du modèle ?

---

## Séquence d'implémentation (4 h utiles)

| # | Timebox | Résultat observable | Si retard |
|---|---|---|---|
| 0 | 0:00-0:20 | `PROGRESS.md` créé ; squelette `scripts/ app/ lab/ data/` ; `build_sections.py` produit les 3 222 arcs de Villefranche ; `scripts/serve.py` + `start.cmd` servent une page de test | — |
| 1 | 0:20-0:55 | **Une rue complète** (Rue Condorcet) dans `dist/` : photo, nom, carte, TMJA caché puis révélé | — |
| 2 | 0:55-1:50 | **Corpus** : vivier strict → photos (top-1/section, HD jeté après recadrage) → planche contact → revue → ≥ 40 sections OK | viser 25 ; élargir au vivier large (221) et à 20 m |
| 3 | 1:50-2:50 | **Duel jouable** de bout en bout depuis `dist/` (étiquettes, révélation, score) | UI brute |
| 4 | 2:50-3:25 | **Estimation** (curseur log) ; bots sur le jeu généré ; ajuster le mix | **supprimer en premier** |
| 5 | 3:25-3:55 | `check_dist.py` vert ; partie complète depuis une copie de `dist/` ; `PROGRESS.md` → `PM TEST READY` | — |

Marge 5 min. Ordre de coupe (AGENTS §17) : bots → Estimation → taille du corpus (≥ 25) → jamais : vraies données, photo + carte + nom, une mécanique complète, révélation, lancement.

---

## Ce qu'il NE faut PAS faire avant PM TEST READY

* Lyon (corpus, photos) · OSM/Overpass (enrichissement, historique, `change_risk_score`) · Avatar.
* Plus de 3 bots, bot réseau, ML au-delà du ridge, centaines de parties simulées.
* Fusion d'arcs en « rues », libellés « entre X et Y », features topologiques.
* Modes Classement / Intrus / Rapport ; visionneuse 360 interactive (on recadre) ; tuiles hors-ligne.
* Polish (animations hors révélation), sons, accueil décoratif, nom/slogan définitifs.
* `DEPLOYMENT.md`, dossier Hugging Face, `POC_REPORT.md` (seul `check_dist.py` est requis avant).
* Creuser la sémantique de `part_res`, `sens`, `azimut_*`, `net2class`, `capa`.
* Toucher à la politique d'exécution (y compris `-ExecutionPolicy Bypass`), au pare-feu, au proxy ou à tout réglage système ; lancer `python -m http.server` sans `--bind 127.0.0.1`.

## Risques et plans B

| Risque | Plan B |
|---|---|
| `.\start.ps1` bloqué (**avéré**) | `scripts/serve.py` via le Python du venv (testé) ; `start.cmd` ; à défaut `file://`. Jamais de modification ni de contournement de la politique d'exécution |
| Crops inexploitables (ciel, véhicule, nuit, flou) | 3 candidats/section + planche contact + filtre luminosité ; < 25 validées ⇒ vivier large + 20 m, puis ajouter Lyon (échantillon stratifié 150-300 sections) |
| Villefranche étroit, peu de « wow » (plafond ≈ 18 000 hors autoroute) | 1-2 autoroutes (A6 ≈ 89 500) **en Estimation seulement** comme bornes ; Lyon en 2e config (Périphérique 123 k, Bonnevay 148 k) |
| Artefacts de données (nom, valeur aberrante, ratio `2s/s12`) | Garde-fous + revue visuelle systématique ; |rés| > 0,8 dex toujours vérifié à la main |
| Overpass instable | Hors chemin critique ; cache, retries espacés |
| Tuiles CARTO indisponibles | Fond uni + ligne surlignée |
| Licences/attribution des photos | Champ `credit` par photo, affiché ; publication = décision PM |

---

## Handoff SWE2 — les 5 premières actions

1. **Lire** `AGENTS.md` puis ce plan ; créer `PROGRESS.md` (état courant, AGENTS §15). Ne rien modifier dans `tmja_rhone/`. Rien n'est commité ni poussé ; le `.gitignore` local exclut déjà `.venv/` et `cache/` (les caches contiennent des données dérivées Fluxelo : ne jamais les commiter).
2. **Environnement** : appeler `.venv\Scripts\python.exe` directement. Recréer si besoin : `uv venv .venv --python 3.12 --no-config` puis `uv pip install --no-config --python .venv\Scripts\python.exe` avec les versions épinglées ci-dessous.
3. **Promouvoir 3 briques prouvées** : `07_build_sections.py` → `scripts/build_sections.py` (jointure par la clé PM, `23_key_join_check.py` en test) ; `panolib.py` → `scripts/panolib.py` (+ la boucle de choix de photo de `10`/`18`) ; `22_serve_probe.py` → `scripts/serve.py` (+ `start.cmd`, puis `start.ps1` en fine enveloppe). Base du modèle d'attente : `13_mini_sim.py`.
4. **Incrément 1** : Rue Condorcet de bout en bout (photo recadrée + nom + carte + TMJA révélé) dans `dist/`, servie par `scripts/serve.py`.
5. **Incrément 2** : vivier strict de Villefranche → photos → planche contact → revue ; **seulement ensuite** le front du duel.

### Sondes réutilisables (`experiments/discovery/`)

| Script | Prouve |
|---|---|
| `07_build_sections.py` | Chaîne de données complète (règle `max` ; jointure par milieu de ligne, à remplacer par la clé PM) → `cache/sections_<territoire>.pkl` |
| `23_key_join_check.py` | Clé PM : 14 chiffres, 100 % des points couverts, 0 écart avec la jointure par milieu |
| `22_serve_probe.py` | Serveur statique Python : loopback seul, port libre garanti, MIME, pas de listing, `../` bloqué |
| `panolib.py` | Recherche Panoramax par bbox + recadrage 360 → perspective |
| `13_mini_sim.py` | Prédictibilité, bandes de ratio, résidus, arrondi |
| `12_ps_static_server_probe.ps1` | Plan C : serveur statique PS 5.1 sur 127.0.0.1 sans admin (poste qui autorise les scripts) |
| `01-06, 08-11, 14-21` | Sondes de structure, couverture Panoramax, OSM, règle 2 sens, jumeaux, inclinaison (lecture/diagnostic) |

### Versions épinglées (toutes publiées avant le 2026-11-13)

```
geopandas==1.2.0   pyogrio==0.13.0   shapely==2.2.0   pyproj==3.8.0
pandas==3.1.1      numpy==2.5.4      scipy==1.18.1    pillow==13.0.0   requests==2.34.2
```

### SHA-256 de référence de `tmja_rhone/` (inchangés)

```
emprises.gpkg    18FC2FB544D472293434F293FB1D59345A5DA69CFC7D460FA36838A8E3E15CFA
reseau.gpkg      909BA99114B7C36B75C3DD60D92879351673B6651B8C40D7F8FE755F972B984A
reseau_mnt.gpkg  D085C715ADC38CEE6C542153B9E7138BC98AF44658CC895119B423F747A3B259
trafics_….csv    A16077659D3BA8519D856F0BDF87EB61CA7F367E62EA90857BBFF70D87A6A617
```
