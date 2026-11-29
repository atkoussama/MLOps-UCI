<a id="haut"></a>

# Risque de défaut de paiement sur carte de crédit

Une chaîne MLOps traçable, validée et exploitable autour d'un modèle volontairement simple.

Projet d'évaluation MLOps (ENSIAS, GL-M326).

## Sommaire

- [À propos du projet](#a-propos)
- [La cible choisie](#cible)
- [Technologies](#technologies)
- [Démarrage](#demarrage)
- [Arborescence](#arborescence)
- [Avancement](#avancement)
- [Limites](#limites)
- [Équipe](#equipe)

<a id="a-propos"></a>

## À propos du projet

Le MLOps applique les pratiques DevOps au machine learning : on suit le **code**, mais aussi les
**données** et le **modèle**. L'objectif n'est pas d'obtenir le modèle le plus complexe, mais de
pouvoir :

- reproduire une expérience ;
- accepter ou rejeter un modèle avec des règles explicites ;
- le servir par une API et revenir en arrière ;
- le surveiller en production et décider quoi faire.

<a id="cible"></a>

## La cible choisie

**Problème** : prévoir si un client d'une banque émettrice de cartes fera défaut le mois suivant.

| Élément | Choix |
|---|---|
| Bénéficiaire | équipe risque de la banque |
| Décision | déclencher ou non une action préventive, validée par un analyste |
| Cible | `default_next_month` (1 = défaut le mois suivant) |
| Type | classification binaire, environ 22 % de défauts |
| Métrique principale | recall sur la classe « défaut », avec un F1 minimal |
| Coûts (hypothèses) | défaut manqué = 5, fausse alerte = 1 |
| Données | [UCI, Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) : 30 000 clients, 23 variables, Taïwan, 2005 |

Détails : [cadrage métier](docs/cadrage_metier.md) et
[journal de décisions](docs/journal_decisions.md).

<p align="right">(<a href="#haut">retour en haut</a>)</p>

<a id="technologies"></a>

## Technologies

Python 3.13, uv, Make, pandas, scikit-learn, MLflow, DVC, Pandera, pytest, ruff, FastAPI,
Pydantic, Prometheus. Docker, GitHub Actions et Grafana sont prévus.

<a id="demarrage"></a>

## Démarrage

### Prérequis

Linux, macOS ou WSL2 Ubuntu, avec `git`, `make` et [`uv`](https://docs.astral.sh/uv/).

### Installation

```bash
git clone <adresse-du-depot> projet-mlops
cd projet-mlops
make install
make doctor
make test
```

### Commandes disponibles

| Commande | Rôle |
|---|---|
| `make install` | installe les dépendances verrouillées |
| `make doctor` | vérifie l'environnement |
| `make test` | lance les tests |
| `make lint` | vérifie le style du code |
| `make mlflow-server` | démarre MLflow sur `http://127.0.0.1:5000` |

<p align="right">(<a href="#haut">retour en haut</a>)</p>

<a id="arborescence"></a>

## Arborescence

| Dossier | Contenu prévu |
|---|---|
| `credit_risk_ml/` | code : données, modélisation, API, registre, monitoring |
| `configs/` | paramètres |
| `data/` | données |
| `scripts/` | scripts utilitaires |
| `tests/` | tests automatisés |
| `candidates/`, `quality_gates/` | modèles candidats et règles d'acceptation |
| `contracts/` | contrat de l'API |
| `observability/` | monitoring |
| `reports/` | rapports générés |
| `docs/` | cadrage, décisions et captures |

<a id="avancement"></a>

## Avancement

- [x] Squelette du projet
- [x] Cadrage métier
- [ ] Données et protocole d'évaluation
- [ ] Pipeline reproductible et traçabilité
- [ ] Tests, validation et quality gate
- [ ] API de prédiction
- [ ] Docker et CI
- [ ] Monitoring, dérive et feedback
- [ ] Release, promotion et rollback

<a id="limites"></a>

## Limites

- Données de 2005 à Taïwan : support pédagogique, **pas un modèle de crédit réel**.
- La dérive et les labels différés seront **simulés**.
- Les coûts sont des hypothèses.
- Aucune évaluation d'équité n'a encore été réalisée.

<a id="equipe"></a>

## Équipe

| Membre | Rôle |
|---|---|
| Oussama Ait Elkabir | personne 1 : construire (cadrage, données, pipeline, API, CI) |
| Akram | personne 2 : exploiter (monitoring, feedback, release) |

<p align="right">(<a href="#haut">retour en haut</a>)</p>
