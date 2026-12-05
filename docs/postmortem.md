# Postmortem : dérive de la semaine 2

*Analyse sans recherche de coupable. Document généré depuis les rapports JSON ; dates du scénario simulées.*

## Résumé
Le lot de la semaine 2 (traité le 2026-12-08) diffère nettement du lot stable : 2 variables sur
21 dérivent (LIMIT_BAL, PAY_0). Une fois les labels disponibles (2026-12-15), le champion B (version 2) se révèle
**dégradé** : précision 0,318, coût par client 0,628 contre 0,561 sur le test
(11,9 % de plus). La décision retenue est **RETRAIN** ; le ré-entraînement n'apporte pas de gain suffisant
(verdict `INSUFFICIENT`) : le champion reste en place.

## Impact
- Le modèle prédit 52,7 % de défauts alors que la réalité est de 22,1 % : il **sur-alerte**.
- Par rapport à la semaine stable, 413 fausses alertes supplémentaires sur 3000 clients.
- Le recall reste bon (0,757) : les défauts réels ne sont pas davantage manqués.
- Côté service, le scénario dégradé a refusé 23,2 % des requêtes (422) avec un statut `ALERT`.

## Détection
- La dérive est détectée **sans labels** le jour du traitement du lot (2026-12-08), par le PSI de `drift_report.json`.
- La performance n'est mesurable qu'à l'arrivée des labels, soit 7 jours plus tard (simulé).

## Cause
**Non établie.** Le scénario simule un ralentissement économique : retards de paiement en hausse (`PAY_0`) et limites de crédit
réduites (`LIMIT_BAL`). Les labels, eux, n'ont pas changé : seules les entrées ont été modifiées. Sur des données réelles,
il faudrait déterminer si la population, le produit ou la qualité des données amont a changé.

## Ce qui a bien fonctionné
- Le lot stable ne déclenche aucune alerte (contrôle négatif) : la détection ne crie pas au loup.
- La règle « au moins 2 variables » a transformé deux dérives en une alerte unique et lisible.
- La décision est **traçable** : `action.json` contient la règle retenue, les preuves disponibles et manquantes.
- Le rollback a été écarté sur preuve : la version précédente fait moins bien sur ce lot (coût 0,722).
- Le ré-entraînement a été évalué sur un contrôle jamais vu, et non promu faute de gain.

## Ce qui a moins bien fonctionné
- Les labels arrivent 7 jours après la dérive : pendant ce délai, le modèle sur-alerte sans qu'on puisse le mesurer.
- Un seul lot étiqueté, sans intervalle de confiance : la règle de coût (+11,9 %) est proche de son seuil.
- Le ré-entraînement ne corrige pas la sur-alerte : le problème vient des entrées, pas de la relation apprise.

## Actions
| Action | Responsable | Statut | Preuve |
|---|---|---|---|
| Ré-entraîner avec les labels de la semaine 2 | Akram AL OUMAMI | Fait : gain 0,007, verdict INSUFFICIENT | `retraining_result.json` |
| Ne pas promouvoir D (politique de release) | Akram AL OUMAMI | Fait : KEEP_CHAMPION | `promotion_decision.json` |
| Enquêter sur la qualité des données amont (`PAY_0`, `LIMIT_BAL`) | Akram AL OUMAMI | À faire | à réévaluer : Au prochain lot étiqueté après l'action, ou au plus tard le 2026-12-22 (dates simulées) |
| Réduire le délai d'obtention des labels ou ajouter un indicateur avancé | Akram AL OUMAMI | À étudier | : |
| Disposer de plusieurs lots étiquetés avant de fixer les seuils | Akram AL OUMAMI | À étudier | : |

## Condition de réévaluation
Au prochain lot étiqueté après l'action, ou au plus tard le 2026-12-22 (dates simulées)

## Chiffres clés
| | Test | Semaine 1 | Semaine 2 |
|---|---|---|---|
| Précision | 0,406 | 0,416 | 0,318 |
| Coût par client | 0,561 | 0,539 | 0,628 |
| Défauts prédits | — | 38,0 % | 52,7 % |
