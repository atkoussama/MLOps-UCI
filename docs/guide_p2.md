# Guide d'exploitation : partie P2 (promouvoir et opérer)

| Besoin | Commande | Résultat |
|---|---|---|
| Démonstration complète hors ligne | `make demo` | nominal rejoué et identique aux rapports, échec contrôlé |
| Enregistrer un candidat | `make register CANDIDATE=B ALIAS=challenger` | refus si le gate est REJECT |
| Sélectionner | `make select` | `PROMOTE`, `KEEP_CHAMPION` ou `NOT_ELIGIBLE` |
| Promouvoir | `make promote APPROVER="Nom"` | alias `champion` déplacé, validation humaine archivée |
| Revenir en arrière | `make rollback REASON="..." APPROVER="Nom"` | alias réaffecté, aucune version supprimée |
| Manifeste et conformité du service | `make release-manifest`, `make verify-release` | `Vérification : OK` |
| Trafic simulé | `make simulate-stable`, `make simulate-degraded` | journaux JSONL |
| Métriques de service | `make operational-metrics SCENARIO=stable` | `OK` ou `ALERT` avec décisions |
| Stack Prometheus et Grafana | `make observability-up`, `make observability-check` | cible `UP`, tableau de bord |
| Dérive sans labels | `make monitor` | `NO_DRIFT` (week_1), `ALERT` (week_2) |
| Performance différée | `make performance-week2` | `STABLE` (week_1), `DEGRADED` (week_2) |
| Décision | `make action` | `action.json`, `retrain_request.json` |
| Boucle d'amélioration | `make feedback-split`, `make retrain`, `make retraining-result` | candidat D, gain mesuré sur un contrôle |
| Documents d'incident | `make incident-docs` | runbook, chronologie, postmortem, synthèse |
| Contrôle des captures | `make check-captures` | captures citées présentes |

Ordre de la boucle d'incident : `make monitor` → archiver (commit) → `make performance-week2` → `make action` → `make feedback-split` → commit →
`make retrain` → `make register CANDIDATE=D ALIAS=challenger` → `make select` → `make promote` → `make incident-docs`.
