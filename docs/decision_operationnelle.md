# Performance différée et décision opérationnelle

Partie P2.4. La dérive (P2.3) dit que les entrées ont changé ; les **labels différés** disent si le modèle s'est réellement dégradé ; `action.json` transforme les deux signaux en une décision.

## Ordre des preuves

1. `make monitor` : rapport de dérive **sans labels**, archivé dans Git (commit) avant la suite.
2. `make performance-week2` : révèle les labels de la semaine 2 et mesure le champion. Le rapport enregistre l'empreinte du rapport de dérive et vérifie qu'il est archivé et inchangé.
3. `make action` : applique la table de décision de `configs/monitoring.yaml` et écrit `reports/monitoring/action.json`.

## Seuils de dégradation

Mêmes règles que le quality gate (`configs/quality_gate.yaml`), appliquées au lot de production :
recall >= 0,60 ; précision >= 0,33 ; F1 >= 0,44 ; coût par client <= 0,68 ; et une règle propre à la production : coût par client au plus **10 % au-dessus** de celui mesuré sur le test.

## Résultats pour le champion B (version 2)

| | Test | week_1 (contrôle négatif) | week_2 (incident) |
|---|---|---|---|
| Recall | 0,697 | 0,714 | 0,757 |
| Précision | 0,406 | 0,416 | **0,318** (seuil 0,33) |
| F1 | 0,513 | 0,525 | 0,447 |
| Coût par client | 0,561 | 0,539 (-4,0 %) | **0,628** (+11,9 %) |
| Défauts prédits | 38 % | 38 % | **53 %** (réalité : 22 %) |
| Statut | : | `STABLE` | `DEGRADED` |

Lecture : le modèle ne rate pas plus de défauts (le recall monte) mais **sur-alerte**. Les clients de la semaine 2 ressemblent à des clients plus risqués (retards de paiement, limites de crédit réduites) alors que leur taux de défaut réel n'a pas changé : le modèle déclenche beaucoup de fausses alertes, et le coût par client augmente.

La version précédente A fait **moins bien** sur ce lot (coût 0,722 contre 0,628) : un rollback n'améliorerait rien.

## Table de décision (première règle vraie)

| Dérive | Labels | Performance | Version précédente meilleure | Action |
|---|---|---|---|---|
| ALERT | non | : | : | `COLLECT_LABELS` |
| ALERT | oui | DEGRADED | oui | `ROLLBACK` |
| ALERT | oui | DEGRADED | non | **`RETRAIN`** |
| ALERT | oui | STABLE | : | `INVESTIGATE` |
| WATCH ou NO_DRIFT | oui | DEGRADED | : | `INVESTIGATE` |
| NO_DRIFT ou WATCH | oui | STABLE | : | `NO_ACTION` |

Décision retenue pour la semaine 2 : **RETRAIN**. La trace complète des règles testées est dans `action.json` (`decision_path`).

## Ce que l'on sait et ce que l'on ne sait pas

`action.json` sépare les preuves disponibles et les preuves manquantes : cause de la dérive non établie, un seul lot étiqueté, pas d'intervalle de confiance sur l'écart, labels du contrôle négatif reconstitués depuis le pool réservé.

## Limites

- Dates du scénario **simulées** (`simulated_dates: true`) : lot noté le 2026-12-08, labels disponibles le 2026-12-15.
- La dérive est synthétique : les entrées ont été décalées mais pas les labels, ce qui produit une sur-alerte plutôt qu'un vrai changement de comportement.
- Pas de test de significativité : avec 3 000 lignes, l'écart de précision (0,318 contre 0,33) est faible et la règle de coût (+11,9 % contre 10 %) est proche de son seuil.
- La table de décision a été écrite en connaissant le scénario ; elle reste volontairement simple et lisible.
