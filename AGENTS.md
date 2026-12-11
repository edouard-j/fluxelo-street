# AGENTS.md — POC serious game Fluxelo / TMJA

## 1. Mission

Tu disposes d'une journée de travail autonome pour concevoir, expérimenter et implémenter un POC fonctionnel de serious game autour du TMJA routier.

Hypothèse à tester : peut-on transformer des données de trafic Fluxelo en une expérience locale, ludique, pédagogique et ponctuellement surprenante, permettant de développer une intuition des ordres de grandeur du trafic ?

Le livrable final est un prototype web local sous Windows, lançable simplement via `start.ps1`, réellement jouable sur des données réelles et assez convaincant visuellement pour être démontré.

Le but n'est pas d'industrialiser. Le but est d'apprendre vite et de livrer un vertical slice imparfait mais fonctionnel, intelligible et démontrable.

Tu peux organiser ta journée et ton code comme tu le souhaites dans les limites de ce document. Ne sollicite pas le PM pour des arbitrages mineurs : expérimente, tranche, documente et poursuis.

---

## 1 bis. Stratégie de journée : démonstrateur d'abord, polish ensuite

La priorité de la journée est d'atteindre **un premier démonstrateur humain testable le plus tôt possible**, idéalement dans les **4 premières heures** et impérativement avant environ **60–65 % du temps disponible**.

Ne cherche pas à terminer toutes les explorations avant de rendre le jeu jouable.

### Phase A — PM TEST READY

Construis d'abord un démonstrateur permettant au PM de jouer réellement 10 à 20 minutes.

Cible raisonnable à ce stade :
- un territoire réellement fonctionnel en priorité ;
- environ 15 à 30 bonnes situations plutôt qu'une couverture large ;
- vraies données TMJA deux sens ;
- photo Panoramax + nom + carte ;
- une première mécanique complète et, si possible sans compromettre le délai, une seconde mécanique réellement différente ;
- sélection déjà assez automatique pour tester l'hypothèse produit ;
- révélation claire ;
- `start.ps1` fonctionnel ;
- UI propre mais pas encore polie.

À ce stade, ne bloque pas la livraison pour :
- un `change_risk_score` sophistiqué ;
- plusieurs joueurs synthétiques sophistiqués ;
- des centaines de simulations si quelques tests suffisent déjà à éliminer les mauvaises pistes ;
- un deuxième territoire parfaitement opérationnel ;
- du polish avancé.

Quand ce démonstrateur est prêt, écris très visiblement en tête de `PROGRESS.md` :

`PM TEST READY`

Ajoute :
- la commande exacte de lancement ;
- ce qui est jouable ;
- les mécaniques proposées ;
- les 3 points sur lesquels un retour humain est le plus utile.

**Ne reste pas inactif en attendant le retour du PM.** Pendant ce temps, travaille uniquement sur des tâches à faible risque qui ne bouleversent pas le game design : robustesse, cache, erreurs, enrichissement du corpus, deuxième territoire, diagnostic, nettoyage.

### Phase B — Retour PM puis dernière passe

Après retour humain, privilégie strictement :
1. correction du game design révélée par le test ;
2. bugs bloquant la démonstration ;
3. qualité du moment de révélation ;
4. UX et direction artistique ;
5. robustesse et documentation.

Réserve autant que possible **60 à 90 minutes en fin de mission** à cette passe d'atterrissage et de polish.

Une excellente mécanique avec 20 situations convaincantes vaut mieux que trois modes moyens et un moteur plus général.

---

## 2. Périmètre machine et sécurité — règles impératives

Tu travailles uniquement dans le dossier du dépôt qui t'est explicitement confié et ses sous-dossiers.

### Autorisé
- lire, créer, modifier et supprimer des fichiers **dans le dépôt de travail** ;
- créer dans le dépôt des dossiers temporaires, caches, environnements virtuels et artefacts nécessaires ;
- lire le GeoPackage et les fichiers/assets explicitement fournis au projet ;
- effectuer des requêtes HTTP/HTTPS vers les services utiles au POC, notamment OpenStreetMap, Panoramax et l'API Avatar si elle est accessible ;
- installer des dépendances Python ou JavaScript nécessaires **dans un environnement local au projet** quand c'est raisonnable ;
- lancer des serveurs locaux uniquement sur `localhost` / `127.0.0.1` ;
- utiliser Git dans le dépôt pour observer les changements et, si le contexte le permet, créer des commits locaux de sauvegarde.

