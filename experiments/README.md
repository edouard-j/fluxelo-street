# experiments/ — sondes de discovery (non maintenues)

Ces scripts sont des **sondes one-shot** de la phase d'exploration initiale
du POC (inspection du GeoPackage Fluxelo, jointures, couverture Panoramax,
recadrage 360, modèle d'attente, etc.). Ils sont conservés pour la
traçabilité et la reproductibilité des décisions de game design — ils ne
sont **pas** du pipeline de production et ne sont pas maintenus.

- Le pipeline actuel vit dans `scripts/` (voir `README.md` et
  `CONTRIBUTING.md`).
- `experiments/discovery/NN_*.py` : numérotés dans l'ordre chronologique.
- Ils attendent un `.venv` avec les mêmes dépendances que `scripts/` et
  les données sources (`data_fluxelo/`, `tmja_rhone/`, `cache/`) — ils ne
  fonctionnent donc que sur l'instance du mainteneur.
- `panolib.py` a été dédupliqué : les sondes importent désormais
  `scripts/panolib.py` (version de référence).
