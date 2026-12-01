# Stratégie de mise en production (release)

Document de la partie P2. Il explique **qui décide quoi, sur quels critères, et comment revenir en arrière**.
Les décisions sont écrites dans des fichiers versionnés (`reports/*.json`) et lisent leurs seuils dans
`configs/promotion_policy.yaml` : rien n'est codé en dur.

## 1. Acteurs et responsabilités

| Rôle | Qui | Responsabilité |
|---|---|---|
| Producteur du modèle | Personne 1 (Oussama) | Entraîner A, B, C ; le quality gate décide ACCEPT ou REJECT (`candidates/*/quality_gate_decision.json`) |
| Responsable de release | Personne 2 (Akram) | Enregistrer, sélectionner, promouvoir ou revenir en arrière ; vérifier que le service sert le bon modèle |
| Valideur humain | Le responsable de release (nom saisi dans `APPROVER`) | Seul un humain déclenche une promotion ou un rollback ; le nom et le motif sont archivés |

Limite assumée : la « validation humaine » est un nom saisi sur la ligne de commande, sans authentification.
En production réelle elle passerait par une revue (pull request signée) ou un outil d'approbation.

## 2. Cycle d'un modèle

```
candidat (gate ACCEPT) -> register -> challenger -> select -> PROMOTE -> champion (servi)
                              |                        |                       |
                       gate REJECT : refusé     KEEP_CHAMPION / NOT_ELIGIBLE   rollback -> ancienne version
```

Alias utilisés dans le Registry MLflow (`credit-default`) :

| Alias | Sens |
|---|---|
| `champion` | version servie par l'API |
| `challenger` | version candidate à la promotion |
| `previous` | ancien champion, gardé pour un rollback rapide |
| `rolled_back` | version retirée après un rollback (trace uniquement) |

## 3. Critères : automatique ou humain ?

| Étape | Décision | Critère | Qui |
|---|---|---|---|
| Enregistrement | accepter ou refuser | décision du quality gate = ACCEPT ; modèle, manifeste et gate cohérents | **Automatique** (`make register`) |
| Éligibilité | éligible ou non | recall >= 0,60 ; F1 >= 0,46 ; coût par client <= 0,66 ; latence p95 <= 100 ms | **Automatique** (`make select`) |
| Comparaison | PROMOTE ou KEEP_CHAMPION | gain de coût par client >= 0,02 et recall non dégradé de plus de 0,01 | **Automatique** (`make select`) |
| Promotion | déplacer l'alias `champion` | sélection = PROMOTE, non périmée, **validation humaine** | **Humain** (`make promote APPROVER=...`) |
| Rollback | revenir à une version antérieure | motif écrit, valideur nommé, cible ACCEPT et différente du champion | **Humain** (`make rollback REASON=... APPROVER=...`) |

Pourquoi ces seuils : le quality gate dit qu'un modèle *a le droit d'exister* ; l'éligibilité dit qu'il *peut être servi*,
avec des seuils plus stricts. Le coût par client (faux négatif = 5, faux positif = 1, décision D3) sert de critère de
classement parce qu'il reflète le compromis métier, contrairement à l'accuracy.
Limite : seuils fixés après lecture des résultats de A et B ; la latence est mesurée sur la machine locale.

## 4. Étapes d'une release

1. `make register CANDIDATE=B ALIAS=challenger` : le candidat est enregistré (refus si REJECT).
2. `make select` : éligibilité, puis comparaison avec le champion ; écrit `reports/model_selection.json`.
3. `make promote APPROVER="Nom"` : bascule l'alias `champion`, l'ancien champion reçoit `previous` ;
   écrit `reports/promotion_decision.json` et `reports/release_manifest.json`.
4. `make bundle` puis `make docker-build` : l'image embarque le nouveau champion (décision D10).
5. `make verify-release` : compare `GET /model-info` avec `reports/release_manifest.json` (version, run, données, gate, seuil).

Garde-fous : une sélection périmée (alias déplacés depuis `make select`) est refusée ; KEEP_CHAMPION et NOT_ELIGIBLE
ne modifient jamais l'alias ; aucune version n'est supprimée ; chaque décision s'ajoute à `reports/release_history.jsonl`.

## 5. Conditions de rollback

On revient à la version précédente quand **au moins une** des conditions suivantes est constatée sur le champion servi :

- performance différée sous le seuil du quality gate (recall ou coût par client) sur un lot étiqueté ;
- erreurs 5xx ou latence p95 au-dessus des seuils de `configs/monitoring.yaml` (à définir en P2.2) ;
- décision `ROLLBACK` dans `reports/action.json` (à produire en P2.4, après la dérive et les labels différés).

Procédure : `make rollback REASON="..." APPROVER="Nom"` (cible par défaut : alias `previous`), puis `make bundle`,
`make docker-build` et `make verify-release`. Un rollback vers la version déjà championne est refusé (erreur contrôlée).

## 6. Preuves

| Exigence | Preuve |
|---|---|
| Refus d'un candidat REJECT | `reports/scenarios/release/` et `reports/registration.json` (candidat C) |
| Éligibilité puis classement | `reports/model_selection.json` (champ `checks`) |
| Éligible n'est pas promu | scénario `2b-select-A` : KEEP_CHAMPION |
| KEEP_CHAMPION sans changement d'alias | `promotion_decision.json` : `alias_changed: false` |
| Promotion contrôlée | scénario `1c-promote-B` : `approved_by`, `from_version`, `to_version` |
| Rollback sans suppression | scénario `3c-rollback-ok` : `versions_deleted: 0` |
| Service conforme au manifeste | `reports/release_verification.json` : statut OK |
| Historique complet | `reports/release_history.jsonl` |

## 7. Limites

- Le registre MLflow est local (SQLite) et non versionné : il se reconstruit depuis `candidates/*/model.joblib` (décision D11).
- Le journal d'audit est un fichier local, non signé.
- Une promotion ou un rollback exige de reconstruire l'image (décision D10).
- Aucun déploiement progressif (canary) : la bascule est immédiate.
