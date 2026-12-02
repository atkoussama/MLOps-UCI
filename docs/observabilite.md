# Observabilité du service et du modèle

Partie P2.2. Deux sources de signaux, deux usages :

| Source | Contenu | Sert à |
|---|---|---|
| `GET /metrics` (Prometheus) | compteurs et histogramme de latence en direct | tableau de bord Grafana, alertes en temps réel |
| Journaux JSON Lines (`reports/monitoring/`) | une ligne par requête et par prédiction | métriques opérationnelles recalculables (`make operational-metrics`), analyse de dérive (P2.3) |

## Architecture

```
simulateur de trafic --> API (conteneur) --/metrics--> Prometheus --> Grafana
        |                    |                              |
        |                    +--> journaux JSONL            +--> règles d'alerte
        +--> runs.jsonl (fenêtres de scénario)
```

- Stack dans `observability/docker-compose.yml` : trois conteneurs (api, prometheus, grafana), versions épinglées.
- **Séparée de l'application métier** : l'image de l'API ne contient ni Prometheus ni Grafana (test automatique).
- Accès limité à `127.0.0.1` ; mot de passe Grafana dans `observability/.env` (aléatoire, non versionné).
- Seuils, décisions et règles d'alerte sont **générés** depuis `configs/monitoring.yaml` (`make observability-config`) ;
  un test échoue si les fichiers générés ne correspondent plus à la configuration.

## Métriques exposées par l'API

| Métrique | Type | Étiquettes |
|---|---|---|
| `http_requests_total` | compteur | `method`, `path`, `status` |
| `http_request_duration_seconds` | histogramme | `path` |
| `predictions_total` | compteur | `prediction` (0 ou 1) |
| `model_loaded` | jauge | : |

## Requêtes PromQL

Filtre commun : `path=~"(/v1)?/predict"` (routes historique et versionnée). Fenêtre : 1 minute (démonstration).

| Indicateur | Requête |
|---|---|
| Débit (req/s) | `sum(rate(http_requests_total{path=~"(/v1)?/predict"}[1m]))` |
| Débit par statut | `sum by (status) (rate(http_requests_total{path=~"(/v1)?/predict"}[1m]))` |
| Latence p95 (s) | `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{path=~"(/v1)?/predict"}[1m])))` |
| Latence p50 (s) | même requête avec `0.5` |
| Taux d'erreurs 5xx | `sum(rate(http_requests_total{path=~"(/v1)?/predict",status=~"5.."}[1m])) / sum(rate(http_requests_total{path=~"(/v1)?/predict"}[1m]))` |
| Taux d'entrées refusées | même requête avec `status="422"` |
| Part de défauts prédits | `sum(rate(predictions_total{prediction="1"}[1m])) / sum(rate(predictions_total[1m]))` |

Dans le tableau de bord, les ratios sont enveloppés par `((...) >= 0) or vector(0)` : on affiche 0 % (et non NaN ou « No data ») quand il n'y a pas de trafic.

## Alertes et décisions associées

| Alerte | Condition | Gravité | Décision recommandée |
|---|---|---|---|
| `ApiDown` | cible `credit-api` injoignable 30 s | critique | enquêter ; rollback si lié à une release |
| `ModelNotLoaded` | `model_loaded == 0` | critique | enquêter ; rollback si lié à une release |
| `PredictLatencyP95High` | p95 > 200 ms | avertissement | optimiser ou ajouter des ressources |
| `Error5xxRateHigh` | 5xx > 1 % | critique | enquêter ; rollback si lié à une release |
| `InvalidInputRateHigh` | 422 > 5 % | avertissement | contacter le producteur des données |
| `PositiveRateShift` | écart > 10 points avec la référence du test | avertissement | lancer l'analyse de dérive (`make monitor`) |

Les seuils viennent de `configs/monitoring.yaml` ; le responsable est `owner`, la revue est hebdomadaire.

## Commandes

| Commande | Rôle |
|---|---|
| `make bundle && make docker-build` | construire l'image du champion (préalable) |
| `make observability-up` | démarrer la stack (crée `.env` au premier lancement) |
| `make simulate-stable URL=http://127.0.0.1:8001` | trafic stable vers l'API du conteneur |
| `make simulate-degraded URL=http://127.0.0.1:8001` | trafic dégradé |
| `make observability-check` | vérifier cible UP, modèle chargé, règles, Grafana, dashboard |
| `make observability-down` | arrêter la stack |

## Limites

- Les buckets par défaut de l'histogramme sont grossiers autour de 100 ms et 250 ms : le p95 est interpolé, donc approximatif près du seuil de 200 ms.
- Fenêtres de 1 minute et délai d'alerte de 30 s : choisis pour la démonstration. En production on prendrait 5 à 15 minutes pour limiter les fausses alertes.
- Pas d'Alertmanager : les alertes sont visibles dans Prometheus (onglet Alerts) mais ne déclenchent aucune notification.
- Prometheus et Grafana tournent en une seule instance, sans stockage durable ; les journaux JSONL sont locaux.
- Les sondes `/health` et `/metrics` sont exclues des journaux pour ne pas fausser les statistiques.
