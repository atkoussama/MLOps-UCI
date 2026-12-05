"""Génère les documents d'incident à partir des rapports JSON : cohérence garantie.

  docs/incident-timeline.md  chronologie ; docs/postmortem.md  analyse après incident ;
  docs/runbook.md            procédure ; docs/synthese_p2.md  chiffres clés.

Dates, métriques, responsable et condition de réévaluation sont LUS dans action.json, les
rapports de dérive et de performance : ils ne peuvent pas diverger d'un document à l'autre.
Usage : python -m scripts.gen_incident_docs   (ou : make incident-docs)
"""

import json
from pathlib import Path

import yaml

from credit_risk_ml.monitoring.operational import load_config

MON = Path("reports/monitoring")
DOCS = Path("docs")
FILES = {"timeline": DOCS / "incident-timeline.md", "postmortem": DOCS / "postmortem.md",
         "runbook": DOCS / "runbook.md", "synthese": DOCS / "synthese_p2.md"}


def read(path: Path, optional: bool = False):
    if not path.exists():
        if optional:
            return None
        raise SystemExit(f"Rapport absent : {path} (voir docs/decision_operationnelle.md pour l'ordre)")
    return json.loads(path.read_text(encoding="utf-8"))


def load_context() -> dict:
    ctx = {
        "config": load_config(),
        "drift": read(MON / "drift_report.json"),
        "perf1": read(MON / "performance_week_1.json"), "perf2": read(MON / "performance_week_2.json"),
        "action": read(MON / "action.json"), "retrain": read(MON / "retraining_result.json"),
        "request": read(MON / "retrain_request.json"),
        "selection": read(Path("reports/model_selection.json")),
        "promotion": read(Path("reports/promotion_decision.json")),
        "manifest": read(Path("reports/release_manifest.json")),
        "ops": read(MON / "operational_metrics_degraded.json", optional=True),
        "gate": yaml.safe_load(Path("configs/quality_gate.yaml").read_text(encoding="utf-8"))["rules"],
    }
    if ctx["selection"]["challenger"]["candidate"] != ctx["retrain"]["retrained"]["candidate"]:
        raise SystemExit("La dernière sélection ne concerne pas le candidat ré-entraîné : "
                         "relancez make register CANDIDATE=D ALIAS=challenger puis make select")
    return ctx


def pct(value: float) -> str:
    return f"{value * 100:.1f} %".replace(".", ",")


