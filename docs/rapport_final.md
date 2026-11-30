# Rapport final : risque de défaut de paiement

## 1. Besoin métier
Voir [cadrage métier](cadrage_metier.md).

## 2. Données et protocole
UCI 350, 30 000 clients. Pool de 6 000 clients réservé. Sur les 24 000 restants : 15 360 pour
l'entraînement, 3 840 pour la validation (choix du seuil), 4 800 pour le test.
Voir le [dictionnaire](dictionnaire_donnees.md).

## 3. Modèles et résultats (test)

| Modèle | Seuil | Recall | Précision | F1 | Coût par client | Gate |
|---|---|---|---|---|---|---|
| Personne ne fait défaut | - | 0 | 0 | 0 | 1,106 | - |
| A : régression logistique | 0,22 | 0,646 | 0,376 | 0,475 | 0,629 | ACCEPT |
| B : random forest | 0,18 | 0,697 | 0,406 | 0,513 | 0,561 | ACCEPT |
| C : logistique très contrainte | 0,23 | 0,437 | 0,580 | 0,498 | 0,693 | REJECT |

A est le champion initial ; B reste disponible comme challenger.

## 4. Chaîne MLOps
Validation Pandera, pipeline DVC, suivi et registre MLflow, quality gate, API FastAPI, image Docker
non-root et CI GitHub Actions.

## 5. Innovation
Seuil de décision choisi par le coût sur une validation distincte (D5, D8). Pour A, le coût par
client sur le test passe de 0,862 (seuil 0,5) à 0,629, et le recall de 0,242 à 0,646. La précision
et l'accuracy baissent. Limite : une seule validation.

## 6. Limites et simulations
- Données de 2005 à Taïwan : pas un modèle de crédit réel.
- Coûts FN = 5 et FP = 1 : hypothèses.
- Dérive de la semaine 2 et date des labels : **simulées**.
- Seuils du quality gate fixés après lecture des résultats du test (D9).
- Aucune évaluation d'équité réalisée ; `AGE` et `EDUCATION` restent des variables sensibles.
- Le modèle est embarqué dans l'image : une promotion exige une reconstruction (D10).
- Latence de l'API : objectif de 500 ms non mesuré.

## 7. Observabilité et cycle de vie
À compléter (partie « exploiter »).

## 8. Questions de soutenance
1. Pourquoi un test vert ne suffit-il pas à accepter un modèle ?
Un test vert montre seulement que le programme fonctionne. Il ne montre pas que le modèle est bon. C'est le quality gate qui compare les résultats à des seuils. Par exemple, le modèle C est rejeté car son recall est trop faible.
2. Que protège Pydantic ?
Pydantic protège l'API et le modèle contre les mauvaises données. Il vérifie les champs avant la prédiction. Si un champ est inconnu, manquant ou hors limites, l'API répond avec une erreur 422.
3. Pourquoi `model.joblib` n'est-il pas un contrat de service ?
Le fichier model.joblib contient le modèle, mais il ne décrit pas clairement comment l'utiliser. Il n'indique pas les valeurs autorisées ni la forme des réponses. C'est l'API et le fichier openapi.json qui définissent ces règles.
4. Que ne garantit pas Docker ?
Docker aide à lancer l'application de la même façon sur différentes machines. Mais il ne garantit pas que le modèle est bon ou juste. Il ne garantit pas non plus que les prédictions resteront correctes si les données changent.

## 9. Contributions et outils utilisés
À compléter, en respectant les règles de l'école.
