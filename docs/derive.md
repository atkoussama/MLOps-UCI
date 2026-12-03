# Dérive des données d'entrée (sans labels)

Partie P2.3. Objectif : détecter qu'un lot de production ne ressemble plus aux données de construction du modèle,
**avant** de connaître les résultats réels. Les labels arrivent en retard (labels différés) : ils sont donc exclus de la détection.

## Principe

- **Référence** : `data/raw/credit.csv` (24 000 clients utilisés pour construire le modèle).
- **Lots de production** : `week_1.csv` (semaine stable, *contrôle négatif*) et `week_2.csv` (*scénario incident* : ralentissement économique).
- **Variables surveillées** : 21 (20 numériques + EDUCATION). Exclues : la cible `default_next_month`, `row_id`, `SEX`, `MARRIAGE` (décision D2).
- Tout est configuré dans `configs/monitoring.yaml` (section `drift`) : rien n'est codé en dur.

## Mesures et seuils

| Type de variable | Mesure | Seuil | Lecture |
|---|---|---|---|
| Numérique | PSI (Population Stability Index) | 0,2 | < 0,1 stable ; 0,1 à 0,2 modéré ; >= 0,2 dérive |
| Catégorielle (EDUCATION) | Plus grand écart de fréquence sur une modalité | 0,05 | 5 points de pourcentage |

- PSI sur les **déciles de la référence** pour les variables continues ; sur **une classe par valeur** pour les variables à 12 valeurs distinctes ou moins (codes PAY_x). Une valeur jamais vue dans la référence a sa propre classe.
- La statistique de Kolmogorov-Smirnov est indiquée pour information (`ks_statistic`), elle ne décide pas.
- Le seuil 0,2 est la convention usuelle du PSI ; il est ici très large devant le bruit mesuré (moins de 0,02 sur les variables non décalées).

## Règle contre l'alert fatigue

| Variables en dérive | Statut | Décision |
|---|---|---|
| 0 | `NO_DRIFT` | poursuivre la surveillance hebdomadaire |
| 1 | `WATCH` | surveiller, revoir à la prochaine revue, **sans alerte** |
| 2 ou plus | `ALERT` | attendre les labels, mesurer la performance, puis décider (`action.json`) |

Les variables sont aussi regroupées par famille (historique de paiement, montants facturés, montants payés, profil client) pour lire l'incident : une dérive concentrée sur une famille se raconte plus facilement qu'une liste de colonnes.

## Résultats (`make monitor`)

| | week_1 (contrôle négatif) | week_2 (incident) |
|---|---|---|
| Statut | `NO_DRIFT` | `ALERT` |
| Variables en dérive | 0 sur 21 | 2 sur 21 : `LIMIT_BAL`, `PAY_0` |
| PSI de LIMIT_BAL | 0,002 | 0,513 |
| PSI de PAY_0 | 0,003 | 0,522 |
| PSI maximal des autres variables | 0,006 | 0,008 |

Ces deux variables sont exactement celles que le script `scripts/make_datasets.py` a décalées (retards de paiement ajoutés à `PAY_0`, limites de crédit multipliées par 0,7).
Le test `test_incident_week_2_retrouve_exactement_les_deux_variables_decalees` le vérifie automatiquement.

**Sensibilité de la règle :** un décalage de `PAY_0` seul sur le lot stable donne `WATCH`, pas `ALERT` (test `test_une_seule_variable_en_derive_donne_watch_pas_alert`).

## Fichiers produits

`reports/monitoring/drift_report_week_1.json`, `drift_report_week_2.json` (une ligne par variable : mesure, seuil, valeur, `drifted`) et `drift_report.json` (comparaison, groupes, conclusion).
Chaque rapport contient les empreintes SHA-256 de la configuration et de la référence.

## Ce que la dérive ne dit pas

Une dérive des entrées indique que **les clients ont changé**, pas que **le modèle se trompe davantage**. Seule la performance différée (labels de la semaine 2) le dira : c'est l'objet de P2.4. Avec un modèle robuste, on peut avoir une forte dérive sans baisse de performance, et inversement.

## Limites

- Le scénario est synthétique, construit par un script, et volontairement fort : le seuil d'alerte global (2 variables) a été fixé en connaissant ce scénario. Sur des données réelles, on calibrerait sur plusieurs semaines historiques.
- La référence mélange apprentissage et test, et non le seul jeu d'entraînement.
- 21 tests univariés par lot : quelques faux positifs sont possibles sur d'autres échantillons, d'où la règle du minimum de variables.
- Aucune détection de dérive multivariée (corrélations entre variables), ni de dérive de la cible ou du concept.
- Les lots sont comparés dans leur ensemble : pas de suivi de la dérive jour par jour.
