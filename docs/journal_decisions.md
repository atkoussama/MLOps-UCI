# Journal de décisions

| ID | Date | Décision | Alternative écartée | Raison |
|---|---|---|---|---|
| D1 | 2026-11-29 | Cas : défaut de paiement (UCI 350) | Maintenance prédictive du TP | Cas différent du TP, décision claire, jeu public et petit |
| D2 | 2026-11-29 | Exclure `SEX` et `MARRIAGE` ; garder `AGE` et `EDUCATION` | Utiliser les 23 variables | Limiter le risque d'équité ; `AGE` et `EDUCATION` gardés comme signaux possibles, à surveiller |
| D3 | 2026-11-29 | Coûts FN = 5, FP = 1 (hypothèses) | Coûts égaux | Un défaut manqué coûte plus qu'une relance inutile |
| D4 | 2026-11-29 | A : logistique ; B : random forest ; C : logistique très contrainte | Deep learning | Modèles proportionnés, entraînables en quelques minutes |
| D5 | 2026-11-29 | Seuil choisi par le coût sur une validation distincte | Seuil fixe 0,5 ou choisi sur le test | 0,5 ignore les coûts ; choisir sur le test serait une fuite |
| D6 | 2026-11-29 | Données commitées dans Git, empreintes tracées par DVC (`dvc.lock`) | Stockage distant DVC | Clone propre utilisable sans serveur ; jeu petit |
| D7 | 2026-11-29 | Dérive simulée en semaine 2 : `PAY_0` augmenté de 0 à 2, `LIMIT_BAL` réduit de 30 % | Attendre une dérive réelle | Aucune production réelle ; scénario « ralentissement économique » |