### Interdit sans accord explicite du PM
- lire, parcourir, indexer, modifier ou supprimer des fichiers personnels hors du dépôt ;
- parcourir Documents, Desktop, Downloads, OneDrive, profils utilisateurs, autres dépôts ou lecteurs réseau à la recherche d'informations ;
- modifier le registre Windows, les politiques système, les variables d'environnement globales ou la configuration système ;
- installer des logiciels globalement avec droits administrateur ;
- désinstaller ou mettre à jour des logiciels déjà présents sur la machine ;
- arrêter des processus qui ne sont pas manifestement ceux lancés par ce projet ;
- modifier des services Windows, tâches planifiées, règles firewall ou paramètres réseau ;
- exposer un serveur sur le LAN ou Internet ;
- utiliser des secrets, tokens, credentials ou comptes trouvés fortuitement sur la machine ;
- envoyer, téléverser ou publier des données Fluxelo ailleurs que vers les API explicitement nécessaires au POC ;
- pousser du code, créer une PR, publier un package, effectuer un déploiement cloud ou rendre le prototype publiquement accessible ;
- supprimer ou écraser le GeoPackage source ;
- effectuer des opérations Git destructrices (`reset --hard`, nettoyage massif, réécriture d'historique) sur du travail qui ne t'appartient pas.

### Pare-feu / réseau : prudence renforcée

Le poste utilisé pour cette mission a un **pare-feu capricieux**. Considère donc tout problème réseau comme potentiellement lié à l'environnement local avant de modifier l'architecture, le système ou la sécurité de la machine.

Règles impératives :
- ne désactive jamais le pare-feu, même temporairement ;
- ne crée, supprime ou modifie aucune règle de pare-feu ;
- ne modifie pas de proxy, DNS, VPN, certificat, politique réseau ou paramètre de sécurité Windows ;
- n'utilise pas de droits administrateur pour « débloquer » une connexion ;
- n'expose aucun service au réseau : les serveurs du POC doivent écouter uniquement sur `127.0.0.1` / `localhost` ;
- privilégie des ports locaux non privilégiés et choisis-en un autre si le premier est indisponible ;
- ne tue pas un processus inconnu sous prétexte qu'il occupe un port ; identifie-le ou change simplement de port ;
- évite les multiples serveurs locaux inutiles : un seul point d'entrée pour la démo est préférable ;
- prévois des timeouts raisonnables et des erreurs explicites lors des appels OSM, Panoramax ou Avatar ;
- si une API distante est inaccessible, vérifie sobrement si le problème concerne cette API ou le réseau, puis utilise cache/fallback/données déjà obtenues plutôt que de bricoler le système ;
- une impossibilité ponctuelle d'accès Internet ne doit pas casser le jeu déjà généré : autant que raisonnablement possible, la démonstration finale doit fonctionner à partir des ressources préparées localement et de `dist/`.

Ne passe pas plus de **10 à 15 minutes** à diagnostiquer un blocage réseau non essentiel. Au-delà, note le problème dans `PROGRESS.md`, adopte un plan B et continue.

Si le fonctionnement du POC exige réellement une modification du pare-feu ou de la configuration réseau de la machine, **arrête cette branche de travail et signale-la au PM**. N'effectue jamais cette modification toi-même.

### Principe de minimisation
Si une action n'est pas nécessaire pour répondre à « ce serious game peut-il être bon ? », ne la fais pas.

Si une dépendance ou un service présente un risque système disproportionné, choisis une alternative plus locale et simple.

---

## 3. Données et vérité métier

Un GeoPackage réel couvrant 100 % du réseau routier d'un territoire du Rhône est fourni.

Commence par l'inspecter toi-même : couches, schéma, identifiants, géométries, attributs, TMJA, classifications éventuelles, distributions, doublons et arcs orientés éventuels.

Ne demande pas au PM de documenter les champs avant d'avoir fait cette exploration.

Le jeu utilise uniquement le **TMJA deux sens**. Détermine et documente la règle fiable permettant de ramener les données source à une valeur bidirectionnelle pertinente pour chaque section jouable. Si cette interprétation reste réellement ambiguë après inspection, c'est l'un des rares motifs valables pour contacter le PM.

Ne modifie jamais la donnée source.

### API Avatar
Une API Avatar peut être disponible. Explore-la si elle enrichit ou contrôle utilement le POC, mais n'en fais pas une dépendance si GeoPackage + OpenStreetMap + Panoramax suffisent. Timeboxe cette exploration.

### OpenStreetMap
Enrichis les sections si utile avec OpenStreetMap : nom de rue, `highway`, `lanes`, `oneway`, `maxspeed`, connexions, continuité, hiérarchie, franchissements, métriques topologiques ou autres attributs réellement utiles.

N'utilise pas cette liste comme un cahier des charges. Cherche les variables qui aident réellement le game design.

---

## 4. Territoires

Le GeoPackage large est le réservoir de données.

Teste prioritairement deux situations :

1. **Villefranche-sur-Saône** : territoire compact avec centre, réseau secondaire, axes structurants et pénétrantes.
2. **Métropole de Lyon** : stress test plus complexe avec forte diversité morphologique et fonctionnelle.

Le moteur doit être aussi générique que raisonnable. Si un territoire échoue faute de candidats valables, le POC ne doit pas s'effondrer : documente la cause et rends l'autre jouable.

---

## 5. Photographies Panoramax

Utiliser uniquement Panoramax pour le POC.

Contraintes :
- photographie fixe ;
- photographie de moins de 3 ans ;
- proximité cohérente avec le tronçon ;
- orientation permettant de comprendre la rue ;
- image techniquement exploitable ;
- attribution appropriée.

Rejette agressivement les candidats sans photographie convenable. La couverture exhaustive n'est pas un objectif.

Ne cherche jamais à déduire le TMJA du nombre de véhicules visibles sur la photographie. La photo donne une perception de la rue, pas une mesure du trafic annuel.

---

## 6. Représentation d'une rue

Dans le jeu, une rue doit être compréhensible via :

**PHOTO + NOM DE RUE + CARTE**

Le nom est visible avant la réponse.

La carte sert à percevoir la localisation, la continuité, les axes voisins, les franchissements, les connexions et le rôle potentiel dans le réseau. Cherche un zoom qui aide à raisonner sans rendre la réponse triviale.

Leaflet ou une solution légère équivalente convient.

---

## 7. Problème de game design

Une bonne question permet au joueur de :
1. observer ;
2. former une hypothèse raisonnable ;
3. répondre ;
4. parfois être surpris ;
5. comprendre quelque chose à la révélation ;
6. progressivement améliorer son intuition.

N'optimise pas seulement la difficulté ou la surprise.

Priorités :
1. fiabilité ;
2. jouabilité ;
3. surprise ponctuelle ;
4. apprentissage ;
5. diversité.

Si tout est surprenant, le procédé devient prévisible. Si tout est évident, il n'y a pas de jeu. Si les réponses paraissent arbitraires, il n'y a pas d'apprentissage.

---

## 8. Mécaniques à explorer

Le duel n'est qu'une hypothèse. Explore plusieurs mécaniques avant de choisir celles du prototype final.

Pistes :
- **Duel** : laquelle de deux rues est la plus circulée ?
- **Estimation** : estimer un TMJA ou un ordre de grandeur.
- **Classement** : ranger plusieurs rues de la moins à la plus circulée.
- **Rapport** : trafic comparable, x2, x5, x10, etc.
- **Intrus** : identifier la rue dont le trafic réel tranche avec le groupe.
- toute autre mécanique prometteuse que tu inventes.

Teste au moins plusieurs familles. Le POC final devrait conserver au moins deux mécaniques si deux sont réellement convaincantes. Ne conserve pas une mécanique médiocre pour satisfaire artificiellement ce nombre.

Les seuils, ratios, nombres de manches et règles de score sont des paramètres expérimentaux, pas des constantes métier imposées.

---

## 9. Génération de surprise

Cherche à approximer ce qu'un humain pourrait **intuitivement attendre** d'une rue sans consulter son TMJA cible, puis confronte cette attente au TMJA Fluxelo.

Tu peux explorer :
- heuristiques explicables ;
- statistiques ;
- modèles ML simples ;
- caractéristiques OSM et réseau ;
- combinaisons de ces méthodes.

Ne construis pas un modèle complexe s'il n'améliore pas concrètement la sélection des questions.

Évite les validations circulaires : un score de surprise n'est intéressant que s'il représente réellement un décalage plausible entre indices disponibles au joueur et trafic réel.

---

## 10. Joueurs synthétiques et simulations

Construis un banc de test automatique afin de ne pas attendre l'évaluation humaine pour découvrir un game design manifestement mauvais.

Au minimum, envisage plusieurs profils distincts :
- joueur aléatoire ;
- joueur naïf basé sur les indices évidents ;
- joueur réseau exploitant davantage le contexte topologique ;
- joueur expert tentant de prédire le TMJA sans accéder directement à la cible.

Fais jouer plusieurs centaines de questions ou parties si le volume et le temps le permettent.

Recherche :
- mécaniques triviales, où le naïf gagne presque toujours ;
- mécaniques arbitraires, où des joueurs informés ne battent guère le hasard ;
- zone intéressante, où les indices permettent de raisonner mais où demeurent des surprises ;
- cas anormaux battant même l'expert, à inspecter comme possibles problèmes de données/jointure/image/changement ou comme vraies curiosités.

Les bots servent à éliminer les mauvaises directions. Ils ne prouvent pas que le jeu est amusant.

---

## 11. Risque de changement routier

Il n'existe pas actuellement plusieurs millésimes Fluxelo utilisables pour contrôler directement la stabilité du TMJA.

Explore l'historique OpenStreetMap et construis, si techniquement raisonnable, un indicateur de type `change_risk_score`.

Il signifie uniquement : **risque de changement détectable dans les données disponibles**.

Il ne signifie jamais : « cette rue n'a connu aucun projet ».

Signaux possibles : évolution de géométrie, `highway`, `lanes`, `oneway`, `access`, équipements TC/vélo, intersections, connexions structurantes, création récente du tronçon.

Teste les fenêtres temporelles au lieu de supposer qu'une durée arbitraire est optimale.

Pour le jeu final, privilégie fortement les situations à faible risque détecté. Garde les rejets visibles dans le laboratoire si cela aide à comprendre le moteur.

---

## 12. Direction artistique et effet « waouh »

### Direction privilégiée : **Fluxelo Arcade**

Le POC est un jeu, pas une application métier et pas une déclinaison de Fluxelo Studio.

La référence conceptuelle est celle des jeux qui transforment un territoire réel en **terrain de jeu désirable**. On peut emprunter une part de l'énergie visuelle de grands jeux urbains contemporains, y compris GTA VI, mais **sans copier** leur identité, leurs assets, leurs typographies, leurs illustrations, leurs compositions ou leur univers narratif.

L'objectif est plutôt :

> **GeoGuessr × jeu télé premium × Fluxelo**, avec une énergie urbaine contemporaine.

### Grammaire visuelle

Priorise :
- fond sombre, bleu nuit ou quasi noir compatible avec l'univers Fluxelo ;
- blanc cassé pour les informations principales ;
- couleurs Fluxelo disponibles dans les assets du dépôt comme identité dominante ;
- éventuellement **un seul accent pop** corail / magenta / rose chaud pour donner une énergie de jeu ;
- très grands chiffres TMJA au moment de la révélation ;
- photographie Panoramax comme matière visuelle principale ;
- cartes très épurées et désaturées ;
- espace, contraste, échelle et mouvement plutôt qu'accumulation de composants.

Si les assets officiels Fluxelo disponibles dans le dépôt prévoient une palette incompatible avec ces suggestions, respecte d'abord l'identité réelle et adapte l'accent de jeu.

### Ce qu'il faut éviter

Évite absolument une esthétique :
- dashboard métier ;
- SIG desktop ;
- navbar + sidebar + collection de cards génériques ;
- formulaire Bootstrap ;
- tableau de bord analytique ;
- imitation littérale de GTA VI ;
- palmiers, néons Miami, personnages illustrés ou autres références narratives artificielles sans rapport avec le territoire joué.

N'utilise aucune image décorative générée simplement pour « faire jeu ». Les **vraies photos Panoramax et les vraies cartes** doivent porter l'expérience.

### Composition

La photographie doit être grande et dominante. Selon la mécanique, elle peut occuper environ la moitié de l'espace utile ou davantage.

La carte est le second média, pas un widget SIG :
- fond discret ;
- contrôles masqués sauf utilité réelle ;
- tronçon concerné fortement lisible ;
- contexte routier suffisant pour raisonner ;
- comparaison visuelle équitable entre rues.

Le chrome applicatif doit rester minimal.

### Moment de révélation

Le « waouh » doit principalement venir de la **révélation du trafic**, pas d'un écran d'accueil décoratif.

Avant réponse : interface relativement calme.

Après réponse, sur environ 400 à 700 ms si cela reste fluide :
1. le choix se fige ;
2. les TMJA apparaissent avec une hiérarchie typographique forte ;
3. la relation entre les volumes devient immédiatement visible ;
4. un ratio ou une comparaison simple peut apparaître lorsque pertinent ;
5. la rue gagnante / réponse correcte reçoit l'accent visuel ;
6. une courte explication factuelle peut compléter la révélation ;
7. le CTA suivant devient évident.

Une barre, une ligne de trafic, un épaississement cartographique ou une autre visualisation très simple peut matérialiser l'écart. Choisis ce qui fonctionne le mieux après test.

Ne surcharge pas la révélation de confettis, sons ou effets gratuits.

### Accueil

L'accueil doit être extrêmement simple : identité du jeu, promesse, choix du territoire, lancement.

Nom de travail acceptable si aucun meilleur nom n'émerge :

**STREET — a Fluxelo game**

Accroche de travail :

**« Vous connaissez la rue. Connaissez-vous son trafic ? »**

Ces textes sont modifiables si une alternative meilleure apparaît pendant le travail.

### Charte Fluxelo

Utilise seulement les assets de charte disponibles **dans le dépôt ou explicitement fournis**. N'explore pas le PC pour rechercher des éléments de marque.

Sans asset exploitable, construis une direction sobre cohérente avec une marque data/cartographique et note l'absence dans le rapport. N'invente pas un design system complet.

### Niveau de finition attendu

Avant `PM TEST READY` : propre, lisible, cohérent, mais ne dépense pas du temps à perfectionner les détails visuels.

Après le test PM : consacre une partie significative de la dernière passe au rythme, à la composition, à la révélation, aux micro-interactions et à la cohérence graphique.

**Une interaction mémorable vaut mieux que vingt composants polis.**

---

## 13. Architecture

Priorité : simplicité et robustesse.

Cible de démarrage :

```powershell
.\start.ps1
```

Une architecture légère est préférable : Python pour les traitements, serveur local léger, HTML/CSS/JavaScript, Leaflet, JSON/GeoJSON et cache local si utile.

Évite sauf nécessité démontrée : Docker, cloud, authentification, base serveur, architecture distribuée, framework frontend lourd, chaîne de build complexe.

La génération peut nécessiter Internet. Essaie de mettre les ressources utiles en cache afin que la démonstration soit aussi robuste que raisonnablement possible.

---

## 13 bis. Cible de partage Web et frontière public / privé

Le POC doit être conçu dès maintenant pour pouvoir être partagé facilement sur le Web **sans publier automatiquement quoi que ce soit pendant cette mission**.

### Cible privilégiée

L'artefact frontend doit être compatible avec un **Hugging Face Static Space** ou, sans adaptation architecturale majeure, avec un hébergeur statique équivalent tel que Cloudflare Pages.

Ne dépends pas d'un runtime serveur public pour le jeu final. Le frontend publié doit pouvoir fonctionner comme un site statique HTML/CSS/JavaScript, éventuellement issu d'un build local.

La mission inclut la **préparation à la publication**, jamais la publication elle-même.

**Interdiction explicite :** ne crée pas de compte, ne pousse pas vers Hugging Face, Cloudflare ou un autre hébergeur, ne crée pas de Space/site distant et ne rends aucune URL publique sans instruction explicite ultérieure du PM.

### Séparation impérative : générateur privé / jeu publiable

Maintiens deux périmètres clairement séparés.

#### Générateur privé
Peut contenir ou utiliser :
- GeoPackage Fluxelo complet ;
- données intermédiaires détaillées ;
- enrichissements OSM ;
- accès Avatar éventuel ;
- logique de sélection ;
- scores internes ;
- diagnostics ;
- expériences et joueurs synthétiques ;
- caches privés nécessaires à la génération.

Tout cela reste local et ne doit jamais être copié implicitement dans l'artefact publiable.

#### Artefact publiable `dist/`
Produis un dossier racine :

```text
/dist/
```

Il doit être considéré comme **entièrement public, téléchargeable et inspectable par n'importe qui**.

Il ne doit contenir que ce qui est strictement nécessaire pour jouer :
- HTML/CSS/JavaScript et assets frontend ;
- les seules rues/questions effectivement retenues ;
- les seules géométries cartographiques nécessaires, simplifiées si pertinent ;
- les seules références/images Panoramax nécessaires et redistribuables conformément aux modalités applicables ;
- métadonnées minimales utiles au jeu ;
- TMJA volontairement dégradés conformément à la règle ci-dessous.

Aucune sécurité ne doit reposer sur le fait qu'une information n'est pas affichée dans l'UI. **Si une donnée se trouve dans `dist/`, considère qu'elle est publique.**

### Protection des données Fluxelo

Ne place jamais dans `dist/` :
- le GeoPackage source ;
- un extrait large du réseau ;
- les TMJA précis internes ;
- des attributs Fluxelo inutiles au jeu ;
- des données pour des rues qui ne participent pas au corpus publié ;
- des scores ou diagnostics internes permettant de reconstruire inutilement la base ;
- des clés API, tokens, credentials, URLs privées ou secrets ;
- un endpoint ou mécanisme permettant de requêter dynamiquement Fluxelo ou Avatar.

Pour les valeurs TMJA affichées dans le jeu, crée une transformation de publication explicite et centralisée.

Objectif : conserver l'intérêt pédagogique et la mécanique sans transformer le site statique en extracteur de données Fluxelo.

Point de départ recommandé à tester :
- arrondir les TMJA publiés à un ordre de grandeur suffisamment grossier, par exemple au millier de véhicules/jour lorsque cela ne casse pas la question ;
- préférer des classes ou ordres de grandeur pour les mécaniques qui n'exigent pas de valeur absolue ;
- ne publier le TMJA dégradé que pour les rues réellement présentes dans les questions.

Le choix précis du niveau d'arrondi est un paramètre de conception : vérifie qu'il protège la précision interne tout en conservant les écarts et surprises essentiels au jeu. Documente la règle finale dans `POC_REPORT.md`.

### Compatibilité Hugging Face Static Space

Prépare `dist/` de façon à pouvoir être servi directement comme site statique.

Ajoute également un dossier ou fichier de préparation au déploiement, sans credentials et sans automatisation distante, par exemple :

```text
/deployment/huggingface/README.md
/deployment/huggingface/README.space-template.md
```

Le template doit documenter la configuration minimale attendue d'un Static Space (`sdk: static`) et indiquer quel contenu de `dist/` publier. Tu peux proposer un build step uniquement si l'architecture choisie l'exige réellement.

Prévois aussi dans `DEPLOYMENT.md` une procédure générique permettant de servir exactement le même `dist/` sur un hébergeur statique équivalent.

### Vérification avant fin de mission

Ajoute un contrôle local reproductible, par script si raisonnable, qui inspecte `dist/` et cherche au minimum :
- extensions interdites (`.gpkg`, bases locales, dumps, etc.) ;
- secrets évidents ;
- fichiers de données anormalement larges ;
- présence accidentelle de données candidates non utilisées ;
- valeurs TMJA non dégradées si elles peuvent être comparées à la source.

Le contrôle doit échouer clairement si une fuite évidente est détectée.

Fais ensuite fonctionner localement le jeu **à partir de `dist/`**, afin de vérifier que l'artefact publiable est autonome.

### Publication hors scope

À la fin de la journée, le résultat attendu est :

> **publish-ready, not published**

La décision de rendre le jeu accessible publiquement appartient au PM après inspection de `dist/`.

---

## 14. Deux faces du POC

### A. Le jeu
Simple, visuel, ludique, démontrable.

### B. Le laboratoire / diagnostic
Peut être beaucoup plus brut. Il doit permettre de comprendre :
- candidats retenus et rejetés ;
- motifs ;
- TMJA ;
- tags OSM ;
- photographie et date ;
- risque de changement ;
- potentiel de surprise ;
- résultats des joueurs synthétiques ;
- distributions ;
- mécaniques testées.

Ne surinvestis pas l'UI du laboratoire.

---

## 15. Organisation autonome et incréments

Tu es libre d'organiser ton travail, mais tu dois rendre ta progression observable sans interrompre le PM.

Crée dès le démarrage :

`PROGRESS.md`

Il s'agit d'un **journal de pilotage vivant**, pas d'un compte rendu exhaustif.

### Mise à jour obligatoire
Actualise ce fichier :
- au démarrage ;
- environ toutes les **30 minutes de travail effectif** ;
- à chaque changement majeur de direction ;
- immédiatement si un blocage menace l'atterrissage final ;
- à la fin de la mission.

Si tu es au milieu d'une opération longue, ne l'interromps pas artificiellement juste pour respecter exactement 30 minutes : mets à jour le journal au prochain point sûr. L'objectif est une cadence d'environ une demi-heure.

### En tête de `PROGRESS.md`, maintiens toujours un état courant

```markdown
# Progress

Dernière mise à jour : YYYY-MM-DD HH:MM
Statut global : GREEN | AMBER | RED
Phase actuelle : ...
Progression estimée : ... %
Atterrissage visé : HH:MM
Confiance sur l'atterrissage : haute | moyenne | faible
Prototype jouable maintenant : oui | non | partiellement
Commande de lancement : ...

## Maintenant
- ...

## Prochain incrément
- ...

## Risques / blocages
- ...
```

`Atterrissage visé` signifie : heure à laquelle tu prévois d'avoir un POC **démontrable et stoppable**, pas l'heure à laquelle tout ce que tu pourrais imaginer sera terminé.

Réestime-la honnêtement si nécessaire.

### Journal append-only
Après cet état courant, ajoute à chaque checkpoint une entrée courte :

```markdown
## Checkpoint HH:MM
Fait :
- ...

Constat / apprentissage :
- ...

Décision :
- ...

Prochain résultat observable :
- ...

ETA prochain résultat : HH:MM
Risque principal : ...
```

Ne remplis pas le journal de détails de code ordinaires. Il doit permettre au PM d'ouvrir un seul fichier et de comprendre en moins d'une minute :
- où tu en es ;
- ce qui fonctionne déjà ;
- ce que tu viens d'apprendre ;
- ce que tu vas rendre fonctionnel ensuite ;
- si tu es en train de dériver ;
- quand tu penses pouvoir atterrir.

---

## 16. Jalons logiques attendus

Tu peux les réorganiser si les découvertes le justifient, mais produis une progression de ce type :

### Incrément 0 — Reconnaissance
**Résultat observable :** schéma des données compris, territoire identifié, premières sections inspectées, risques techniques listés.

Timebox indicatif : 30 à 60 min.

### Incrément 1 — Première rue complète
**Résultat observable :** au moins une vraie section Fluxelo reliée correctement à son TMJA deux sens, son nom/contexte OSM, une photo Panoramax valide et une carte.

C'est le premier vertical slice data. Obtiens-le tôt.

### Incrément 2 — Corpus généré
**Résultat observable :** plusieurs dizaines de candidats exploitables, filtres documentés, premiers scores/analyses, rejets compréhensibles.

### Incrément 3 — Jeu minimal jouable
**Résultat observable :** `start.ps1` permet déjà de jouer une mécanique de bout en bout, même avec une UI brute.

À partir de là, protège constamment cet état fonctionnel.

### Incrément 4 — PM TEST READY
**Résultat observable :** un premier démonstrateur humain est jouable sur de vraies situations, avec au moins une mécanique complète et si possible une seconde. `PROGRESS.md` indique `PM TEST READY`, la commande de lancement et les trois incertitudes à tester.

C'est un **hold point humain**, mais pas un arrêt du travail : en attendant le retour, n'engage que des améliorations à faible risque.

### Incrément 5 — Expérimentation ciblée / retour PM
**Résultat observable :** les mécaniques et stratégies de sélection les plus prometteuses sont comparées à l'aide de simulations raisonnables et surtout du retour humain lorsqu'il est disponible. Les questions médiocres sont filtrées.

### Incrément 6 — Démo et polish
**Résultat observable :** meilleure mécanique consolidée, photo + carte + nom + révélation forte, identité « Fluxelo Arcade », micro-interactions maîtrisées, deuxième territoire seulement si cela ne fragilise pas le cœur.

### Incrément 7 — Atterrissage
**Résultat observable :** lancement robuste, README, diagnostic accessible, rapport final, partie complète vérifiée et problèmes bloquants nettoyés.

Ces jalons ne sont pas des invitations à interrompre le PM. Ils servent à éviter un tunnel de développement et à préserver un artefact démontrable tout au long de la journée.

---

## 17. Gestion du temps et règle d'atterrissage

La mission est bornée à **une journée maximum**.

Le premier objectif temporel n'est pas « tout explorer » : c'est **PM TEST READY**.

### Cible
- viser un démonstrateur humain en **3 h 30 à 5 h environ**, selon les difficultés réelles des données et API ;
- idéalement être testable avant **60–65 % du temps disponible** ;
- conserver ensuite **60 à 90 minutes** pour intégrer le retour humain et polir l'expérience.

Ces durées sont des caps de pilotage, pas des deadlines absurdes. Si elles dérivent, mets immédiatement à jour l'ETA dans `PROGRESS.md` et réduis le périmètre.

### Si l'atterrissage est menacé
Réduis dans cet ordre :
1. sophistication des bots ;
2. profondeur de l'historique OSM ;
3. deuxième territoire ;
4. deuxième mécanique ;
5. sophistication du laboratoire.

Ne sacrifie qu'en dernier :
- vraies données ;
- photo + carte + nom ;
- une mécanique complète ;
- révélation ;
- `start.ps1` ;
- possibilité pour le PM de jouer.

Au plus tard à **90 % du temps disponible** :
- aucune nouvelle fonctionnalité substantielle ;
- sécurise `start.ps1` ;
- joue toi-même une partie complète ;
- corrige les bugs bloquants ;
- finalise `README.md`, `PROGRESS.md` et `POC_REPORT.md`.

Un POC imparfait qui démarre et se joue est préférable à quatre expériences inachevées.

---

## 18. Politique d'interaction avec le PM

Ne demande pas d'arbitrage sur :
- seuil précis ;
- ratio ;
- nombre de manches ;
- niveau de zoom ;
- librairie ;
- mécanique entre plusieurs options raisonnables ;
- choix esthétiques mineurs ;
- pondération ;
- détails de structure interne.

Contacte le PM uniquement si :
1. une donnée ou un accès indispensable est réellement absent ;
2. l'interprétation du TMJA reste ambiguë après inspection sérieuse ;
3. une action nécessaire sortirait du périmètre machine autorisé ci-dessus ;
4. plusieurs voies raisonnables ont échoué et le POC entier est bloqué.

Avant de poser une question : **« Puis-je adopter une hypothèse réversible, la documenter et avancer ? »** Si oui, avance.

---

## 19. À ne pas construire

Pas de :
- compte utilisateur ;
- authentification ;
- multijoueur réseau ;
- leaderboard persistant ;
- partage social ;
- back-office industriel ;
- mobile natif ;
- analytics produit ;
- Google Street View ;
- déploiement cloud ;
- architecture scalable ;
- design system complet ;
- sons sophistiqués ;
- gamification périphérique complexe.

Ne construis que ce qui aide à savoir si le jeu TMJA peut être réellement bon.

---

## 20. Définition du done

### Fonctionnel
- `start.ps1` lance le POC ;
- après lancement, aucune manipulation technique n'est nécessaire ;
- vraies données ;
- photo + carte ;
- au moins une partie complète jouable ;
- le même jeu fonctionne directement depuis `dist/` comme artefact statique ;
- `dist/` passe le contrôle local de non-exposition des données ;
- aucun déploiement distant n'a été effectué.

### Contenu
- Villefranche-sur-Saône et/ou Métropole de Lyon réellement exploitable ;
- rues sélectionnées majoritairement automatiquement ;
- filtrage des cas problématiques ;
- variété ;
- vraies surprises ponctuelles.

### Game design
- plusieurs mécaniques réellement expérimentées ;
- meilleures conservées ;
- joueurs synthétiques utilisés pour challenger les choix ;
- paramètres issus d'expérimentations plutôt que figés arbitrairement.

### UX
- compréhension immédiate ;
- interface non cassée ;
- codes Fluxelo légers si assets disponibles ;
- révélation satisfaisante ;
- au moins un moment visuellement mémorable.

### Diagnostic
Il est possible de comprendre pourquoi des situations ont été retenues/rejetées, les limites de la surprise automatique et le risque de changement détecté.

---

## 21. Test ultime

Les métriques ne décident pas seules du succès.

Le POC doit permettre au PM de jouer 10 à 15 minutes et d'avoir spontanément plusieurs réactions du type :

- « J'aurais dit l'autre. »
- « Sérieusement, autant ici ? »
- « Avec la carte, je comprends mieux. »
- « Je commence à voir le truc. »
- « Encore une. »

La dernière réaction est particulièrement importante.

---

## 22. Livrables finaux

Le dépôt doit notamment contenir :

```text
/start.ps1
/README.md
/PROGRESS.md
/POC_REPORT.md
/DEPLOYMENT.md
/dist/...
/deployment/huggingface/...
/app/...
/data/...
/cache/...       # si pertinent
/scripts/...
/experiments/... # si pertinent
```

`POC_REPORT.md` doit être bref et décisionnel :

1. ce qui fonctionne ;
2. ce qui a été essayé ;
3. ce qui a été abandonné et pourquoi ;
4. résultats utiles des simulations ;
5. limites principales : Fluxelo, jointure OSM, Panoramax, fraîcheur, changements, génération de surprise ;
6. dix meilleures situations trouvées si disponibles ;
7. avis franc : **GO / GO sous conditions / NO-GO**, cinq arguments maximum ;
8. si GO, les trois prochains incréments à plus forte valeur.

---

## 23. Principe directeur

En cas d'arbitrage :

- sophistication technique vs expérience testable → **expérience testable** ;
- quantité vs qualité → **qualité** ;
- architecture parfaite vs prototype jouable → **prototype jouable** ;
- corpus vs découverte solide issue des données → **suis la découverte, documente-la** ;
- exploration supplémentaire vs atterrissage menacé → **atterris**.

À la fin de la journée, nous préférons un prototype un peu mal branlé, mais réel, surprenant et démontrable, à un excellent chantier inachevé.
