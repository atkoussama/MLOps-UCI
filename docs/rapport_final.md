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
| D : B ré-entraîné avec les labels de la semaine 2 | 0,18 | 0,696 | 0,406 | 0,513 | 0,561 | ACCEPT |

A est le champion initial ; B, meilleur sur le test, est promu champion (version 2) par la politique de release ; C est refusé à l'enregistrement ; D est accepté par le gate mais **n'est pas promu** (gain insuffisant, voir §7).

## 4. Chaîne MLOps
Validation Pandera, pipeline DVC, suivi et registre MLflow, quality gate, API FastAPI, image Docker
non-root et CI GitHub Actions.

## 5. Innovation
Seuil de décision choisi par le coût sur une validation distincte (D5, D8). Pour A, le coût par
client sur le test passe de 0,862 (seuil 0,5) à 0,629, et le recall de 0,242 à 0,646. La précision
et l'accuracy baissent. Limite : une seule validation.

**Innovation de la partie P2 (D12, D23).** La promotion repose sur le **coût attendu par client** (faux négatif = 5, faux positif = 1) et non sur
l'accuracy ou le F1 : le besoin est un compromis métier, pas une métrique générique. La décision opérationnelle est une table de règles
configurable (`configs/monitoring.yaml`), dont `action.json` garde la trace complète. Enfin, runbook, chronologie et postmortem sont
**générés depuis les rapports** : un test échoue si un chiffre, une date ou le responsable divergent d'un document à l'autre.
Limite : seuils (0,02 de gain, 10 % de hausse du coût) fixés en connaissant les résultats.

## 6. Limites et simulations
- Données de 2005 à Taïwan : pas un modèle de crédit réel.
- Coûts FN = 5 et FP = 1 : hypothèses.
- Dérive de la semaine 2 et date des labels : **simulées**.
- Seuils du quality gate fixés après lecture des résultats du test (D9).
- Aucune évaluation d'équité réalisée ; `AGE` et `EDUCATION` restent des variables sensibles.
- Le modèle est embarqué dans l'image : une promotion exige une reconstruction (D10).
- Latence de l'API : objectif de 500 ms non mesuré dans la partie « construire » ; mesurée en P2 (p95 en millisecondes, buckets d'histogramme grossiers).
- Le registre MLflow est local (SQLite) et non versionné : il se reconstruit depuis `candidates/*/model.joblib` (D11).
- La « validation humaine » d'une promotion ou d'un rollback est un nom saisi en ligne de commande, sans authentification.
- Trafic de production **simulé** ; scénario dégradé = lot décalé de la semaine 2 + 20 % de requêtes mal formées.
- Scénario de dérive synthétique : les entrées sont décalées, pas les labels ; seuil global de 2 variables fixé en connaissant le scénario (D20).
- Un seul lot étiqueté, sans intervalle de confiance ; labels du contrôle négatif reconstitués depuis le pool réservé.
- Pas d'Alertmanager (aucune notification), fenêtres d'alerte de 1 minute choisies pour la démonstration.
- Journaux JSONL locaux, non signés ; écriture synchrone.
- Une promotion ou un rollback exige de reconstruire l'image Docker (`make bundle && make docker-build`).

## 7. Observabilité et cycle de vie

Les chiffres exacts sont dans la [synthèse](synthese_p2.md), générée depuis les rapports JSON.

**Registre et release** ([stratégie](strategie_release.md)). Le registre est reconstruit depuis les fichiers versionnés. Un candidat
REJECT est refusé avant tout appel à MLflow. Un challenger éligible n'est pas automatiquement promu : il doit réduire le coût par
client d'au moins 0,02 sans perdre plus de 0,01 de recall, puis un humain valide. B est promu ; A, re-proposé après B, obtient
`KEEP_CHAMPION` ; le rollback ramène l'alias `champion` à une version antérieure sans supprimer aucune version, et trois
rollbacks invalides sont refusés. `release_manifest.json` et `make verify-release` prouvent que le service sert le champion annoncé.

**Observabilité** ([détail](observabilite.md)). L'API écrit un journal des prédictions et un journal des requêtes (JSON Lines) ;
`make operational-metrics` en tire latence p50/p95/p99, taux de 5xx, disponibilité, taux d'entrées refusées et taux de défauts
prédits, comparés aux seuils de `configs/monitoring.yaml`. Une stack Prometheus et Grafana, séparée de l'API, expose le tableau de
bord et six règles d'alerte générées depuis cette même configuration. Scénario stable : `OK`. Scénario dégradé : `ALERT`, avec les
décisions associées.

