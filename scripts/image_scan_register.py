"""Report the register pass of the image scan: unfixed HIGH/CRITICAL findings that `.trivyignore.yaml` does not accept.

`publish-images.yml` scans the lab image twice with the same pinned Trivy. The gate (fixable HIGH/CRITICAL only, no
ignore file) fails the run. The register pass that follows reads `.trivyignore.yaml`, includes unfixed findings and
never fails; it writes a Trivy JSON report, and this script turns that report into one GitHub `::warning::` per
vulnerability id and a table in the step summary. It always exits 0: the register asks the owner to decide (add an
entry with a reason, an owner and an expiry date, or act), it does not block a release. A missing or unreadable report
is itself a warning, so a broken register pass is seen rather than read as "nothing to decide".

Usage: python scripts/image_scan_register.py REPORT.json
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SEVERITIES = ("CRITICAL", "HIGH")
REGISTER = ".trivyignore.yaml"


def _escape_data(text: str) -> str:
    """Escape a value for a GitHub workflow command, so a package name cannot end the command or start another."""
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _cell(text: str) -> str:
    """Make a value safe inside one Markdown table cell."""
    return " ".join(text.replace("|", "\\|").split())


def unaccepted(report: dict) -> list[dict[str, str]]:
    """One row per vulnerability id at HIGH or CRITICAL, with the packages it was found in, most severe first."""
    rows: dict[str, dict[str, str]] = {}
    for result in report.get("Results") or []:
        for vuln in result.get("Vulnerabilities") or []:
            severity = str(vuln.get("Severity", ""))
            if severity not in SEVERITIES:
                continue
            vid = str(vuln.get("VulnerabilityID", "")).strip()
            if not vid:
                continue
            package = f"{vuln.get('PkgName', '')} {vuln.get('InstalledVersion', '')}".strip()
            row = rows.setdefault(
                vid,
                {"id": vid, "severity": severity, "packages": "", "fixed": "", "status": str(vuln.get("Status", ""))},
            )
            if SEVERITIES.index(severity) < SEVERITIES.index(row["severity"]):
                row["severity"] = severity
            packages = [p for p in row["packages"].split(", ") if p]
            if package and package not in packages:
                packages.append(package)
            row["packages"] = ", ".join(packages)
            if vuln.get("FixedVersion") and not row["fixed"]:
                row["fixed"] = str(vuln["FixedVersion"])
    return sorted(rows.values(), key=lambda r: (SEVERITIES.index(r["severity"]), r["id"]))


def render(rows: list[dict[str, str]]) -> tuple[list[str], str]:
    """The warning lines and the step-summary Markdown for a list of rows."""
    warnings = [
        _escape_data(
            f"::warning title=Image scan register::{r['severity']} {r['id']} ({r['packages']}) is not accepted in "
            f"{REGISTER}: decide, then add an entry with a reason, an owner and an expiry date, or fix it"
        )
        for r in rows
    ]
    lines = ["### Image scan: the register pass", ""]
    if not rows:
        lines.append(f"Every unfixed HIGH or CRITICAL finding is accepted in `{REGISTER}`. Nothing to decide.")
    else:
        lines += [
            f"{len(rows)} HIGH or CRITICAL vulnerability id(s) are not accepted in `{REGISTER}`. This does not fail "
            "the run (the gate above already failed it if any of them had a fix); it asks for a decision.",
            "",
            "| Severity | Id | Packages | Fixed in | Status |",
            "| --- | --- | --- | --- | --- |",
        ]
        lines += [
            f"| {r['severity']} | {_cell(r['id'])} | {_cell(r['packages'])} | {_cell(r['fixed']) or '-'} | "
            f"{_cell(r['status']) or '-'} |"
            for r in rows
        ]
    return warnings, "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python scripts/image_scan_register.py REPORT.json", file=sys.stderr)
        return 0
    try:
        report = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        if not isinstance(report, dict):
            raise ValueError("the report is not a JSON object")
    except (OSError, ValueError) as error:
        reason = type(error).__name__
        print(f"::warning title=Image scan register::the register pass left no readable report ({reason})")
        return 0
    warnings, summary = render(unaccepted(report))
    for line in warnings:
        print(line)
    print(summary)
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
