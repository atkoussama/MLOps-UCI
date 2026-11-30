"""Rollback : on réaffecte l'alias champion à une version antérieure, sans rien supprimer.

Usage : python -m credit_risk_ml.registry.rollback --reason "..." --approved-by "Nom" [--to N]
        (ou : make rollback REASON="..." APPROVER="Nom" [TO=N])

Par défaut la cible est la version portant l'alias previous. Cibler la version déjà
championne est une erreur contrôlée (ce n'est pas un rollback).
"""

import argparse
import contextlib

from credit_risk_ml.modeling.tracking import check_server
from credit_risk_ml.registry.common import MODEL_NAME, check_tags, tracking_uri
from credit_risk_ml.registry.manifest import write_release_manifest
from credit_risk_ml.registry.release_log import now, write_report
from credit_risk_ml.registry.selection import load_policy


def refuse(reason: str, **extra) -> None:
    write_report("rollback_decision", {"decision": "REFUSED", "alias_changed": False,
                                       "reasons": [reason], **extra})
    print(f"REFUSÉ : {reason}")
    raise SystemExit(2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--to", default="")
    parser.add_argument("--reason", default="")
    parser.add_argument("--approved-by", default="")
    args = parser.parse_args()

    import mlflow
    from mlflow import MlflowClient
    from mlflow.exceptions import MlflowException

    policy = load_policy()
    aliases = policy["aliases"]
    if not args.reason.strip() or not args.approved_by.strip():
        refuse("un rollback exige un motif et un valideur : REASON=\"...\" APPROVER=\"...\"")
    check_server(tracking_uri())
    mlflow.set_tracking_uri(tracking_uri())
    client = MlflowClient()
    champion = client.get_model_version_by_alias(MODEL_NAME, aliases["champion"])

    try:
        target = (client.get_model_version(MODEL_NAME, args.to) if args.to
                  else client.get_model_version_by_alias(MODEL_NAME, aliases["previous"]))
    except MlflowException:
        refuse("aucune version cible : pas d'alias previous et pas de --to valide",
               champion_version=str(champion.version))
    if str(target.version) == str(champion.version):
        refuse(f"la version {target.version} est déjà championne : ce n'est pas un rollback",
               champion_version=str(champion.version))
    try:
        check_tags(dict(target.tags))  # on ne revient que vers un modèle ACCEPT
    except ValueError as exc:
        refuse(str(exc), champion_version=str(champion.version))

    client.set_registered_model_alias(MODEL_NAME, aliases["rolled_back"], champion.version)
    client.set_registered_model_alias(MODEL_NAME, aliases["champion"], target.version)
    with contextlib.suppress(MlflowException):
        client.delete_registered_model_alias(MODEL_NAME, aliases["previous"])
    client.set_model_version_tag(MODEL_NAME, champion.version, "rolled_back_at", now())
    write_report("rollback_decision", {
        "model_name": MODEL_NAME, "decision": "ROLLBACK", "alias_changed": True,
        "from_version": str(champion.version), "to_version": str(target.version),
        "reason": args.reason.strip(), "approved_by": args.approved_by.strip(),
        "versions_deleted": 0,
    })
    write_release_manifest(client, policy)
    print(f"ROLLBACK : champion v{champion.version} -> v{target.version} "
          f"({args.reason.strip()}) ; v{champion.version} conservée (alias rolled_back)")


if __name__ == "__main__":
    main()