**Dérive** ([détail](derive.md)). PSI pour les variables numériques, écart de fréquence pour EDUCATION, sans utiliser les labels.
Le lot stable (contrôle négatif) ne déclenche aucune alerte ; le lot de la semaine 2 en déclenche une sur exactement les deux
variables décalées. Une variable isolée donne `WATCH` et non `ALERT` (règle contre l'alert fatigue).

**Décision** ([détail](decision_operationnelle.md)). Les labels de la semaine 2 montrent un modèle qui sur-alerte : la précision et le
coût par client sortent des seuils, alors que le recall reste bon. La version précédente fait moins bien sur ce lot : pas de
rollback. `action.json` retient `RETRAIN`, avec la règle appliquée, les preuves disponibles et manquantes, le responsable et la
condition de réévaluation.

**Boucle d'amélioration.** Les labels de la semaine 2 sont répartis en trois parts disjointes (entraînement, validation, contrôle).
Le candidat D est ré-entraîné et accepté par le quality gate, mais son gain sur le contrôle (jamais vu) est inférieur au critère de
0,02 : la politique répond `KEEP_CHAMPION`. Le champion n'est donc pas remplacé, et la piste suivante est d'enquêter sur la qualité des
données amont. Le [runbook](runbook.md), la [chronologie](incident-timeline.md) et le [postmortem](postmortem.md) sont générés depuis les
mêmes rapports : mêmes dates, mêmes métriques, même responsable, même condition de réévaluation.

## 8. Questions de soutenance
1. Pourquoi un test vert ne suffit-il pas à accepter un modèle ?
Un test vert montre seulement que le programme fonctionne. Il ne montre pas que le modèle est bon. C'est le quality gate qui compare les résultats à des seuils. Par exemple, le modèle C est rejeté car son recall est trop faible.
2. Que protège Pydantic ?
Pydantic protège l'API et le modèle contre les mauvaises données. Il vérifie les champs avant la prédiction. Si un champ est inconnu, manquant ou hors limites, l'API répond avec une erreur 422.
3. Pourquoi `model.joblib` n'est-il pas un contrat de service ?
Le fichier model.joblib contient le modèle, mais il ne décrit pas clairement comment l'utiliser. Il n'indique pas les valeurs autorisées ni la forme des réponses. C'est l'API et le fichier openapi.json qui définissent ces règles.
4. Que ne garantit pas Docker ?
Docker aide à lancer l'application de la même façon sur différentes machines. Mais il ne garantit pas que le modèle est bon ou juste. Il ne garantit pas non plus que les prédictions resteront correctes si les données changent.
5. Pourquoi une dérive ne prouve-t-elle pas une baisse de performance ?
La dérive montre que les entrées ont changé, pas que le modèle se trompe plus. Il faut les labels pour le savoir. Ici les deux se produisent : les entrées dérivent et la précision baisse, donc l'action est justifiée.
6. Pourquoi ne pas promouvoir D alors qu'il passe le quality gate ?
Le gate donne le droit d'exister, pas celui de remplacer le champion. D n'apporte qu'un gain de coût de 0,007 sur un contrôle jamais vu, pour un minimum de 0,02.
7. Pourquoi un alias plutôt qu'un numéro de version ?
L'alias est un pointeur : on change de version, ou on revient en arrière, sans modifier le code ni l'API.
8. Pourquoi la CI ne promeut-elle jamais un modèle ?
La CI vérifie que le code et l'image sont sains. Promouvoir est une décision de release, humaine et tracée.

## 9. Contributions et outils utilisés

| Personne | Parties | Preuves principales |
|---|---|---|
| Oussama Ait Elkabir (P1) | cadrage, données, pipeline, tests, quality gate, API, Docker, CI | `p1-done`, `candidates/`, `contracts/` |
| Akram AL OUMAMI (P2) | registre, politique de release, rollback, journaux, observabilité, dérive, performance différée, décision, ré-entraînement, documents d'incident, démonstration | branches `p2/*`, `reports/`, `observability/`, `docs/` |

Outils : Python 3.13, uv, scikit-learn, MLflow, DVC, Pandera, pytest, ruff, FastAPI, Pydantic, Docker, GitHub Actions,
Prometheus, Grafana.

**Assistant IA.** Un assistant IA (Claude, Anthropic) a été utilisé pour proposer et générer du code et de la documentation. Chaque
fichier a été relu, exécuté et compris par l'étudiant concerné, qui peut l'expliquer à l'oral. *À adapter aux règles de déclaration
de l'école.*
