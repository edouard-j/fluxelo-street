# Progress

# PM TEST READY — V3 « défis × 4 » (session à la carte)

**Commande de lancement** : `.\start.cmd` (ou `.venv\Scripts\python.exe scripts\serve.py` — le navigateur s'ouvre sur `http://127.0.0.1:8765/`)

**Jouable maintenant** : modèle **défi → bloc de 4 → session**. Deux modes (VIS-À-VIS / LE JUSTE FLUX) sur les 5 territoires publiés. Après chaque bloc de 4 défis : **bilan de bloc** (score du bloc, pastilles résultat, encart pédagogique rotatif) → **ENCORE 4 DÉFIS** (CTA) / changer de ville / changer de mode / **Voir mon bilan** = bilan global consolidé qui clôt la session (défis cumulés, réussite, coups de maître, détail par mode, carte chiffrée). Session persistée en `sessionStorage` : elle traverse le changement de ville (navigation inter-artefacts) ; un rechargement ordinaire revient à l'accueil, jamais de défi spontané. Compteur public = **défis réellement répondus** (`street_stats.challenges`, migration v5 — `round_completed` + héritage `street_events`).

**DA « Fluxelo Arcade »** : orange `#E1832F` (accent, CTA, score) + bleu `#1D4459` (fonds, surfaces) remplacent le corail/bleu nuit ; accueil signé « Un jeu et des données de trafic routier proposés par Fluxelo · L'offre Data & Mobilité de setec international », sous-titre pédagogique « Un jeu pour se familiariser avec les volumes de trafic routier ». Fond sombre + typo arcade conservées.

**3 questions pour le retour PM**
1. Le bilan de bloc donne-t-il envie de faire « encore 4 » ? La sortie est-elle assez évidente ?
2. Les encarts pédagogiques apprennent-ils quelque chose sans faire plaquette ?
3. Changer de ville/mode depuis le bilan est-il découvert ?

---

Dernière mise à jour : préparation publication publique — sanitisation repo + outillage contributeur externe (build_sections_generic, public_photos)
Statut global : GREEN
Phase actuelle : repo sanitisé pour snapshot public ; lanes contributeurs documentées (CONTRIBUTING.md)
Progression estimée : 97 %
Prototype jouable maintenant : oui
Commande de lancement : `.\start.cmd` (fallback : `.venv\Scripts\python.exe scripts\serve.py`, plan C `dist\index.html` en file://)

## Maintenant
- **Process d'évolution du corpus photo** (`update_photos.cmd <slug>`, doc `AJOUTER_VILLE.md`) : moisson Panoramax ciblable par commune(s) — `--communes "Grenoble"` (contours auto via `build_communes.py` → `cache/communes_<slug>.geojson`), `--target N` compté dans le périmètre ; suppressions via `--export`/`--apply` (dossier `lab/review_photos/<slug>/`) ou `--sync` après suppression directe dans `cache/photos/` — les photos virées sont **bannies durablement** (`data/photo_ban.json`, par id Panoramax + URL HD) pour ne jamais être re-moisonnées, et `photo_quality` re-sélectionne une alternative si dispo. Rapport final par territoire (photos validées / rues / paires). Fix connexe : `add_city.py --etapes corpus,staging,promote` n'exige plus `--data`.
- **Passe polish bilan/accueil/sheet** : bilan global épuré (plus de punchline, de split par mode ni de CTA vote — hiérarchie : VOTRE BILAN → score → rang → 3 repères → encart → REJOUER → puces → compteur communauté → signature → footer) ; « Voter pour la prochaine ville » déplacé dans la modale « Changer de ville » (filet + « Votre ville n'est pas là ? » — lieu canonique du CTA) ; fermeture de la modale par croix × discrète + clic dehors + Esc (clavier isolé des écrans sous-jacents) ; titre d'encart réduit (le texte pédagogique mène). Accueil : textes secondaires agrandis (promesse 16/19 px, CHOISIS TON MODE 17–18 px, compteur 14 px, signature 13–15 px) ; « setec international » lié à inter.setec.fr ; footer minimal harmonisé partout : Comprendre · Proposer des améliorations · LinkedIn (ligne crédits supprimée).
- **Modèle V3 défi → bloc de 4 → session** : la « partie de 6 manches » disparaît. Un défi = une réponse (duel ou estimation). Toutes les 4 défis → écran de respiration : score du bloc (`n/4`), pastilles ✓/≈/✕, mot de ton, **encart pédagogique rotatif** (TMJA, comptage, lecture de données, faits du corpus, rôle Fluxelo utile — jamais 2× la même carte ni famille d'affilée, Fluxelo ≤1/4, feedback rare après 8 défis), puis CTA **ENCORE 4 DÉFIS** + puces « Changer de ville / de mode / Voir mon bilan ». Session à durée libre (4, 8, 12… défis), stats cumulées de bout en bout.
- **Session persistée** (`street_session`, sessionStorage, 30 min d'inactivité max) : survit au changement de ville (navigation `../<ville>/?mode=` → reprise à l'arrivée) et à un rechargement — qui revient **toujours** à l'accueil, sans lancer de défi (`?mode=` consommé via `history.replaceState`). « Voir mon bilan » clôt : bilan global (score total, rang, réussite, coups de maître, split par mode, encart découverte, compteur communauté) + REJOUER/ville/mode/accueil.
- **Tracking v5** : `round_completed` = 1 défi (payload `cy/k/n`), `cycle_completed` = 1 bloc, `session_ended` = clôture (défis, blocs, pts, modes, villes, durée) ; `game_id` = id de session. `street_stats.challenges` = défis réels (événements + héritage parties v2). Compteur accueil/bilan : « N défis déjà relevés ». Migration `deployment/supabase/migration_v5.sql` (**exécutée** — compteur réel vérifié : 443→447).
- **DA Fluxelo** : variables `--accent #E1832F` / fonds `#04121B/#1D4459`, `--accent-ink` foncé sur CTA orange ; home signée Fluxelo + setec (2 lignes discrètes) ; `comprendre.html` raccordé (dégradé bleu→orange, mention setec, « défi après défi »). Rose corail retiré des surfaces/accents (reste quelques ombres discrètes).
- **`scripts/sync_ui.py`** : recopie l'UI (index/style/game/comprendre) vers `dist/` + les 4 sous-artefacts sans régénérer les données ; `check_dist` VERT sur les 5.
- **Hooks** : `?selftest=duel|estim|mix&cycles=N` (joue N blocs puis bilan), `?recapdemo[=score]`, `?enddemo[=score|multi]`, `?cycle=N` (taille de bloc custom).
(1) **Duel** « quelle rue est la plus circulée ? » : deux photos empilées (mobile) ou côte à côte (bureau), barre de réponse `[A] [Carte] [B]`, **carte commune à la demande** (tuiles sombres, tracés des deux rues, point + direction de capture, chiffres révélés si re-ouverte après réponse) ; révélation : gros chiffres sur les photos, gagnant encadré vert, verdict + « pourquoi » factuel ;
(2) **Estimation** : une rue, 4 tranches (clavier 1-4), révélation du chiffre réel.
Score « x/6 », étoile « Coup de maître ★ » sur duels serrés/piégeux, écran final éditorial (performance → une découverte → rejouer → Fluxelo discret), « Changer de mode », page « Comprendre le trafic routier » en lien secondaire.

**Corpus** : 35 rues photo-validées ; 311 paires en 4 tiers de difficulté (179 évident / 75 modéré / 29 serré / 28 surprise — instruments de sélection, pas une vérité sur l'expérience humaine). Villefranche ET Lyon (`dist/lyon/`, 137 rues / 4 281 paires) tournent sur la même UI.

**3 questions pour le retour PM**
1. La carte « à la demande » est-elle consultée ? Le geste Carte↔Photos est-il naturel ?
2. 6 manches : bon rythme ? Envie d'une seconde partie ?
3. Les lignes « pourquoi » (contrastes factuels) aident-elles à comprendre ?

---

Dernière mise à jour : 2026-11-22 (passe polish UX/UI + positionnement serious game)
Statut global : GREEN
Phase actuelle : déploiement — **appliquer `deployment/supabase/migration_v4.sql` dans le SQL Editor** puis redéployer dist/ complet sur le Space (voir DEPLOYMENT.md)
Progression estimée : 95 %
Prototype jouable maintenant : oui
Commande de lancement : `.\start.cmd` (fallback : `.venv\Scripts\python.exe scripts\serve.py`, plan C `dist\index.html` en file://)

## Maintenant
- **Comprendre — deux visuels séparés (TEMPS vs ESPACE)** : v1 placé après le §1 du chapitre comptage = deux timelines sur le même axe JAN→DÉC (COMPTAGE PERMANENT plein axe, COMPTAGE TEMPORAIRE = sliver ~1/52 annoté « 1 semaine » — la longueur = durée, jamais un volume de trafic) ; v2 en fin de chapitre = même tracé de voirie dessiné deux fois : « Mesurer à quelques endroits » (réseau discret bleu ~22 %, 4 points de mesure) → flèche FLUXELO corail → « Estimer sur tout le réseau » (même réseau plein dégradé corail). Côte à côte sur desktop, empilé verticalement sous 640 px (flèche pivotée ↓). Aucune explication dupliquée, pas de cadre/icône/légende/chiffre.
- **Comprendre — section comptage/FCD réécrite (texte PM)** : « Comment sait-on combien de véhicules passent sur une route ? » — capteurs permanents diffusés via des plateformes comme Avatar (Cerema) + radars/tubes pneumatiques temporaires, puis le changement d'échelle Fluxelo via les FCD redressées par les comptages ; l'estimation = ordre de grandeur, « pas le nombre exact de véhicules passés devant une photo ». Lien `avatar.cerema.fr` inline (le lien en pied de page, jamais utilisé, avait été retiré juste avant).
- **Retours PM — accueil PC + footer** : écran 1 centré verticalement sur bureau (marges `auto` de part et d'autre du bloc, pied épinglé en bas — fini le vide haut/bas écrasé) et typo arcade grossie (STREET ≤128 px, modes ≤58 px, territoires ≤44 px — Anton condensée le permet) ; « Et votre ville ? » remonté sous la liste et renommé **« Voter pour la prochaine ville »** ; footer passé à deux lignes — crédits « Photos Panoramax · données de trafic Fluxelo » puis actions « Comprendre le trafic routier · Proposer des améliorations · [in] » (logo LinkedIn, même URL que « Comprendre ») ; ligne crédits masquée ≤640 px (pastille Panoramax déjà sur chaque photo). Recopié dans les 5 artefacts dist/.
- **Passe polish UX/UI + positionnement « STREET met des images sur les chiffres »** (mission « Jouer d'abord, comprendre en jouant, expliquer ensuite ») :
  - **Deux registres typo** : Anton (woff2 local `vendor/fonts/`, latin + latin-ext, ~50 Ko — accents FR ✓, lisible 320 px) pour le registre GAME/ARCADE (logo, CHOISIS TON MODE / TA VILLE, VIS-À-VIS, LE JUSTE FLUX, territoires, chiffres TMJA, score final) ; police système pour l'éditorial.
  - **Accueil 2 temps clarifié** : « DUEL » → **VIS-À-VIS** ; écran 2 = mode choisi en petit contexte corail + « CHOISIS TA VILLE » + territoires en grandes entrées Anton ; tagline et sous-titre de règle supprimés (allègement).
  - **Fin de partie** : **REJOUER** (plein) + **ACCUEIL** (contour) — retour explicite ; slot éditorial = découverte statistique OU fait « intuition » (4 nouveaux : instant vs journée, fonction de la route, apparence trompeuse, 24 h lissées) OU question serious game.
  - **Question serious game occasionnelle** : « STREET vous aide-t-il à mieux vous représenter les niveaux de trafic ? » Oui / Un peu / Pas vraiment — un tap enregistre (colonne `sg` de `street_suggestions`), jamais après la 1ʳᵉ partie, ~22 % des fins éligibles, max 1×/session, jamais re-posée après réponse, tests exclus. Suivi « Comment pourrait-on faire mieux ? → » ouvre la même modale feedback (titre/placeholder contextualisés).
  - **Feedback unifié** : une seule modale (footer « Une idée ? » partout + suivi SG) ; confirmation « Merci — ça nous aide à faire évoluer STREET. » + lien **LinkedIn** contextuel (aussi en bas de « Comprendre » : `linkedin.com/in/edouard-jourdan`, jamais sur la home).
  - **Signalement photo** : 4 motifs (Mauvaise photo / Mauvais endroit / Vue trompeuse / Autre) ; après envoi → toast « Merci, on change de rue. », photo exclue (session + quarantaine locale), **manche remplacée automatiquement** sans pénalité (repli : manche inchangée si rien de dispo).
  - **Quarantaine** : vue publique `street_photo_quarantine` (≥2 sessions distinctes, tests exclus, réversible) chargée une fois au démarrage → filtrage local du corpus ; aucun appel par image.
  - **« Comprendre le trafic routier » refondu** : ouverture « 5 000 véhicules par jour, c'est beaucoup ? », Pourquoi STREET (rue ↔ vue ↔ ordre de grandeur, photo ≠ mesure), ordres de grandeur + bandeau 4 rues réelles conservé, compteurs résumés, « Pourquoi Fluxelo a fait ce jeu » sobre + LinkedIn.
  - **Footer partagé minimal** injecté par JS : `Comprendre le trafic · Une idée ? · Panoramax` (attributions conservées au près des ressources).
  - Vérifié CDP : 320/360/390/1366, panneaux mode→territoire, enddemo normal + `?sgdemo`, suivi SG → modale contextualisée, `?fb=1`, remplacement de manche après signalement (mock API), selftests duel+estim OK, `check_dist` VERT ×5.
  - ⚠️ `migration_v4.sql` requise côté Supabase (motifs, `is_test` signalements, vue quarantaine, colonne `sg`) — sinon signalements/réponses SG refusés par l'API (le jeu reste jouable).
- **PUBLIÉ — 5ᵉ territoire Toulouse** (dataset `tmja_cd31`, emprise `cache/territory_toulouse.geojson` déjà acquise) : `dist/toulouse/` = **29 rues / 143 paires** (102 confirmé / 38 serré / 3 surprise), `check_dist` VERT. Publié avec le stock photo existant (70 sections traitées / 32 validées) sans nouvelle moisson — enrichissable en relançant `--etapes photos,corpus,staging,promote` (sections + junctions déjà en cache, cible auto 60). Re-publication croisée : les 5 artefacts VERT, nav à 5 territoires, UI du jour embarquée partout.
- **Refonte accueil — mini-parcours Mode → Territoire** (retour test réel : « Et votre ville ? » captait le premier tap) : l'accueil devient deux panneaux plein écran qui glissent latéralement (~180 ms, esprit menu de jeu). Écran 1 = STREET / UN JEU FLUXELO / accroche / prompt « **CHOISISSEZ VOTRE MODE DE JEU** » à curseur ▮ clignotant / **DUEL** / **LE JUSTE FLUX** (aura corail respirante derrière chaque mode + lueur sur le trait — l'effet « arcade » demandé, sans cadre) + stats + pied discret (Comprendre, Une idée ?, crédits — validé par le PM, reste non concurrent des modes). Écran 2 = mode choisi en titre + une ligne de règle (`prule`) + « Où voulez-vous jouer ? » + territoires en grandes entrées typographiques ; « ‹ modes » + Échap en retour ; « Et votre ville ? » + « Une idée ? » en secondaire. Le territoire courant démarre aussitôt ; les autres artefacts sont atteints via **`?mode=duel|estim`** (nouveau param, partie réelle — pas `?auto` qui est marqué test). HEAD-check des artefacts conservé, clavier Entrée/Espace enchaîne les deux étapes, modale suggestion épurée (hint supprimé à la demande PM). Verdict Estimation allégé : le TMJA n'apparaît plus en doublon corail sous le badge (il est déjà en grand sur la photo — gagné, presque et raté ; le duel garde son ×N, absent de la photo). Vérifié CDP : 320/320×568/360/390/1366, nav croisée Villefranche→Lyon duel + `?mode=estim` Lyon, retour ‹ modes + Échap + « Changer de mode », modales ville + idée, selftests duel+estim OK, `check_dist` VERT ×4.
- **PUBLIÉ — 4ᵉ territoire Limoges Métropole** (dataset `tmja_cd86`, EPCI 248719312, emprise intercommunale officielle) : `dist/limoges-metropole/` = **35 rues / 270 paires** (183 confirmé / 58 serré / 29 surprise), `check_dist` VERT. Deux vagues de fetch : 140 sections traitées / ~51 qualité index → 60 photo-validées → 35 rues uniques après dédup. Le fetch peut être relancé à tout moment (`--etapes photos,corpus,staging,promote` — reprise sur cache). Re-publication croisée OK : VF 35/311, Lyon 137/4281, Besançon 80/1422 — `check_dist` VERT ×3, `terr_links` généralisé + `terrprep` sur les 4 artefacts (embarque aussi les retouches UI : mini-parcours mode→territoire, `prule`, signalement haut-gauche). Juge image corrigé (ciel bleu + règle `ciel`) et sélections approuvées épinglées → zéro régression photo. Reste : selftest navigateur Duel/Estimation sur Limoges.
- **Refonte home « page blanche » — DA typographique** : fini kickers/cartes/icônes, la typographie porte toute la composition (marque → promesse → territoire → menu → stats → entrées). Modes renommés **MODE DUEL** / **LE JUSTE FLUX**, rendus en grand menu typographique (empilé mobile, en ligne ≥900 px) : trait corail sous chaque entrée, hover = lift + dégradé blanc→corail + trait étiré, tap = scale .97. Territoire = ligne de liens texte (actif souligné corail, autres estompés — wrap naturel à 320 px, tient 4-5 territoires). « Et votre ville ? → » = entrée unique vers la modale (top 3 retiré de la home). Stats inchangées (« ● N parties déjà jouées »). Footer très secondaire (46 px de respiration, 11-12 px). Cascade d'entrée `rise` limitée à une fois par session (`sessionStorage:street_home_seen` → `.no-home-anim`) car la nav territoire recharge la page. Vérifié 320/360/390/1366 px + Lyon/Besançon, selftests duel+estim OK, `check_dist` VERT ×3.
- **Refonte home + « Et votre ville ? »** : kickers de section (« Votre terrain de jeu » / « À vous de jouer ») ; Duel et Estimation = deux cartes strictement équivalentes (icône, titre, question, « Jouer → » — fin de la hiérarchie plein/contour) ; compteur unique « N parties déjà jouées » sous les modes ; bloc villes = top 3 + entrée « Voir le classement · Demander une ville → » ; modale = recherche de commune (`geo.api.gouv.fr`, identité = code INSEE, jamais de texte libre) + classement top 20 ; action unique « Soutenir + » → « ✓ Soutenue » ; ville couverte par un territoire → « Déjà jouable → » (`city_links` publié par artefact : Villefranche 69264, métropole de Lyon 58 communes) ; même entrée sur l'écran de fin. Supabase : `street_city_requests` (unique session+insee), RPC `street_support_city` (idempotent + plafond 30/session), vue publique `street_city_ranking` — `deployment/supabase/migration_v3.sql`. Appels « villes » en mode soft : un endpoint absent ne coupe ni stats ni journal.
- **Passe v2 Supabase appliquée** (`deployment/supabase/migration_v2.sql`) : compteur métier fiable via RPC `street_end_game` (insert idempotent sur `game_id`, retourne le vrai count — fini l'`id` avec ses trous) ; `street_game_events` (journal : game_started / round_completed / swap_used / game_abandoned, `is_test` exclu des agrégats) ; `street_photo_reports` (signalement photo en duel, 7 motifs, commentaire ≤500, unique session+partie+photo) ; `street_suggestions` structurée (+status interne non inscriptible par la clé publique — grant colonnes) ; `street_stats` = agrégats seuls (games/rounds/players/avg, tests exclus). Lectures brutes révoquées pour `anon` partout (vérifié : 401 sur SELECT/UPDATE/DELETE ; 400/409/42501 sur payloads invalides).
- **Front** : session anonyme `localStorage` (uuid, pas de fingerprinting) + `game_id` par partie ; bouton « Signaler cette image » par photo de duel (modale motifs, dédup session, ✓ après envoi, échec réessayable) ; abandon détecté (`goHome` + `pagehide` keepalive) ; événements de test exclus via `?selftest|auto|enddemo|test`.
- Vérifié en direct : partie réelle CDP complète → « C'était la partie nº 2 de Street. », compteur +1 exact ; selftest → nº masqué, compteur inchangé ; signalement → 201 puis bouton transformé ; doublon → 409 géré.

- **Retours PM — vague 2** : bascule territoire en ordre canonique fixe (Villefranche | Lyon, identique sur les deux artefacts) ; carte commune bornée sur bureau (16/9, ≤940 px — elle ne prend plus tout l'écran) ; écran de fin re-hiérarchisé (score héros, découverte rétrogradée en carte discrète) ; page « Comprendre » : barres année/semaine pleine colonne (1/52) + panneau « Pourquoi Fluxelo a fait ce jeu ».
- **Déploiement** : URL canonique = `https://edouard-fluxelo-street.static.hf.space` (la page `huggingface.co/spaces/...` embarque une iframe refusée par Firefox Android — ne pas la partager). Config du Space versionnée dans `deployment/huggingface/README.space-template.md` (emoji 🚦, pink/indigo). ⚠️ la version déployée actuellement est antérieure à `c725be1` : redéployer `dist/` complet.
- **Mini-BDD → Supabase** (choix validé, tier gratuit, zéro serveur) : `deployment/supabase/setup.sql` (2 tables insert-only + vue `street_stats` publique) à exécuter dans le SQL Editor ; front branché sur PostgREST — stats accueil (« N parties · moyenne X/6 »), « partie nº N » en fin, suggestion réellement envoyée (repli presse-papier). En attente : `SB_URL`/`SB_KEY` dans `app/game.js` une fois le projet créé. Check_dist : exception documentée pour la clé anon (publique par design). Repli : `deployment/huggingface/api/` (Flask) sur tout hôte Python.

- **UI mobile-first réécrite** : pile de photos (recto) + carte commune (verso, à la demande) — fini les 2 cartes × 2 rues à faire défiler. Duel et Estimation partagent le composant ; paysage téléphone = côte à côte ; bureau = deux colonnes (≥900 px). Vérifié par captures CDP à 360/390/430/844×390/1366 px : tout tient dans le viewport sans scroll.
- **6 manches** (était 8) : testé sur captures mobiles, rythme meilleur pour la rejouabilité ; progression en tiers — entrée « évident », cœur mélangé (modéré/serré/surprise), final toujours serré ou surprise (« Duel final » dans le HUD).
- **« Pourquoi » factuels** après chaque duel : contrastes observés uniquement (mêmes voies/vitesse, moins de voies, limite plus basse, sens unique vs double sens, rue vs boulevard), repli « un véhicule toutes les N s » — aucune causalité non démontrée.
- **« Coup de maître ★ »** : bonne réponse sur un duel serré ou piégeux ; étoiles cumulées affichées en fin de partie.
- Estimation : tranche adjacente = **¼ point** (était ½, trop généreux) ; même pile photo/carte que le duel.
- Mémoire « rues récentes » par territoire **et par mode** (`street_recent:terr:mode`, cap 60 % du corpus, repli si le vivier s'épuise).
- Vetoes photo au moment de la publication (`photo_overrides.json` appliqué même hors éligibles) : Lassalle → _0, Camus → _0.
- **Retours PM intégrés** : verdict allégé (le ratio n'apparaît qu'une fois, le « pourquoi » ne donne que le contraste factuel) ; « STREET **by Fluxelo** » cliquable dans le HUD (retour accueil) ; bascule de territoire visible sur l'accueil ; lien https://www.fluxelo.fr (accueil + signature de fin) ; suggestion « Une idée ? » = copier-coller + lien ticket, **aucun envoi**.
- `check_dist.py` VERT ; selftest navigateur : partie Duel et Estimation complètes en 6 manches (`?selftest=1|estim` → titre `SELFTEST-OK`).
- **Grand Besançon jouable** (`dist/besancon/` : 80 rues, 1 422 paires, 13,4 Mo — `check_dist` VERT, selftests duel+estimation OK) : `--all` de `build_sections.py` = le fichier EST le territoire (EPCI, 28 851 arcs TMJA, 100 % des arcs dans la relation Grand Besançon Métropole). Barème captures PM : `--pop N` → 30 (≤150k), 40 (≤250k), 50 (>250k) + `--margin 20` anti-signalement ; jonctions Fluxelo recalculées sur l'EPCI (7 625). Registre `data/territories.json` créé (3 territoires, 67 communes EPCI 242500361 pour « Déjà jouable → ») ; bascule `game.js` généralisée N artefacts via `terr_links` publié ; **nom du territoire ajouté à l'entête de partie** (`hud-terr` sous la marque, Duel + Estimation, variant paysage en ligne).
- **Pipeline « nouvelle ville » généralisé + optimisé** : nouveaux jeux `data_fluxelo/{tmja_besancon, tmja_cd86, tmja_cd31, tmja_rhone}` (mêmes schéma/clé PM — vérifiée, sonde `experiments/discovery/24` ; cd31 a ~44 % de lignes orphelines, écartées par la jointure). `build_sections.py --dataset <ds>` + CSV glob ; `fetch_territory.py` (Nominatim → polygone) ; `fetch_photos.py` : **pré-filtre carrefour** via jonctions Fluxelo AVANT téléchargement (économise HD + recadrage ; mesuré : 478 candidats écartés / 130 gardés sur cache Villefranche, ~2 % de sur-rejet vs OSM), `clat`/`clon`/`d_junc` stockés au fetch (fin des appels `pictures/<id>` de photo_geo), **juge qualité en ligne** (réutilise `photo_quality.judge`) + **arrêt anticipé** `--target/--pop` + `--margin`. `photo_geo.py`/`publish.py`/`check_dist.py` généralisés (territoires par glob, `--label`, count_id de tous les millésimes).

## Prochain incrément
- **Page « Comprendre le trafic routier »** : existe et liée en secondaire — sujet du prochain incrément produit (approfondir ou lier au jeu, pas un chantier du jour).
- Lyon : déjà publié en `dist/lyon/` — affiner la sélection des paires locales (rues proches) serait le gain suivant.
- File d'attente : duels « rues proches », Estimation V2 (curseur) — DO IF TIME seulement.

## Risques / blocages
- Edge headless `--screenshot` muet dans cet environnement → captures via CDP (`lab/cdp_shot.py`, websocket-client ajouté au venv).
- Vivier Villefranche : 35 rues à photo validée ; la variété vient des 311 paires et des tiers.

---

## Checkpoint 16:15 — dernière passe : mobile-first + duel qui enseigne
Fait :
- Réécriture de l'écran de jeu : `.stack` de deux `.ph` (photo plein cadre,
  nom + faits en bas, badge A/B) + `.mapbox` commune masquée ; bascule par
  bouton rond [Carte↔Photos] dans la barre `[A] [Carte] [B]` et dans le
  verdict. La carte (Leaflet, zoom/pinch actifs) trace les deux rues en
  corail/blanc + marqueurs lettres + point/direction de capture ; les
  chiffres s'affichent en étiquettes si rouverte après réponse.
- Tuiles : OSM inversé en sombre via filtre CSS ; canvas Esri déjà sombre
  (classe `.invert` conditionnelle — corrige l'écran clair vu en capture).
- 6 manches : `rules.rounds=6`, plan de tiers (entrée évidente, milieu
  mélangé sans surprises adjacentes, final serré/surprise), `?rounds=N`
  surcharge pour tests. `tier` publié par paire (confirme→évident si
  ratio≥2,6 sinon modéré).
- Verdict : ligne « pourquoi » strictement factuelle (`why()`) + ★ coup de
  maître ; Estimation voisine = ¼ point ; clavier ajoute ↑/↓ + C=carte.
- publish.py : override photo effectif à la publication (veto humain > filtre
  auto), champs lanes/v/sens publiés pour les contrastes, tiers.
- Vérifié : selftest duel+estim OK (6 manches), captures 360/390/430/
  paysage/1366, Lyon sur la même UI.

Décision : 6 manches conservé après captures — viewport propre, final
marqué. Lyon hors scope produit du jour mais fonctionnel.

## Checkpoint 14:45 — écran final réécrit en moment éditorial
Fait :
- Suppression du mini-dashboard (`rep-box` : barres par palier + « N vues »).
  Remplacé par un bloc éditorial unique : kicker → grande figure →
  phrase → commentaire. Esthétique « un chiffre fort », pas dashboard.
- Moteur éditorial local : titres de performance variant par palier de
  score, punchlines contextualisées (pièges déjoués/réussis, duels serrés,
  duel perdu à la marge fine, mode Estimation), ~10 découvertes possibles
  toutes calculées sur les vraies stats (concentration, km10, médiane,
  vmax, amplitude/record/rue la plus calme de la partie, comparaison
  territoire, pièges déjoués, duels <×2).
- `terr_stats` enrichi : `med` (médiane TMJA réseau) + `vmax` (axe le plus
  chargé), arrondis par publish_tmja.
- Anti-répétition : mémoire localStorage (`street_endmemo`) sur titre,
  punchline, découverte, kicker, ligne Fluxelo — jamais la même formule
  deux fins de suite.
- Résultats réels de partie tracés (state.rounds : label/good/ratio par
  duel, points par estimation) pour contextualiser sans jamais
  contredire le score.
- Wording : « STREET — un jeu Fluxelo », « Encore une partie »,
  vouvoiement partout (verdicts inclus).
- Hooks de test : `?enddemo[=score|estim[score]]&endn=N` génère des fins
  synthétiques (endn>1 teste l'anti-répétition en une charge).
- Vérifié par captures headless Edge : duel, estimation, 2/8, 8/8,
  répétitions — compositions variées, aucune contradiction de score.
- `check_dist.py` VERT. Note : Edge headless capricieux (profils jetables
  + flags --no-first-run + attente ~20 s nécessaires par capture).

## Checkpoint 14:10 — retours PM n°2 appliqués
Fait :
- Photos « sans rue » : rejet auto végétation>25 % (chemin piéton Giraud),
  ciel+unif (Salengro caméra vers le haut), sans_ciel (vues plongées),
  carrefour dur 10->15 m (Chastelus à 10,9 m éliminé). 51 -> 44 rues.
- Double carte : contexte (z12) + zoom fin (z16, tronçon + capture) —
  demande PM « carte illisible ».
- Écran final : rang + repères territoriaux (km par palier véh/j +
  « N vues » dans la partie) + punchline aléatoire parmi 4-5 formules
  (concentration 49 % du trafic sur 8 % du linéaire, comparaison Lyon,
  « 1 véhicule toutes les 9 s »).
- Tag de version publié (HUD + accueil). Clic lien Panoramax fixé
  (stopPropagation sur tout le bandeau).
- Multi-territoire : corpus_private_<terr>.json + terr dans dist,
  Overpass Lyon en cours de téléchargement.
- check_dist VERT, commit 808db39.

## Checkpoint 14:00 — corpus auto élargi publié
Fait :
- fetch_photos --wide --all-sections : 221 sections, 419 photos (Villefranche).
- photo_geo.py : 339 coordonnées de capture + distance à l'intersection OSM
  (sommets partagés par >=3 ways ou 2 ways de noms différents — plus de faux
  positifs sur la segmentation).
- photo_quality.py : scorer automatique (ciel, véhicule, lisibilité, luminosité,
  contraste, netteté, pitch, carrefour <12 m) -> data/photo_review.json,
  125 retenues / 46 rejetées, diagnostic par producteur.
- select_corpus : vivier élargi (len>=80, tmja>=300), dédup par nom de rue
  (meilleure q) -> 51 rues uniques, 628 paires. Fix NaN lanes/speed/sens.
- publish + check_dist : VERT. Rendu vérifié par captures headless.

## Checkpoint 13:10 — fix layout viewport
Fait :
- Bug : bouton « Manche suivante » masqué (duel 856 px sur écran 638 px) ;
  cause : flex-basis:0% de .screen écrasait height:100dvh.
- Fix : #duel { flex: 0 0 100dvh; min-height: 0; overflow: hidden } ;
  grille minmax(0,1fr) ; .map flex:1 grandit avec l'espace restant.
- Vérifié par captures à 1366x638/730/900/950 px : verdict visible partout.
- Anti-répétition localStorage + navigation clavier (A/B/Entrée) déjà livrés
  au commit 8101c49 ; fond de carte OSM/Esri aléatoire par manche.

Constat / apprentissage :
- La distance « carrefour » exige des coordonnées exactes de capture (API
  /pictures/<id>) — l'index des photos seul ne suffit pas.
- Le filtre auto élimine bien les giratoires et les toits GEOMETRE sans revue.

Décision :
- Corpus = 1 rue = 1 photo retenue, les sections multi-tronçons dédupliquées
  par meilleure qualité photo.

Prochain résultat observable :
- dist/ enrichi avec le corpus Lyon (échantillon aléatoire).

ETA prochain résultat : fetch en cours (~30-45 min)
Risque principal : couverture Panoramax partielle sur certains quartiers de
Lyon — le filtre qualité décidera, on ne force pas.

## Checkpoint 12:35 — retour PM n°1 applique
Fait :
- Lien « voir sur Panoramax ↗ » sur chaque photo (instance OSM-FR ou IGN selon l'hôte) ;
  clic sans declencher la reponse (stopPropagation).
- Marqueur cyan = position exacte de capture + trait = direction de visee + pointilles
  vers le troncon ; fitBounds cadre troncon + camera (scripts/photo_geo.py : coords via
  API /pictures/<id>, distance a l'intersection OSM la plus proche dans photos_index).
- Arrondi TMJA par paliers : 200 <2000, 500 <5000, 1000 <10000, 2000 au-dela
  (publish.py + select_corpus.py + check_dist.py alignes). Filtre anti-collision :
  les paires a valeurs affichees identiques sont exclues (coute 0 paire ici).
- Re-choix photos (revue visuelle) : Seve -> _0 (etait epaule gravillonnee), Buisson -> _1,
  Louis Blanc -> _0, Thizy -> _0 (alternatives plus eloignees des carrefours). Lassalle
  conserve _0 : l'alternative montrait le toit du vehicule de releve GEOMETRE.
- check_dist VERT, 31 rues, 207 paires, rendu verifie en capture.

## Checkpoint 12:16 — PM TEST READY
Fait :
- Chaîne complète : sections (clé PM) → vivier strict → photos Panoramax recadrées (direction/pitch/roll auto-scorés) → revue visuelle 31 rues → modèle ŷ → 207 paires étiquetées → `dist/` → jeu duel complet.
- `check_dist.py` VERT ; partie complète jouée automatiquement (selftest, 8 manches → écran final).
- Corrections : tuiles CARTO→Esri (clé API), roulis GoPro corrigé, bug compteur négatif, géométries WGS84.

Constat / apprentissage :
- La révélation « waouh » fonctionne : gros chiffres sur photo, barres, ratio, verdict en ~1 s.
- Le vivier photo de Villefranche est plus étroit que prévu côté qualité (~50 % après revue) mais suffisant pour un test PM sérieux.

Décision :
- Estimation NON implémentée (consigne : optionnelle, Duel prioritaire). Réévaluer après retour PM.

Prochain résultat observable :
- Retour PM sur les 3 questions ; corrections ciblées ensuite.

ETA prochain résultat : au retour PM
Risque principal : surprises « modèle » non ressenties comme surprises « humaines » — c'est précisément ce que le test doit mesurer.

## Checkpoint 11:40
Fait :
- Relecture complète AGENTS.md + PLAN.md + sondes 04,07,09,10,13,15,18,19,20,21,22,23.
- Vérifié : venv OK (geopandas 1.2.0, pandas 3.1.1, scipy 1.18.1, pillow 13, requests 2.34.2), caches sections présents, tmja_rhone intact.

Constat / apprentissage :
- Le cache `sections_villefranche.pkl` a été construit par jointure milieu ; la clé PM donne des résultats identiques (sonde 23 : 0 écart). Réutilisation du cache + promotion de `build_sections.py` avec la clé PM.

Décision :
- Ordre révisé adopté : slice → photos validées → Duel jouable → corpus 20-40. Revue visuelle faite moi-même via planches-montages.

Prochain résultat observable : (atteint — voir checkpoint 12:16)

## Checkpoint — outillage captures (note durable)
- **Captures d'écran : toujours `lab/cdp_shot.py`, jamais `msedge --screenshot`.**
  `--screenshot` échoue parfois silencieusement et laisse des processus headless
  fantômes ; surtout, `--window-size` est borné à ~500 px mini → `innerWidth`
  réel = 492 même avec 390 demandé : faux bugs de débordement garantis.
  `cdp_shot.py` passe par CDP `Emulation.setDeviceMetricsOverride` = vrai
  viewport demandé. Détail inscrit dans le docstring du script.

## Checkpoint — publication publique (sanitisation + contributeurs)

Fait :
- `.gitignore` complété : `data/corpus_private*.json` (les variantes par territoire étaient trackées malgré la règle exacte), `data/photo_ban.json`, `.devin/` ; `git rm --cached` des 6 corpus privés (conservés sur disque → pipeline local intact).
- `scripts/check_public.py` : audit anti-fuite des fichiers trackés (denylist chemins, extensions données brutes, secrets, chemins personnels) — OK sur 563 fichiers.
- `scripts/build_sections_generic.py` : adaptateur GeoJSON/CSV → `cache/sections_<slug>.pkl` (schéma complet downstream, mnt_id hash stable en plage haute) — testé : 35 sections depuis dist/villefranche, `fetch_photos.pool` + `build_junctions` OK.
- `scripts/public_photos.py` : `export` (dist → cibles publiques), `fetch` (Panoramax → `lab/photo_proposals_<slug>/` sans toucher l'index privé), `apply` (mainteneur : mapping sNN→seckey via corpus privé + vérif nom, merge index/review) — testé de bout en bout sur copie, fichiers privés restaurés.
- Docs : `CONTRIBUTING.md` (3 lanes : front/mécaniques, nouvelle ville multi-sources, photos via proposals), `DEPLOYMENT.md` (export snapshot orphan sans historique + refresh), `README.md`, `AJOUTER_VILLE.md` (deux publics), `NOTICE.txt` (attributions Panoramax), `LICENSE` (MIT), `experiments/README.md`, dédup `panolib` (sondes 18-20 → scripts/panolib.py).

Décision :
- Repo public = snapshot sans historique (choix utilisateur) : la procédure orphan est documentée dans DEPLOYMENT.md ; le repo GitLab interne garde l'historique complet.
- `dist/` reste tracké dans le repo public (nécessaire pour les PR front via sync_ui.py et pour HF Spaces).

Note environnement : `cache/` ≈ 1,7 Go en local dont profils Edge (`edgep*`) — nettoyage local possible, non fait (hors commit).

## Checkpoint — bascule GitHub (repo public = lieu de dev)

Fait :
- Clone public `fluxelo-street/` (GitHub `edouard-j/fluxelo-street`) devient le dossier de travail principal ; l'ancien dossier `tmja-jeu/` (GitLab `gitlab.setec.com`) reste l'archive avec l'historique complet.
- Données privées dupliquées (non trackées, gitignorées) : `data_fluxelo/` (568 Mo), `cache/` utile (~1,1 Go : photos/, pano_search/, sections_*.pkl, junctions, index — profils Edge et artefacts discovery exclus), `data/corpus_private_*.json` + `photo_review/ban/overrides.json`, `lab/` utile (review_photos, proposals, scripts — screenshots/profils exclus).
- `.venv` recréé via `uv` (CPython 3.12) + `requirements.txt` ajouté au repo (deps : geopandas, pandas, numpy, scipy, shapely, pyproj, pillow, requests, flask, gunicorn, websocket-client).
- Vérifs : `check_public.py` OK (605 fichiers), `check_dist.py` VERT, imports pipeline OK.

Attention : sur ce clone, `main` = historique public snapshot ; chaque commit est public immédiatement. Les fichiers privés restent hors git (gitignore). GitLab = archive historique seulement, plus de push prévu.