def num(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def stamp(report: dict) -> str:
    return report["timestamp"][:16].replace("T", " ") + " UTC"


def facts(ctx: dict) -> dict:
    perf2, drift, action = ctx["perf2"], ctx["drift"], ctx["action"]
    champ, test = perf2["champion"]["metrics"], perf2["champion"]["test_reference"]
    previous = perf2["previous"]
    holdout = ctx["retrain"]
    return {
        "owner": action["owner"], "action": action["action"], "reeval": action["reevaluate_when"],
        "scored": perf2["scored_on"], "labels": perf2["labels_available_on"], "delay": perf2["label_delay_days"],
        "drifted": ", ".join(drift["incident"]["drifted_features"]), "n_drifted": drift["incident"]["drifted_count"],
        "tested": drift["incident"]["tested"], "champion": f"B (version {ctx['manifest']['version']})",
        "violated": ", ".join(perf2["assessment"]["violated_rules"]),
        "cost": num(champ["cost_per_client"]), "cost_test": num(test["cost_per_client"]),
        "increase": pct(perf2["assessment"]["cost_increase_vs_test"]),
        "precision": num(champ["precision"]), "recall": num(champ["recall"]),
        "pred_rate": pct(champ["predicted_positive_rate"]), "real_rate": pct(perf2["positive_rate_actual"]),
        "prev_cost": num(previous["metrics"]["cost_per_client"]) if previous else "n/a",
        "psi": {f["feature"]: num(f["week_2"]) for f in drift["comparison"] if f["week_2_drifted"]},
        "hold_champion": num(holdout["champion"]["holdout_metrics"]["cost_per_client"]),
        "hold_d": num(holdout["retrained"]["holdout_metrics"]["cost_per_client"]),
        "gain": num(holdout["holdout_cost_gain"]), "verdict": holdout["status"],
        "extra_fp": champ["fp"] - ctx["perf1"]["champion"]["metrics"]["fp"],
    }


def build_timeline(ctx: dict) -> str:
    f, p1, p2 = facts(ctx), ctx["perf1"], ctx["perf2"]
    rows = [
        (p1["scored_on"], ("Lot week_1 traité (contrôle négatif) : dérive "
         f"{ctx['drift']['negative_control']['status']}, performance {p1['assessment']['status']} "
         f"(coût {num(p1['champion']['metrics']['cost_per_client'])})"),
         "`drift_report_week_1.json`, `performance_week_1.json`", stamp(p1)),
        (f["scored"], f"Lot week_2 traité ; dérive {ctx['drift']['incident']['status']} sur "
         f"{f['n_drifted']}/{f['tested']} variables : {f['drifted']} (PSI " +
         ", ".join(f"{k} {v}" for k, v in f["psi"].items()) + ")",
         "`drift_report_week_2.json`, `drift_report.json`", stamp(ctx["drift"])),
        (f["scored"], ("Décision à ce stade : aucun label disponible, on archive le rapport de dérive "
         "(COLLECT_LABELS) et on attend"), "`drift_report.json` (archivé dans Git)", "—"),
        (f["labels"], (f"Labels de la semaine 2 disponibles (délai de {f['delay']} jours, dates simulées) ; "
         f"performance {p2['assessment']['status']} : précision {f['precision']}, coût {f['cost']} "
         f"({f['increase']} au-dessus du test) ; règles violées : {f['violated']}"),
         "`performance_week_2.json`", stamp(p2)),
        (f["labels"], f"Version précédente A : coût {f['prev_cost']} sur ce lot, donc pas meilleure : pas de rollback",
         "`performance_week_2.json` (champ `previous`)", stamp(p2)),
        (f["labels"], f"Décision **{f['action']}** ; responsable : {f['owner']}", "`action.json`, `retrain_request.json`",
         stamp(ctx["action"])),
        (f["labels"], (f"Candidat D ré-entraîné ; quality gate {ctx['retrain']['retrained']['gate_decision']} ; gain sur le "
         f"contrôle de la semaine 2 : {f['gain']} (coût {f['hold_champion']} → {f['hold_d']}) : verdict {f['verdict']}"),
         "`retraining_result.json`", stamp(ctx["retrain"])),
        (f["labels"], (f"Politique de release : {ctx['selection']['decision']} ; "
         f"le champion {f['champion']} reste en place"), "`model_selection.json`, `promotion_decision.json`",
         stamp(ctx["promotion"])),
    ]
    lines = ["# Chronologie de l'incident (semaine 2)", "",
             ("Document généré par `scripts/gen_incident_docs.py` depuis les rapports JSON. "
             "Les dates du scénario sont **simulées** ; la colonne « Exécuté » donne l'heure réelle de production de la preuve."), "",
             "| Date (simulée) | Événement | Preuve | Exécuté |", "|---|---|---|---|"]
    lines += [f"| {d} | {e} | {pr} | {x} |" for d, e, pr, x in rows]
    lines += ["", f"**Responsable :** {f['owner']} · **Réévaluation :** {f['reeval']}", ""]
    return "\n".join(lines)


def build_postmortem(ctx: dict) -> str:
    f, p2, p1 = facts(ctx), ctx["perf2"], ctx["perf1"]
    ops = ctx["ops"]
    service = ""
    if ops:
        m = ops["metrics"]
        service = (f"- Côté service, le scénario dégradé a refusé {pct(m['invalid_input_rate'])} des requêtes (422) "
                   f"avec un statut `{ops['status']}`.\n")
    return f"""# Postmortem : dérive de la semaine 2

*Analyse sans recherche de coupable. Document généré depuis les rapports JSON ; dates du scénario simulées.*

## Résumé
Le lot de la semaine 2 (traité le {f['scored']}) diffère nettement du lot stable : {f['n_drifted']} variables sur
{f['tested']} dérivent ({f['drifted']}). Une fois les labels disponibles ({f['labels']}), le champion {f['champion']} se révèle
**dégradé** : précision {f['precision']}, coût par client {f['cost']} contre {f['cost_test']} sur le test
({f['increase']} de plus). La décision retenue est **{f['action']}** ; le ré-entraînement n'apporte pas de gain suffisant
(verdict `{f['verdict']}`) : le champion reste en place.

## Impact
- Le modèle prédit {f['pred_rate']} de défauts alors que la réalité est de {f['real_rate']} : il **sur-alerte**.
- Par rapport à la semaine stable, {f['extra_fp']} fausses alertes supplémentaires sur {p2['rows']} clients.
- Le recall reste bon ({f['recall']}) : les défauts réels ne sont pas davantage manqués.
{service}
## Détection
- La dérive est détectée **sans labels** le jour du traitement du lot ({f['scored']}), par le PSI de `drift_report.json`.
- La performance n'est mesurable qu'à l'arrivée des labels, soit {f['delay']} jours plus tard (simulé).

## Cause
**Non établie.** Le scénario simule un ralentissement économique : retards de paiement en hausse (`PAY_0`) et limites de crédit
réduites (`LIMIT_BAL`). Les labels, eux, n'ont pas changé : seules les entrées ont été modifiées. Sur des données réelles,
il faudrait déterminer si la population, le produit ou la qualité des données amont a changé.

## Ce qui a bien fonctionné
- Le lot stable ne déclenche aucune alerte (contrôle négatif) : la détection ne crie pas au loup.
- La règle « au moins 2 variables » a transformé deux dérives en une alerte unique et lisible.
- La décision est **traçable** : `action.json` contient la règle retenue, les preuves disponibles et manquantes.
- Le rollback a été écarté sur preuve : la version précédente fait moins bien sur ce lot (coût {f['prev_cost']}).
- Le ré-entraînement a été évalué sur un contrôle jamais vu, et non promu faute de gain.

## Ce qui a moins bien fonctionné
- Les labels arrivent {f['delay']} jours après la dérive : pendant ce délai, le modèle sur-alerte sans qu'on puisse le mesurer.
- Un seul lot étiqueté, sans intervalle de confiance : la règle de coût (+{f['increase']}) est proche de son seuil.
- Le ré-entraînement ne corrige pas la sur-alerte : le problème vient des entrées, pas de la relation apprise.

## Actions
| Action | Responsable | Statut | Preuve |
|---|---|---|---|
| Ré-entraîner avec les labels de la semaine 2 | {f['owner']} | Fait : gain {f['gain']}, verdict {f['verdict']} | `retraining_result.json` |
| Ne pas promouvoir D (politique de release) | {f['owner']} | Fait : {ctx['selection']['decision']} | `promotion_decision.json` |
| Enquêter sur la qualité des données amont (`PAY_0`, `LIMIT_BAL`) | {f['owner']} | À faire | à réévaluer : {f['reeval']} |
| Réduire le délai d'obtention des labels ou ajouter un indicateur avancé | {f['owner']} | À étudier | : |
| Disposer de plusieurs lots étiquetés avant de fixer les seuils | {f['owner']} | À étudier | : |

## Condition de réévaluation
{f['reeval']}

## Chiffres clés
| | Test | Semaine 1 | Semaine 2 |
|---|---|---|---|
| Précision | {num(p2['champion']['test_reference']['precision'])} | {num(p1['champion']['metrics']['precision'])} | {f['precision']} |
| Coût par client | {f['cost_test']} | {num(p1['champion']['metrics']['cost_per_client'])} | {f['cost']} |
| Défauts prédits | — | {pct(p1['champion']['metrics']['predicted_positive_rate'])} | {f['pred_rate']} |
"""


def build_runbook(ctx: dict) -> str:
    cfg, f = ctx["config"], facts(ctx)
    slo, drift, gate = cfg["service"]["slo"], cfg["drift"], ctx["gate"]
    alerts = "\n".join(f"| {name} | {cfg['decisions'][key]} |" for name, key in (
        ("`ApiDown`, `ModelNotLoaded`", "availability"), ("`PredictLatencyP95High`", "p95_latency_ms"),
        ("`Error5xxRateHigh`", "rate_5xx"), ("`InvalidInputRateHigh`", "invalid_input_rate"),
        ("`PositiveRateShift`", "positive_rate_shift")))
    return f"""# Runbook : que faire quand une alerte tombe

*Généré depuis `configs/monitoring.yaml` et les rapports JSON.*

**Responsable :** {f['owner']} · **Revue :** {cfg['review_frequency']} · **Stack :** `make observability-up`

## 1. Alertes du service (Prometheus)
Seuils : p95 ≤ {slo['p95_latency_ms']} ms · 5xx ≤ {pct(slo['max_rate_5xx'])} · disponibilité ≥ {pct(slo['min_availability'])} ·
entrées refusées ≤ {pct(slo['max_invalid_input_rate'])}.

| Alerte | Décision |
|---|---|
{alerts}

Vérifier ensuite : `make observability-check` puis `make verify-release`.

## 2. Alerte de dérive (`make monitor`)
Seuils : PSI ≥ {drift['measures']['numeric']['threshold']} (numériques), écart de fréquence ≥ {drift['measures']['categorical']['threshold']}
(catégorielles). Une seule variable en dérive = `WATCH` (surveiller) ; au moins {drift['alert_rule']['min_drifted_features']} = `ALERT`.
1. `make monitor` et **archiver** les rapports (`git commit`) avant de regarder les labels.
2. Attendre les labels ; `make performance-week2` ; `make action`.
3. Appliquer la décision de `reports/monitoring/action.json` (section 5).

## 3. Performance dégradée
Dégradée si l'une de ces règles est violée sur le lot étiqueté : recall ≥ {gate['min_recall']} · précision ≥ {gate['min_precision']} ·
F1 ≥ {gate['min_f1']} · coût par client ≤ {gate['max_cost_per_client']} · coût ≤ {pct(1 + cfg['performance']['max_cost_increase_vs_test'])} du coût mesuré sur le test.

## 4. Rollback
Seulement si la version précédente fait mieux sur le lot étiqueté.
`make rollback REASON="..." APPROVER="Nom"`, puis `make bundle && make docker-build`, `make release-manifest`, `make verify-release`.
Un rollback sans motif, sans valideur ou vers la version déjà championne est refusé.

## 5. Actions possibles (`action.json`)
| Action | Procédure |
|---|---|
""" + "\n".join(f"| `{k}` | {v} |" for k, v in cfg["action"]["descriptions"].items()) + f"""

## 6. Ré-entraînement
`make feedback-split` → commit → `make retrain` → `make retraining-result` → `make register CANDIDATE=D ALIAS=challenger` →
`make select` → `make promote APPROVER="Nom"`. Promotion seulement si le quality gate accepte **et** le gain sur le contrôle
atteint {cfg['retraining']['success_criteria']['holdout_cost_gain']}.

## 7. Dernier incident
Action {f['action']} le {f['labels']} (simulé). Réévaluation : {f['reeval']}. Voir `postmortem.md` et `incident-timeline.md`.
"""


def build_synthese(ctx: dict) -> str:
    f, p1, p2, r = facts(ctx), ctx["perf1"], ctx["perf2"], ctx["retrain"]
    m1, m2 = p1["champion"]["metrics"], p2["champion"]["metrics"]
    return f"""# Synthèse chiffrée de la partie P2

*Générée depuis les rapports JSON : ne pas éditer.*

| Mesure | Semaine 1 (stable) | Semaine 2 (incident) |
|---|---|---|
| Dérive | {ctx['drift']['negative_control']['status']} ({ctx['drift']['negative_control']['drifted_count']}/{f['tested']}) | {ctx['drift']['incident']['status']} ({f['n_drifted']}/{f['tested']} : {f['drifted']}) |
| Recall | {num(m1['recall'])} | {num(m2['recall'])} |
| Précision | {num(m1['precision'])} | {num(m2['precision'])} |
| Coût par client | {num(m1['cost_per_client'])} | {num(m2['cost_per_client'])} |
| Défauts prédits | {pct(m1['predicted_positive_rate'])} | {pct(m2['predicted_positive_rate'])} |
| Performance | {p1['assessment']['status']} | {p2['assessment']['status']} |

**Décision :** {f['action']} (responsable {f['owner']}) · **Réévaluation :** {f['reeval']}

| Ré-entraînement (contrôle de la semaine 2) | Valeur |
|---|---|
| Coût par client du champion | {f['hold_champion']} |
| Coût par client du candidat D | {f['hold_d']} |
| Gain (critère {r['criteria']['holdout_cost_gain']}) | {f['gain']} |
| Quality gate de D | {r['retrained']['gate_decision']} |
| Verdict | {f['verdict']} |
| Décision de la politique de release | {ctx['selection']['decision']} |
| Champion servi | {f['champion']} |
"""


BUILDERS = {"timeline": build_timeline, "postmortem": build_postmortem,
            "runbook": build_runbook, "synthese": build_synthese}


def main() -> None:
    ctx = load_context()
    for name, builder in BUILDERS.items():
        FILES[name].write_text(builder(ctx), encoding="utf-8")
        print(f"Écrit : {FILES[name]}")


if __name__ == "__main__":
    main()
