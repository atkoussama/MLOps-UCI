# Runbook : que faire quand une alerte tombe

*Généré depuis `configs/monitoring.yaml` et les rapports JSON.*

**Responsable :** Akram AL OUMAMI · **Revue :** hebdomadaire · **Stack :** `make observability-up`

## 1. Alertes du service (Prometheus)
Seuils : p95 ≤ 200 ms · 5xx ≤ 1,0 % · disponibilité ≥ 99,0 % ·
entrées refusées ≤ 5,0 %.

| Alerte | Décision |
|---|---|
| `ApiDown`, `ModelNotLoaded` | Enquêter sur l'indisponibilité ; rollback si elle suit une release. |
| `PredictLatencyP95High` | Optimiser le service ou ajouter des ressources ; vérifier la charge. |
| `Error5xxRateHigh` | Enquêter sur les erreurs serveur ; rollback si elles suivent une release. |
| `InvalidInputRateHigh` | Contacter le producteur des données : le contrat d'entrée n'est pas respecté. |
| `PositiveRateShift` | Lancer l'analyse de dérive (make monitor) avant toute décision sur le modèle. |

Vérifier ensuite : `make observability-check` puis `make verify-release`.

## 2. Alerte de dérive (`make monitor`)
Seuils : PSI ≥ 0.2 (numériques), écart de fréquence ≥ 0.05
(catégorielles). Une seule variable en dérive = `WATCH` (surveiller) ; au moins 2 = `ALERT`.
1. `make monitor` et **archiver** les rapports (`git commit`) avant de regarder les labels.
2. Attendre les labels ; `make performance-week2` ; `make action`.
3. Appliquer la décision de `reports/monitoring/action.json` (section 5).

## 3. Performance dégradée
Dégradée si l'une de ces règles est violée sur le lot étiqueté : recall ≥ 0.6 · précision ≥ 0.33 ·
F1 ≥ 0.44 · coût par client ≤ 0.68 · coût ≤ 110,0 % du coût mesuré sur le test.

## 4. Rollback
Seulement si la version précédente fait mieux sur le lot étiqueté.
`make rollback REASON="..." APPROVER="Nom"`, puis `make bundle && make docker-build`, `make release-manifest`, `make verify-release`.
Un rollback sans motif, sans valideur ou vers la version déjà championne est refusé.

## 5. Actions possibles (`action.json`)
| Action | Procédure |
|---|---|
| `NO_ACTION` | Aucune action : le champion reste en place. |
| `COLLECT_LABELS` | Attendre ou collecter les labels du lot avant de décider. |
| `INVESTIGATE` | Enquêter sur la cause (données amont, population, environnement) ; le champion reste en place. |
| `RETRAIN` | Ré-entraîner avec les labels du lot, repasser le quality gate, puis décider via la politique de promotion. |
| `ROLLBACK` | Revenir à la version précédente, qui performe mieux sur ce lot (make rollback). |

## 6. Ré-entraînement
`make feedback-split` → commit → `make retrain` → `make retraining-result` → `make register CANDIDATE=D ALIAS=challenger` →
`make select` → `make promote APPROVER="Nom"`. Promotion seulement si le quality gate accepte **et** le gain sur le contrôle
atteint 0.02.

## 7. Dernier incident
Action RETRAIN le 2026-12-15 (simulé). Réévaluation : Au prochain lot étiqueté après l'action, ou au plus tard le 2026-12-22 (dates simulées). Voir `postmortem.md` et `incident-timeline.md`.
