# Matrice des preuves

Chaque ligne relie une exigence à un fichier, une commande, un résultat et une capture.

| # | Exigence (livrable) | Fichier | Commande | Résultat attendu | Capture |
|---|---|---|---|---|---|
| 1 | Dépôt reproductible, installation, commande unique | `README.md`, `Makefile`, `uv.lock` | `make install && make pipeline` | pipeline terminé, décision `ACCEPT` | [01](captures/p1-01-install-doctor.png) |
| 2a | Données, schéma, protocole, empreintes | `docs/dictionnaire_donnees.md`, `reports/data_profile.json` | `make data` (une seule fois) | 24 000 / 6 000 / 3 000 lignes | [02](captures/p1-02-donnees-tailles.png) |
| 2b | Paramètres, métriques, artefacts, absence de fuite | `configs/train.yaml`, `candidates/` | `make fit-proof`, `make train` | 15 360 lignes au fit, run `Finished` | [03](captures/p1-03-fit-sans-fuite.png), [04](captures/p1-04-mlflow-run.png) |
| 2c | Reproductibilité | `reports/compare_AB.json` | `make compare` | `identical: true` | [05](captures/p1-05-compare-ab.png) |
| 3a | Qualité : cas nominal | `reports/scenarios/accept/`, `configs/quality_gate.yaml` | `make pipeline` | `ACCEPT` | [07](captures/p1-07-tests-verts.png), [09](captures/p1-09-gate-accept.png) |
| 3b | Qualité : cas d'échec | `reports/scenarios/reject/`, `data/external/` | validation du fichier invalide, seuil durci | `FAILED` et `REJECT` | [06](captures/p1-06-validation-invalide.png), [08](captures/p1-08-test-rouge.png), [10](captures/p1-10-gate-reject.png) |
| 4a | Contrat d'API, tests, versionnement | `contracts/openapi.json`, `tests/test_api.py` | `make register-initial`, `make serve` | 200 puis 422, alias `champion` | [11](captures/p1-11-api-health-modelinfo.png), [12](captures/p1-12-api-422.png) |
| 4b | Packaging et CI | `Dockerfile`, `.github/workflows/mlops-ci.yml` | `make docker-smoke` | conteneur non-root, CI verte, échec bloquant | [13](captures/p1-13-docker-smoke.png), [14](captures/p1-14-ci-verte.png), [15](captures/p1-15-ci-echec.png) |
| 5 | Observabilité et dérive | à compléter (partie « exploiter ») | | | |
| 6 | Cycle de vie, feedback, rollback | à compléter (partie « exploiter ») | | | |
| 7 | Rapport et dossier de preuves | `docs/rapport_final.md`, ce fichier | | | |
