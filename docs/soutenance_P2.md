# Soutenance : partie P2 (promouvoir et opérer)

**Temps :** 8 minutes (de la minute 7 à la minute 15 de la présentation). **Préalable :** MLflow lancé, `make demo` testé la veille, captures prêtes en plan B.

## Plan chronométré

| Min | Contenu | Ce qu'on montre |
|---|---|---|
| 7:00 – 9:00 | **Release contrôlée** : le gate donne le droit d'exister, la politique le droit d'être servi | `configs/promotion_policy.yaml` ; captures `p2-05`, `p2-08`, `p2-10` (PROMOTE, KEEP_CHAMPION, ROLLBACK) |
| 9:00 – 10:30 | **Supervision** : journaux, Prometheus, Grafana, seuils et décisions associées | capture Grafana stable et dégradé (`p2-20`, `p2-21`), alertes `FIRING` (`p2-19`) |
| 10:30 – 12:00 | **Dérive sans labels**, contrôle négatif et incident | `make monitor` (ou `p2-22`) : week_1 `NO_DRIFT`, week_2 `ALERT` sur `LIMIT_BAL` et `PAY_0` |
| 12:00 – 13:30 | **Labels différés et décision** : dérive ≠ baisse de performance ; `action.json` = `RETRAIN` | `p2-25`, `p2-27` |
| 13:30 – 14:30 | **Boucle fermée** : D accepté par le gate, mais gain 0,007 < 0,02 : `KEEP_CHAMPION` | `p2-29`, `p2-30` |
| 14:30 – 15:00 | **Limites et éléments simulés** (liste ci-dessous) | |

## Démonstration (≤ 4 min cumulées)

1. `make demo` (≈ 10 s) : la chaîne est rejouée à blanc, **comparée aux rapports archivés**, puis un **échec contrôlé** : le candidat C est refusé à l'enregistrement.
2. Optionnel si MLflow tourne : `make select` puis `make verify-release` (le service sert bien le champion annoncé).
3. **Plan B** : captures `p2-*` et fichiers JSON de `reports/` si Docker ou le réseau échoue.

## Ce qui est simulé, limité ou non réalisé (à dire explicitement)

- **Simulé :** le trafic de production, les dates du scénario (lot noté le 2026-12-08, labels le 2026-12-15), la dérive de la semaine 2 (entrées décalées, labels inchangés).
- **Limité :** un seul lot étiqueté sans intervalle de confiance ; registre MLflow local ; journaux JSON locaux non signés ; validation humaine = un nom saisi ; seuils fixés en connaissant le scénario.
- **Non réalisé :** Alertmanager (pas de notification), déploiement progressif (canary), évaluation d'équité, authentification des approbations.

## Questions probables, avec une réponse courte

| Question | Réponse |
|---|---|
| Quelle différence entre quality gate et politique de promotion ? | Le gate dit si un modèle a le droit d'exister (seuils absolus). La politique dit s'il remplace le champion (éligibilité plus stricte, puis gain de coût suffisant, puis validation humaine). |
| Pourquoi promouvoir sur le coût ? | Le besoin est un compromis : un défaut raté coûte 5, une fausse alerte 1. Le coût par client reflète ce compromis ; l'accuracy ou le F1 non. |
| Pourquoi un alias ? | C'est un pointeur : promotion et rollback ne modifient ni le code ni l'API, et aucune version n'est supprimée. |
| Pourquoi pas de rollback en semaine 2 ? | La version précédente A fait moins bien sur ce lot (coût 0,722 contre 0,628). On ne revient en arrière que vers une version meilleure. |
| Dérive et performance : quelle différence ? | La dérive dit que les entrées ont changé, sans labels. La performance dit que le modèle se trompe, avec labels. L'une n'implique pas l'autre. |
| Pourquoi exclure les labels de la détection ? | Ils arrivent en retard (ici 7 jours, simulé) : la dérive est un signal précoce. |
| Pourquoi WATCH avant ALERT ? | Avec 21 tests univariés, une variable peut sortir par hasard. Exiger 2 variables limite les fausses alertes (alert fatigue). |
| Pourquoi un contrôle (holdout) pour D ? | Si le modèle voit les lignes qui servent à le juger, la mesure est fausse. Les 1 500 lignes de contrôle ne servent qu'à mesurer. |
| Pourquoi D n'améliore-t-il pas ? | Les labels n'ont pas changé, les entrées oui : le modèle ne peut pas retrouver l'information perdue. La piste est la qualité des données en amont. |
| Pourquoi Prometheus et Grafana sont-ils séparés de l'API ? | Pour ne pas coupler le produit à l'outillage de supervision et garder une image légère (un test vérifie le Dockerfile). |
| Que fait `make verify-release` ? | Compare `/model-info` au manifeste de release : version, run, données, gate, seuil. |
| Comment prouvez-vous la cohérence des documents d'incident ? | Ils sont générés depuis les mêmes JSON, et un test échoue si une date, un chiffre ou le responsable diverge. |
| Quelles sont les limites de votre scénario ? | Il est synthétique et volontairement fort ; le seuil global de 2 variables a été fixé en connaissant le scénario ; un seul lot étiqueté. |
| Que ferait-on en production réelle ? | Alertmanager, plusieurs lots historiques pour calibrer les seuils, intervalles de confiance, authentification des approbations, déploiement progressif. |
