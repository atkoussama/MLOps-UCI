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
