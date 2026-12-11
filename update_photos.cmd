@echo off
REM STREET - evolution des photos d'un territoire publie (voir AJOUTER_VILLE.md)
REM
REM Usage : update_photos.cmd <slug> [options]
REM
REM Modes (un seul a la fois) :
REM   (defaut)        moisson + qualite + republication complete
REM   --sync          reconcilie index + dist\<slug>\photos\ (suppressees a la main) ;
REM                   bannit et republie automatiquement si des photos ont saute
REM   --export        exporte les photos dans lab\review_photos\<slug>\ (+ index.html) puis s'arrete
REM   --apply <dir>   applique les suppressions faites dans l'export <dir>, puis chaine complete
REM   --no-publish    s'arrete apres le juge qualite (pas de republication dist\)
REM
REM Options de moisson :
REM   --communes "Grenoble" ^| 38185,38102   perimetre de moisson (noms et/ou codes INSEE ;
REM                                        le contour est construit auto via geo.api.gouv.fr)
REM   --target N      cible de sections a photo qualite DANS le perimetre (defaut : bareme pop)
REM   --pop N         population -> cible auto (<=150k:30, <=250k:40, >250k:50)
REM   --dist M        distance max photo<->troncon (defaut 15)
REM   --max-cand N    photos candidates par section (defaut 2)
REM   --margin N      marge au-dela de --target (defaut : proportionnelle a la cible)
REM   --limit N       borne de test (ex. --limit 20)
REM   --seuil F       score qualite minimal (defaut 0.45)
REM   --refetch       reessaie aussi les sections deja traitees (candidats inedits)
REM   --train <slug>  territoire d'entrainement du modele d'attente
REM
REM Exemples :
REM   update_photos.cmd grenoble-alpes-metropole --communes "Grenoble" --target 40
REM   update_photos.cmd grenoble-alpes-metropole --export
REM   REM ... supprimer des .jpg dans lab\review_photos\grenoble-alpes-metropole\ ...
REM   update_photos.cmd grenoble-alpes-metropole --apply lab\review_photos\grenoble-alpes-metropole
REM   update_photos.cmd grenoble-alpes-metropole --sync
REM
REM A la fin de chaque run : rapport photos validees / rues / paires par territoire.
cd /d "%~dp0"
".venv\Scripts\python.exe" "scripts\update_photos.py" %*
echo.
echo === Bilan ci-dessus — la fenetre reste ouverte, appuie sur une touche ===
pause
