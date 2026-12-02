"""Simule le trafic de production en envoyant des clients à l'API.

  stable   : lot week_1 (données stables), uniquement des requêtes valides ;
  degraded : lot week_2 (ralentissement économique) + une part de requêtes mal formées.

Chaque exécution ajoute une ligne à reports/monitoring/runs.jsonl (fenêtre de temps) pour
que make operational-metrics isole les événements de ce scénario.
Usage : python -m scripts.simulate_traffic --scenario stable --url http://127.0.0.1:8000 --n 500
"""

import argparse
import json
import random
import urllib.error
import urllib.request
from collections import Counter

import pandas as pd

from credit_risk_ml.api.schemas import ClientFeatures
from credit_risk_ml.monitoring import journal

FIELDS = list(ClientFeatures.model_fields)  # SEX et MARRIAGE sont volontairement absents (D2)
WEEK = {"stable": "data/production/week_1.csv", "degraded": "data/production/week_2.csv"}
DEFAULT_INVALID = {"stable": 0.0, "degraded": 0.20}


def corrupt(payload: dict, kind: int) -> dict:
    """Quatre façons réalistes de violer le contrat d'entrée."""
    bad = dict(payload)
    if kind == 0:
        bad.pop("LIMIT_BAL")  # champ manquant
    elif kind == 1:
        bad["SEX"] = 1  # champ inconnu (extra interdit)
    elif kind == 2:
        bad["AGE"] = 5  # hors domaine
    else:
        bad["PAY_0"] = 99  # hors domaine
    return bad


def post(url: str, payload: dict) -> int:
    request = urllib.request.Request(
        f"{url}/predict", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=list(WEEK), required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--n", type=int, default=500)
    parser.add_argument("--invalid-rate", type=float, default=None)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    invalid_rate = DEFAULT_INVALID[args.scenario] if args.invalid_rate is None else args.invalid_rate

    rng = random.Random(args.seed)
    frame = pd.read_csv(WEEK[args.scenario])[FIELDS].sample(n=args.n, random_state=args.seed)
    payloads = frame.to_dict("records")
    started = journal.now_iso()
    statuses: Counter = Counter()
    for payload in payloads:
        if rng.random() < invalid_rate:
            payload = corrupt(payload, rng.randrange(4))
        try:
            statuses[post(args.url, payload)] += 1
        except OSError as exc:
            raise SystemExit(f"API injoignable sur {args.url} : lancez make serve") from exc
    ended = journal.now_iso()
    record = {"scenario": args.scenario, "source": WEEK[args.scenario], "sent": args.n,
              "invalid_rate_target": invalid_rate, "started_at": started, "ended_at": ended,
              "status_counts": {str(k): v for k, v in sorted(statuses.items())}}
    journal.append(journal.RUNS, record)
    print(f"[{args.scenario}] {args.n} requêtes envoyées : {dict(sorted(statuses.items()))}")


if __name__ == "__main__":
    main()
