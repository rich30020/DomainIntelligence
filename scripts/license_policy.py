"""Check the licences listed in a CycloneDX SBOM and write the third-party notices.

Usage:
    python scripts/license_policy.py sbom/domain-intelligence.cdx.json \
        [--notices THIRD_PARTY_NOTICES.md] [--set-version 1.0.0]

The script exits with status 1 when a component has a licence that is not
compatible with distributing Domain Intelligence under the MIT licence, or
when a licence cannot be determined.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Licences that may be redistributed together with an MIT-licensed application.
# Weak copyleft licences are accepted with the obligations listed in NOTICES:
# LGPL (Qt/PySide6, dynamically linked) and MPL-2.0 (certifi, unmodified).
ALLOWED = frozenset(
    {
        "0BSD",
        "Apache-2.0",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "CC0-1.0",
        "HPND",
        "ISC",
        "LGPL-3.0-only",
        "LGPL-3.0-or-later",
        "MIT",
        "MIT-CMU",
        "MPL-2.0",
        "PSF-2.0",
        "Unlicense",
        "Zlib",
    }
)

# Free-text licence names and trove classifiers mapped to SPDX identifiers.
NAME_TO_SPDX = {
    "License :: OSI Approved :: BSD License": "BSD-3-Clause",
    "License :: OSI Approved :: MIT License": "MIT",
    "License :: OSI Approved :: Apache Software License": "Apache-2.0",
    "License :: OSI Approved :: ISC License (ISCL)": "ISC",
    "License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0",
    "License :: OSI Approved :: Python Software Foundation License": "PSF-2.0",
    "2-clause BSD License": "BSD-2-Clause",
    "BSD License": "BSD-3-Clause",
}

# Packages whose metadata does not expose a machine-readable licence. Each
# entry records where the licence was verified.
OVERRIDES = {
    "imagehash": ("BSD-2-Clause", "METADATA 'License: 2-clause BSD License' and LICENSE file"),
}

COPYLEFT_NOTES = {
    "LGPL-3.0-only": (
        "Qt for Python (PySide6) è distribuito con licenza LGPL-3.0. L'applicazione usa le "
        "librerie Qt tramite collegamento dinamico: nella build Windows ('onedir') i file Qt "
        "sono separati dall'eseguibile e possono essere sostituiti con versioni compatibili. "
        "Il codice sorgente di Qt e PySide6 è disponibile su https://download.qt.io e "
        "https://code.qt.io/cgit/pyside/pyside-setup.git."
    ),
    "MPL-2.0": (
        "certifi è distribuito con licenza MPL-2.0 senza modifiche; il codice sorgente è "
        "disponibile su https://github.com/certifi/python-certifi."
    ),
}


@dataclass(frozen=True)
class Verdict:
    name: str
    version: str
    licence: str
    allowed: bool
    note: str = ""


def component_licence(component: dict[str, Any]) -> tuple[str, str]:
    """Return the licence expression of a component and how it was obtained."""
    override = OVERRIDES.get(component.get("name", "").lower())
    entries = component.get("licenses", []) or []
    values: list[str] = []
    for entry in entries:
        if "expression" in entry:
            values.append(entry["expression"])
            continue
        licence = entry.get("license", {})
        value = licence.get("id") or licence.get("name")
        if value:
            values.append(NAME_TO_SPDX.get(value, value))
    # Prefer SPDX ids/expressions over the duplicate trove classifier.
    spdx_values = [value for value in values if not value.startswith("License ::")]
    if spdx_values:
        return spdx_values[0], ""
    if values:
        return values[0], ""
    if override:
        return override
    return "", ""


def is_allowed(expression: str) -> bool:
    """Evaluate a simple SPDX expression (``OR`` of ``AND`` groups) against the policy."""
    if not expression:
        return False
    alternatives = expression.replace("(", " ").replace(")", " ").split(" OR ")
    return any(
        all(part.strip() in ALLOWED for part in alternative.split(" AND ") if part.strip())
        for alternative in alternatives
    )


def evaluate(sbom: dict[str, Any]) -> list[Verdict]:
    verdicts = []
    for component in sorted(sbom.get("components", []), key=lambda c: c["name"].lower()):
        licence, note = component_licence(component)
        verdicts.append(
            Verdict(
                name=component["name"],
                version=component.get("version", ""),
                licence=licence or "SCONOSCIUTA",
                allowed=is_allowed(licence),
                note=note,
            )
        )
    return verdicts


def render_notices(verdicts: list[Verdict], app_version: str) -> str:
    rows = "\n".join(f"| {item.name} | {item.version} | {item.licence} |" for item in verdicts)
    obligations = "\n\n".join(
        f"- **{spdx}**: {text}"
        for spdx, text in COPYLEFT_NOTES.items()
        if any(spdx in item.licence for item in verdicts)
    )
    today = datetime.now(UTC).date().isoformat()
    return f"""# Avvisi sui componenti di terze parti

Domain Intelligence {app_version} è distribuito con licenza MIT (vedi `LICENSE`).
L'applicazione include i componenti open source elencati qui sotto, ciascuno con
la propria licenza. L'elenco è generato automaticamente dall'SBOM (CycloneDX)
il {today}: la versione aggiornata è allegata a ogni release.

| Componente | Versione | Licenza (SPDX) |
|---|---|---|
{rows}

## Obblighi delle licenze copyleft deboli

{obligations}

I testi completi delle licenze sono inclusi nei pacchetti dei rispettivi componenti
(cartelle `*.dist-info/licenses`) e sono consultabili sui siti dei progetti.
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sbom", type=Path)
    parser.add_argument("--notices", type=Path, help="write THIRD_PARTY_NOTICES.md here")
    parser.add_argument("--set-version", help="version of the root component in the SBOM")
    args = parser.parse_args(argv)

    sbom = json.loads(args.sbom.read_text(encoding="utf-8"))
    root = sbom.setdefault("metadata", {}).setdefault("component", {})
    if args.set_version:
        root["version"] = args.set_version
        args.sbom.write_text(json.dumps(sbom, indent=2) + "\n", encoding="utf-8")

    verdicts = evaluate(sbom)
    width = max(len(item.name) for item in verdicts) if verdicts else 10
    for item in verdicts:
        mark = "OK " if item.allowed else "NO "
        note = f"  ({item.note})" if item.note else ""
        print(f"{mark} {item.name:<{width}}  {item.version:<14} {item.licence}{note}")

    rejected = [item for item in verdicts if not item.allowed]
    if args.notices:
        args.notices.write_text(render_notices(verdicts, root.get("version", "")), encoding="utf-8")
    if rejected:
        print(f"\n{len(rejected)} componenti con licenza non ammessa o sconosciuta.")
        return 1
    print(f"\nTutti i {len(verdicts)} componenti hanno licenze compatibili con MIT.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
