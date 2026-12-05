# Synthèse chiffrée de la partie P2

*Générée depuis les rapports JSON : ne pas éditer.*

| Mesure | Semaine 1 (stable) | Semaine 2 (incident) |
|---|---|---|
| Dérive | NO_DRIFT (0/21) | ALERT (2/21 : LIMIT_BAL, PAY_0) |
| Recall | 0,714 | 0,757 |
| Précision | 0,416 | 0,318 |
| Coût par client | 0,539 | 0,628 |
| Défauts prédits | 38,0 % | 52,7 % |
| Performance | STABLE | DEGRADED |

**Décision :** RETRAIN (responsable Akram AL OUMAMI) · **Réévaluation :** Au prochain lot étiqueté après l'action, ou au plus tard le 2026-12-22 (dates simulées)

| Ré-entraînement (contrôle de la semaine 2) | Valeur |
|---|---|
| Coût par client du champion | 0,612 |
| Coût par client du candidat D | 0,605 |
| Gain (critère 0.02) | 0,007 |
| Quality gate de D | ACCEPT |
| Verdict | INSUFFICIENT |
| Décision de la politique de release | KEEP_CHAMPION |
| Champion servi | B (version 2) |
