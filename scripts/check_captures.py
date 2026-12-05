"""Vérifie que chaque capture citée dans la matrice de preuves et le rapport existe.

Usage : python -m scripts.check_captures   (ou : make check-captures)
"""

import re
from pathlib import Path

DOCS = Path("docs")
LINK = re.compile(r"\(captures/([^)\s]+\.png)\)")


def main() -> None:
    missing, found = [], 0
    for doc in (DOCS / "matrice_preuves.md", DOCS / "rapport_final.md"):
        for name in LINK.findall(doc.read_text(encoding="utf-8")):
            if (DOCS / "captures" / name).exists():
                found += 1
            else:
                missing.append(f"{name} (cité dans {doc.name})")
    for item in sorted(set(missing)):
        print(f"  MANQUANTE : {item}")
    print(f"{found} captures présentes, {len(set(missing))} manquantes")
    raise SystemExit(1 if missing else 0)


if __name__ == "__main__":
    main()
