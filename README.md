<a id="haut"></a>

<div align="center">

<h1>Risque de défaut de paiement sur carte de crédit</h1>

<p>
  Une chaîne MLOps traçable, validée et exploitable autour d'un modèle volontairement simple.<br>
  Projet d'évaluation MLOps (ENSIAS, GL-M326)<br><br>
  <a href="docs/cadrage_metier.md"><strong>Explorer la documentation »</strong></a>
</p>

</div>

<details>
  <summary>Sommaire</summary>
  <ol>
    <li><a href="#a-propos">À propos du projet</a>
      <ul>
        <li><a href="#cible">La cible choisie</a></li>
        <li><a href="#technologies">Construit avec</a></li>
      </ul>
    </li>
    <li><a href="#demarrage">Démarrage</a></li>
    <li><a href="#utilisation">Utilisation</a></li>
    <li><a href="#arborescence">Arborescence</a></li>
    <li><a href="#avancement">Feuille de route</a></li>
    <li><a href="#limites">Limites</a></li>
    <li><a href="#equipe">Équipe</a></li>
    <li><a href="#remerciements">Remerciements</a></li>
  </ol>
</details>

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

### La cible choisie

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

### Construit avec

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![MLflow](https://img.shields.io/badge/MLflow-0194E2?style=for-the-badge&logo=mlflow&logoColor=white)
![DVC](https://img.shields.io/badge/DVC-13ADC7?style=for-the-badge&logo=dvc&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&logo=pydantic&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?style=for-the-badge&logo=prometheus&logoColor=white)
![Grafana (prévu)](https://img.shields.io/badge/Grafana_(prévu)-F46800?style=for-the-badge&logo=grafana&logoColor=white)

Aussi : uv, Make, Pandera et ruff.

<p align="right">(<a href="#haut">retour en haut</a>)</p>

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

<p align="right">(<a href="#haut">retour en haut</a>)</p>

<a id="utilisation"></a>

## Utilisation

**Commande unique du pipeline** (tests, validation, entraînement, quality gate) :

```bash
make install && make pipeline
```

Preuves : [matrice](docs/matrice_preuves.md) et [rapport](docs/rapport_final.md).

| Commande | Rôle |
|---|---|
| `make install` | installe les dépendances verrouillées |
| `make doctor` | vérifie l'environnement |
| `make test` | lance les tests |
| `make lint` | vérifie le style du code |
| `make fit-proof` | vérifie l'absence de fuite |
| `make train` | entraîne le candidat A et trace le run |
| `make candidates` | entraîne les candidats A, B et C |
| `make pipeline` | tests puis pipeline DVC jusqu'au quality gate |
| `make register-initial` | enregistre le candidat A comme `champion` |
| `make serve` | démarre l'API sur `http://127.0.0.1:8000` |
| `make bundle` | exporte le champion pour l'image Docker |
| `make docker-build` / `make docker-smoke` | construit puis teste le conteneur |
| `make mlflow-server` | démarre MLflow sur `http://127.0.0.1:5000` |

<p align="right">(<a href="#haut">retour en haut</a>)</p>

<a id="arborescence"></a>

## Arborescence

| Dossier | Contenu |
|---|---|
| `credit_risk_ml/` | code : données, modélisation, API, registre, monitoring |
| `configs/` | paramètres |
| `data/` | données |
| `scripts/` | scripts utilitaires |
| `tests/` | tests automatisés |
| `candidates/`, `quality_gates/` | modèles candidats et règles d'acceptation |
| `contracts/` | contrat de l'API |
| `observability/` | monitoring (à venir) |
| `reports/` | rapports générés |
| `serving/` | paquet de modèle pour l'image Docker |
| `docs/` | cadrage, décisions et captures |

<a id="avancement"></a>

## Feuille de route

- [x] Squelette du projet
- [x] Cadrage métier
- [x] Données et protocole d'évaluation
- [x] Pipeline reproductible et traçabilité
- [x] Tests, validation et quality gate
- [x] API de prédiction
- [x] Docker et CI
- [x] Monitoring, dérive et feedback
- [x] Release, promotion et rollback

Guide d'exploitation de la partie « promouvoir et opérer » : [docs/guide_p2.md](docs/guide_p2.md). Démonstration : `make demo`.

<a id="limites"></a>

## Limites

- Données de 2005 à Taïwan : support pédagogique, **pas un modèle de crédit réel**.
- La dérive de la semaine 2 et la date des labels sont **simulées**.
- Les coûts sont des hypothèses.
- Aucune évaluation d'équité n'a encore été réalisée.

<a id="equipe"></a>

## Équipe

<a href="https://github.com/atkoussama"><img src="https://github.com/atkoussama.png?size=64" width="48" height="48" alt="Photo GitHub d'Oussama" align="middle"></a>&nbsp; <a href="https://github.com/atkoussama"><strong>Oussama Ait Elkabir</strong></a>

<a href="https://github.com/Akram-Alm"><img src="https://github.com/Akram-Alm.png?size=64" width="48" height="48" alt="Photo GitHub d'Akram" align="middle"></a>&nbsp; <a href="https://github.com/Akram-Alm"><strong>Akram AL OUMAMI</strong></a>

<p align="right">(<a href="#haut">retour en haut</a>)</p>

<a id="remerciements"></a>

## Remerciements

- [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) pour le jeu de données

<p align="right">(<a href="#haut">retour en haut</a>)</p>
