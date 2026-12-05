# Chronologie de l'incident (semaine 2)

Document généré par `scripts/gen_incident_docs.py` depuis les rapports JSON. Les dates du scénario sont **simulées** ; la colonne « Exécuté » donne l'heure réelle de production de la preuve.

| Date (simulée) | Événement | Preuve | Exécuté |
|---|---|---|---|
| 2026-12-01 | Lot week_1 traité (contrôle négatif) : dérive NO_DRIFT, performance STABLE (coût 0,539) | `drift_report_week_1.json`, `performance_week_1.json` | 2026-12-03 09:30 UTC |
| 2026-12-08 | Lot week_2 traité ; dérive ALERT sur 2/21 variables : LIMIT_BAL, PAY_0 (PSI LIMIT_BAL 0,513, PAY_0 0,522) | `drift_report_week_2.json`, `drift_report.json` | 2026-12-03 09:05 UTC |
| 2026-12-08 | Décision à ce stade : aucun label disponible, on archive le rapport de dérive (COLLECT_LABELS) et on attend | `drift_report.json` (archivé dans Git) | — |
| 2026-12-15 | Labels de la semaine 2 disponibles (délai de 7 jours, dates simulées) ; performance DEGRADED : précision 0,318, coût 0,628 (11,9 % au-dessus du test) ; règles violées : min_precision, max_cost_increase_vs_test | `performance_week_2.json` | 2026-12-03 09:30 UTC |
| 2026-12-15 | Version précédente A : coût 0,722 sur ce lot, donc pas meilleure : pas de rollback | `performance_week_2.json` (champ `previous`) | 2026-12-03 09:30 UTC |
| 2026-12-15 | Décision **RETRAIN** ; responsable : Akram AL OUMAMI | `action.json`, `retrain_request.json` | 2026-12-03 09:32 UTC |
| 2026-12-15 | Candidat D ré-entraîné ; quality gate ACCEPT ; gain sur le contrôle de la semaine 2 : 0,007 (coût 0,612 → 0,605) : verdict INSUFFICIENT | `retraining_result.json` | 2026-12-05 11:34 UTC |
| 2026-12-15 | Politique de release : KEEP_CHAMPION ; le champion B (version 2) reste en place | `model_selection.json`, `promotion_decision.json` | 2026-12-05 11:36 UTC |

**Responsable :** Akram AL OUMAMI · **Réévaluation :** Au prochain lot étiqueté après l'action, ou au plus tard le 2026-12-22 (dates simulées)
