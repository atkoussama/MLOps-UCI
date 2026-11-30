"""Promotion contrôlée : l'alias champion ne bouge que sur une sélection PROMOTE valide.

Usage : python -m credit_risk_ml.registry.promotion --approved-by "Prénom Nom"
        (ou : make promote APPROVER="Prénom Nom")

Garde-fous :
  - la sélection (reports/model_selection.json) doit exister et ne pas être périmée ;
  - KEEP_CHAMPION / NOT_ELIGIBLE : l'alias n'est PAS modifié ;
  - PROMOTE ne déplace que l'alias champion (l'ancien champion reçoit l'alias previous) ;
  - aucune version n'est supprimée ; une validation humaine est exigée par la politique.
"""

import argparse
import json
from pathlib import Path

from credit_risk_ml.registry.common import MODEL_NAME, check_tags, tracking_uri
from credit_risk_ml.registry.manifest import write_release_manifest
from credit_risk_ml.registry.release_log import now, write_report
from credit_risk_ml.registry.selection import load_policy

SELECTION = Path("reports/model_selection.json")


def refuse(reason: str, **extra) -> None:
    write_report("promotion_decision", {"decision": "REFUSED", "alias_changed": False,
                                        "reasons": [reason], **extra})
    print(f"REFUSÉ : {reason}")
    raise SystemExit(2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--approved-by", default="")
    args = parser.parse_args()

    import mlflow
    from mlflow import MlflowClient
    from mlflow.exceptions import MlflowException

    from credit_risk_ml.modeling.tracking import check_server

    policy = load_policy()
    aliases = policy["aliases"]
    if not SELECTION.exists():
        refuse("aucune sélection : lancez d'abord make select")
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))

    check_server(tracking_uri())
    mlflow.set_tracking_uri(tracking_uri())
    client = MlflowClient()
    try:
        champion = client.get_model_version_by_alias(MODEL_NAME, aliases["champion"])
        challenger = client.get_model_version_by_alias(MODEL_NAME, aliases["challenger"])
    except MlflowException:
        refuse("champion ou challenger introuvable : sélection périmée")

    # Sélection périmée : les alias ont bougé depuis make select.
    if (str(champion.version) != selection["champion"]["version"]
            or str(challenger.version) != selection["challenger"]["version"]):
        refuse("sélection périmée : relancez make select", selection_decision=selection["decision"])

    base = {
        "model_name": MODEL_NAME,
        "selection_decision": selection["decision"],
        "champion_version": str(champion.version),
        "challenger_version": str(challenger.version),
        "selection_reasons": selection["reasons"],
    }
    if selection["decision"] != "PROMOTE":
        write_report("promotion_decision", {**base, "decision": selection["decision"],
                                            "alias_changed": False})
        print(f"{selection['decision']} : l'alias champion reste sur la version {champion.version}")
        return

    if policy["promotion"].get("require_human_approval") and not args.approved_by.strip():
        refuse("validation humaine requise : make promote APPROVER=\"Prénom Nom\"", **base)
    check_tags(dict(challenger.tags))  # dernier contrôle : ACCEPT et manifeste complet

    # Ordre voulu : previous (sauvegarde) -> champion (bascule) -> nettoyage du challenger.
    client.set_registered_model_alias(MODEL_NAME, aliases["previous"], champion.version)
    client.set_registered_model_alias(MODEL_NAME, aliases["champion"], challenger.version)
    client.delete_registered_model_alias(MODEL_NAME, aliases["challenger"])
    client.set_model_version_tag(MODEL_NAME, challenger.version, "promoted_from",
                                 str(champion.version))
    client.set_model_version_tag(MODEL_NAME, challenger.version, "promoted_at", now())
    write_report("promotion_decision", {**base, "decision": "PROMOTE", "alias_changed": True,
                                        "approved_by": args.approved_by.strip(),
                                        "from_version": str(champion.version),
                                        "to_version": str(challenger.version)})
    write_release_manifest(client, policy)
    print(f"PROMOTE : champion v{champion.version} -> v{challenger.version} "
          f"(validé par {args.approved_by.strip()}) ; ancien champion = alias previous")


if __name__ == "__main__":
    main()
