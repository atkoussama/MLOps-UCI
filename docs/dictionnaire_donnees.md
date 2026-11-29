# Dictionnaire de données

Source : [UCI, Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients)
(I-Cheng Yeh, licence CC BY 4.0, DOI 10.24432/C55S3H). Montants en nouveaux dollars de Taïwan (NT$).

| Colonne | Type | Domaine | Description | Rôle |
|---|---|---|---|---|
| `row_id` | entier | 0 à 29999 | identifiant ajouté par le projet | identifiant, exclu |
| `LIMIT_BAL` | numérique | > 0 | montant du crédit accordé (NT$) | feature |
| `SEX` | catégorie | 1 = homme, 2 = femme | sexe | sensible, exclu (D2) |
| `EDUCATION` | catégorie | 1 = études supérieures, 2 = université, 3 = lycée, 4 = autre | niveau d'études | feature, sensible |
| `MARRIAGE` | catégorie | 1 = marié, 2 = célibataire, 3 = autre | situation familiale | sensible, exclu (D2) |
| `AGE` | entier | 18 à 100 (règle du projet) | âge en années | feature, sensible |
| `PAY_0`, `PAY_2` à `PAY_6` | entier | -2 à 8 | statut de remboursement, septembre (`PAY_0`) à avril 2005 (`PAY_6`) | features |
| `BILL_AMT1` à `BILL_AMT6` | numérique | peut être négatif | montant du relevé, septembre à avril 2005 | features |
| `PAY_AMT1` à `PAY_AMT6` | numérique | >= 0 | montant payé, septembre à avril 2005 | features |
| `default_next_month` | binaire | 0, 1 | défaut le mois suivant | cible |

## Points d'attention
- `EDUCATION` contient des codes non documentés **0, 5 et 6** : acceptés, mais signalés.
- `MARRIAGE` peut contenir le code non documenté **0**.
- `PAY_*` : -1 = payé à temps, 1 = un mois de retard, etc. Les valeurs **-2 et 0** ne sont pas
  documentées par la source.
- `PAY_0` s'appelle `PAY_1` dans certaines versions. Il n'y a pas de `PAY_1` dans ce projet.

## Fichiers et protocole

| Fichier | Contenu | Lignes attendues |
|---|---|---|
| `data/source/credit_full.csv` | jeu complet renommé (sans `row_id`) | 30 000 |
| `data/raw/credit.csv` | entraînement, validation et test | 24 000 |
| `data/production/pool.csv` | pool réservé, jamais utilisé à l'entraînement | 6 000 |
| `data/production/week_1.csv` | semaine stable, sans cible | 3 000 |
| `data/production/week_2.csv` | semaine dégradée (**simulée**), sans cible | 3 000 |
| `data/feedback/labels_week_2.csv` | labels différés (date **simulée**) | 3 000 |

Découpages stratifiés, seed 42. La semaine 2 ajoute 0, 1 ou 2 à `PAY_0` (probabilités 0,4 / 0,4 /
0,2, plafond 8) et réduit `LIMIT_BAL` de 30 %.
