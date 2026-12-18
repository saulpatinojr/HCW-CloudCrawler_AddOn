"""Report the register pass of the image scan: unfixed HIGH/CRITICAL findings that `.trivyignore.yaml` does not accept.

`publish-images.yml` scans the lab image twice with the same pinned Trivy. The gate (fixable HIGH/CRITICAL only, no
ignore file) fails the run. The register pass that follows reads `.trivyignore.yaml`, includes unfixed findings and
does not fail the run; it writes a Trivy JSON report, and this script turns that report into one GitHub `::warning::`
per vulnerability id and a table in the step summary. It exits 0 on every input: the register asks the owner to decide
(add an entry with a reason, an owner and an expiry date, or act), it does not block a release. If it breaks, the
report shows a warning: a missing or unreadable report, a report that is not a Trivy report (no `Results` and no
`SchemaVersion`), entries of an unexpected shape and a step summary that cannot be written each give a warning, so a
broken register pass is seen rather than read as "nothing to decide".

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
    """Make a value safe inside one Markdown table cell: backslashes first, so an existing `\\|` cannot become an
    escaped backslash followed by a bare pipe, then pipes; every line break and run of spaces becomes one space."""
    return " ".join(text.replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").split())


def _items(container: object, key: str) -> tuple[list[dict], int]:
    """The dict entries of `container[key]` when it is a list, and how many entries had another shape."""
    value = container.get(key) if isinstance(container, dict) else None
    if value is None:
        return [], 0
    if not isinstance(value, list):
        return [], 1
    items = [item for item in value if isinstance(item, dict)]
    return items, len(value) - len(items)


def unaccepted(report: dict) -> list[dict[str, str]]:
    """One row per vulnerability id at HIGH or CRITICAL, with the packages it was found in, most severe first.

    Entries that are not of Trivy's shape are skipped here; `odd_entries` counts them so the caller can warn."""
    rows: dict[str, dict[str, str]] = {}
    results, _ = _items(report, "Results")
    for result in results:
        vulns, _ = _items(result, "Vulnerabilities")
        for vuln in vulns:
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


def odd_entries(report: dict) -> int:
    """How many `Results` or `Vulnerabilities` entries (or whole lists) were not of the shape Trivy writes."""
    results, odd = _items(report, "Results")
    for result in results:
        odd += _items(result, "Vulnerabilities")[1]
    return odd


def render(rows: list[dict[str, str]], skipped: int = 0) -> tuple[list[str], str]:
    """The warning lines and the step-summary Markdown for a list of rows; `skipped` entries had an unexpected shape."""
    warnings = [
        _escape_data(
            f"::warning title=Image scan register::{r['severity']} {r['id']} ({r['packages']}) is not accepted in "
            f"{REGISTER}: decide, then add an entry with a reason, an owner and an expiry date, or fix it"
        )
        for r in rows
    ]
    lines = ["### Image scan: the register pass", ""]
    if skipped:
        lines += [
            f"**{skipped} entr(ies) in the report were not of the shape Trivy writes and were skipped**, so this table "
            "may be incomplete; read the register pass's log.",
            "",
        ]
    if not rows and not skipped:
        lines.append(f"Every unfixed HIGH or CRITICAL finding is accepted in `{REGISTER}`. Nothing to decide.")
    elif not rows:
        lines.append(f"No HIGH or CRITICAL finding outside `{REGISTER}` was read from the entries that could be read.")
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
    """Report the register pass; exits 0 on every input, and anything unexpected becomes one warning."""
    try:
        return _main(argv)
    except Exception as error:  # noqa: BLE001 - does not fail the run; if it breaks, the report shows a warning
        print(f"::warning title=Image scan register::the report could not be read ({type(error).__name__})")
        return 0


def _main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python scripts/image_scan_register.py REPORT.json", file=sys.stderr)
        print("::warning title=Image scan register::the report step was called without exactly one report path")
        return 0
    try:
        report = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        if not isinstance(report, dict):
            raise ValueError("the report is not a JSON object")
        if "Results" not in report and "SchemaVersion" not in report:
            raise ValueError("the report has neither Results nor SchemaVersion")
    except (OSError, ValueError) as error:
        reason = type(error).__name__
        print(f"::warning title=Image scan register::the register pass left no readable report ({reason})")
        return 0
    odd = odd_entries(report)
    if odd:
        print(
            f"::warning title=Image scan register::{odd} entr(ies) in the report are not of the shape Trivy writes and "
            "were skipped; read the register pass's log"
        )
    warnings, summary = render(unaccepted(report), odd)
    for line in warnings:
        print(line)
    print(summary)
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        try:
            with open(target, "a", encoding="utf-8") as handle:
                handle.write(summary)
        except OSError as error:
            reason = type(error).__name__
            print(f"::warning title=Image scan register::the step summary could not be written ({reason})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
