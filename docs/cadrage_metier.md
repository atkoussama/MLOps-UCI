# Cadrage métier : risque de défaut de paiement sur carte de crédit

## 1. Bénéficiaire
L'équipe risque d'une banque émettrice de cartes de crédit.

## 2. Décision
Pour chaque client, avant l'échéance suivante : déclencher ou non une **action préventive**
(relance, révision de la limite).

Le modèle fournit une probabilité de défaut. Il aide la décision, il ne la remplace pas : un
analyste valide toute action défavorable au client.

| Sortie du modèle | Action proposée |
|---|---|
| probabilité ≥ seuil | client signalé à l'équipe risque |
| probabilité < seuil | aucune action |

## 3. Cible
`default_next_month` : 1 si le client fait défaut le mois suivant, 0 sinon (horizon : 1 mois).
Classification binaire.

## 4. Données
Jeu public UCI « Default of Credit Card Clients » (identifiant 350) : 30 000 clients à Taïwan,
23 variables (limite de crédit, profil, historique de paiement, factures et paiements d'avril à
septembre 2005). Le dictionnaire de données sera produit en P1.2.

## 5. Métrique et critères de succès
- **Métrique principale** : recall sur la classe « défaut ».
- **Garde-fou** : F1 minimal, pour éviter de signaler presque tout le monde.
- **Baseline** : « personne ne fait défaut ».
- Environ 22 % des clients font défaut. La baseline atteint donc environ 78 % d'accuracy avec un
  recall nul : l'accuracy seule serait trompeuse.
- Les seuils chiffrés d'acceptation seront fixés en P1.4, avec une marge, dans
  `configs/quality_gate.yaml`.

## 6. Coût des erreurs (hypothèses, sans unité monétaire)

| Erreur | Conséquence | Coût |
|---|---|---|
| Faux négatif | défaut non anticipé, perte financière | 5 |
| Faux positif | relance inutile, gêne pour le client | 1 |

Coût total = 5 × FN + 1 × FP. Si les probabilités sont bien calibrées, le seuil théorique est
FP / (FP + FN) = 1/6 ≈ 0,17. Le seuil réel sera choisi sur une validation distincte du test.

## 7. Contraintes (objectifs, à mesurer)
- Entraînement local en quelques minutes, sans deep learning.
- Réponse de l'API visée : moins de 500 ms par client en local.
- Explicabilité : privilégier un modèle que l'on peut justifier devant l'équipe risque.
- Données publiques sans identité directe des clients.

## 8. Risques

| Risque | Réponse prévue |
|---|---|
| Classes déséquilibrées | recall, F1, coût et baseline plutôt que l'accuracy seule |
| Fuite de données | découpage avant tout ajustement, préprocesseur ajusté sur le train |
| Équité (variables sensibles) | `SEX` et `MARRIAGE` exclus ; `AGE` et `EDUCATION` conservés et signalés |
| Biais indirect | exclure une variable ne garantit pas l'équité (variables corrélées) |
| Dérive | surveillance des entrées et des prédictions |
| Labels différés | le résultat réel n'est connu qu'un mois plus tard |

## 9. Limites et simulations
- Données de 2005, à Taïwan : support pédagogique, **pas un modèle de crédit réel**.
- La dérive de la semaine 2 et les labels différés seront **simulés**.
- Les coûts 5 et 1 sont des hypothèses, non mesurées auprès d'une banque.
- Aucune évaluation d'équité n'a été réalisée à ce stade.

## 10. Modèles candidats
- **A** : régression logistique.
- **B** : random forest.
- **C** : régression logistique très contrainte, volontairement inférieure (cas de rejet).
