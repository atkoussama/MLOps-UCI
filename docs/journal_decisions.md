# Journal de décisions

| ID | Date | Décision | Alternative écartée | Raison |
|---|---|---|---|---|
| D1 | 2026-11-27 | Cas : défaut de paiement (UCI 350) | Maintenance prédictive du TP | Cas différent du TP, décision claire, jeu public et petit |
| D2 | 2026-11-27 | Exclure `SEX` et `MARRIAGE` ; garder `AGE` et `EDUCATION` | Utiliser les 23 variables | Limiter le risque d'équité ; `AGE` et `EDUCATION` gardés comme signaux possibles, à surveiller |
| D3 | 2026-11-28 | Coûts FN = 5, FP = 1 (hypothèses) | Coûts égaux | Un défaut manqué coûte plus qu'une relance inutile |
| D4 | 2026-11-28 | A : logistique ; B : random forest ; C : logistique très contrainte | Deep learning | Modèles proportionnés, entraînables en quelques minutes |
| D5 | 2026-11-28 | Seuil choisi par le coût sur une validation distincte | Seuil fixe 0,5 ou choisi sur le test | 0,5 ignore les coûts ; choisir sur le test serait une fuite |
| D6 | 2026-11-29 | Données commitées dans Git, empreintes tracées par DVC (`dvc.lock`) | Stockage distant DVC | Clone propre utilisable sans serveur ; jeu petit |
| D7 | 2026-11-29 | Dérive simulée en semaine 2 : `PAY_0` augmenté de 0 à 2, `LIMIT_BAL` réduit de 30 % | Attendre une dérive réelle | Aucune production réelle ; scénario « ralentissement économique » |
| D8 | 2026-11-29 | Seuil retenu pour A : 0,22 (coût minimal sur 3 840 lignes de validation). Coût par client sur le test : 0,629, contre 0,862 au seuil 0,5 et 1,106 pour la baseline | Seuil 0,5 | Recall de 0,242 à 0,646 ; précision et accuracy baissent. Limite : validation unique, estimation bruitée |
| D9 | 2026-11-29 | Quality gate sur le test : recall >= 0,60 ; précision >= 0,33 ; F1 >= 0,44 ; gain de F1 >= 0,40 ; coût par client <= 0,68 | Reprendre les seuils des TP | Marge sous les résultats de A ; recall et coût écartent C. Limite : seuils fixés après lecture des résultats du test |
| D10 | 2026-11-30 | Le modèle est embarqué dans l'image (`serving/bundle`) ; en local sans Docker, l'API charge l'alias `champion` | Conteneur connecté au MLflow de la machine | Image autonome et testable en CI. Limite : une promotion ou un rollback exige de reconstruire l'image |
| D11 | 2026-12-01 | Registre MLflow reconstruit depuis `candidates/*/model.joblib` (le manifeste de P1 pointait vers son MLflow local) | Copier `mlflow.db` ; ré-entraîner | `mlflow.db` n'est pas versionné ; modèle, SHA-256 et décision du gate le sont. Modèle identique, empreinte vérifiée |
| D12 | 2026-12-01 | Éligibilité plus stricte que le gate (recall >= 0,60 ; F1 >= 0,46 ; coût <= 0,66 ; latence p95 <= 100 ms), puis promotion si gain de coût >= 0,02 et recall non dégradé de plus de 0,01 | Promouvoir dès que le gate passe ; classer par F1 | Le gate donne le droit d'exister, l'éligibilité le droit d'être servi ; le coût reflète le compromis FN = 5 / FP = 1 (D3). Limite : seuils fixés après lecture de A et B ; latence dépendante de la machine |
| D13 | 2026-12-01 | Validation humaine obligatoire pour promouvoir et revenir en arrière (APPROVER, REASON) | Promotion automatique | Responsable identifié et motif archivé. Limite : un nom saisi, sans authentification |
| D14 | 2026-12-01 | Alias `previous` et `rolled_back`, historique `release_history.jsonl`, aucune version supprimée | Supprimer la version retirée | Rollback immédiat et audit complet. Limite : journal local non signé |
| D15 | 2026-12-01 | Après chaque promotion ou rollback : `make bundle`, `make docker-build`, puis `make verify-release` | Image connectée au MLflow de la machine | Cohérent avec D10 ; la vérification compare `/model-info` au manifeste de release |
