"""The image scan's accepted-risk register (`.trivyignore.yaml`) and the two Trivy passes in `publish-images.yml`.

The gate pass fails the run on any HIGH or CRITICAL finding that has a fix (`ignore-unfixed: true`) and reads no ignore
file, so nothing written in the register can hide a fixable finding. The register pass after it scans again with the
unfixed findings included and the register as its ignore file; it does not fail the run (if it breaks, the report
shows a warning) and reports every finding the register does not accept (`scripts/image_scan_register.py`). These
tests hold the register's entries to their rules (every field, a reason long enough to check, an owner, a real date
that is neither past nor more than 180 days ahead, no duplicate ids) and the workflow to that shape. They are static
checks of the files; how Trivy and GitHub behave on a run is recorded in VALIDATION.md.
"""

from __future__ import annotations

import importlib.util
import json
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REGISTER = ROOT / ".trivyignore.yaml"
WORKFLOW = ROOT / ".github" / "workflows" / "publish-images.yml"
TRIVY_ACTION = "aquasecurity/trivy-action@"
MAX_DAYS_AHEAD = 180
REQUIRED = ("id", "statement", "owner", "expired_at")
OPTIONAL = ("paths", "purls")
OWNER_OF_RECORD = "saulpatinojr"
VULN_ID = re.compile(r"^(CVE-\d{4}-\d{4,}|GHSA(-[23456789cfghjmpqrvwx]{4}){3}|DSA-\d+-\d+|DLA-\d+-\d+)$")

_spec = importlib.util.spec_from_file_location("image_scan_register", ROOT / "scripts" / "image_scan_register.py")
assert _spec is not None and _spec.loader is not None
report_script = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(report_script)


def parse_register(text: str) -> list[dict[str, str]]:
    """Read the register: a `vulnerabilities:` list of flat entries; scalars are plain, quoted or `>-` folded blocks.

    The format is deliberately narrow (the tests use no YAML library). A line that does not fit is an error, so the
    file cannot drift into a shape this test does not understand."""
    entries: list[dict[str, str]] = []
    key = ""
    block = False
    seen_root = False
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line == "vulnerabilities: []":
            return []
        if line == "vulnerabilities:":
            seen_root = True
            continue
        if not seen_root:
            raise ValueError(f"line {number}: expected 'vulnerabilities:' first: {line!r}")
        start = re.fullmatch(r"  - (\w+): ?(.*)", line)
        field = re.fullmatch(r"    (\w+): ?(.*)", line)
        if start or field:
            match = start or field
            assert match is not None
            if start:
                entries.append({})
            if not entries:
                raise ValueError(f"line {number}: a field before the first '- ' entry")
            key, value = match.group(1), match.group(2).strip()
            if key in entries[-1]:
                raise ValueError(f"line {number}: {key} appears twice in one entry")
            block = value in (">-", ">", "|", "|-")
            entries[-1][key] = "" if block else value.strip("\"'")
        elif block and line.startswith("      "):
            entries[-1][key] = f"{entries[-1][key]} {line.strip()}".strip()
        else:
            raise ValueError(f"line {number}: not an entry, a field or a folded line: {line!r}")
    if not seen_root:
        raise ValueError("no 'vulnerabilities:' list")
    return entries


def problems(entries: list[dict[str, str]], today: date) -> list[str]:
    """Every way an accepted-risk entry is not acceptable; an empty list means the register is sound."""
    found: list[str] = []
    ids: list[str] = []
    for position, entry in enumerate(entries, start=1):
        label = entry.get("id") or f"entry {position}"
        for name in REQUIRED:
            if not entry.get(name, "").strip():
                found.append(f"{label}: no {name}")
        for name in entry:
            if name not in REQUIRED + OPTIONAL:
                found.append(f"{label}: unknown field {name}")
        if entry.get("id"):
            ids.append(entry["id"])
            if not VULN_ID.fullmatch(entry["id"]):
                found.append(f"{label}: id is not a CVE, GHSA, DSA or DLA identifier")
        if entry.get("statement") and len(entry["statement"].split()) < 12:
            found.append(f"{label}: the reason is too short to be checked by a stranger")
        if entry.get("owner") and entry["owner"] != OWNER_OF_RECORD:
            found.append(f"{label}: owner is not {OWNER_OF_RECORD}, who answers for this repository's decisions")
        raw = entry.get("expired_at", "").strip()
        if raw:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
                found.append(f"{label}: expired_at {raw!r} is not a YYYY-MM-DD date")
                continue
            try:
                expiry = date.fromisoformat(raw)
            except ValueError:
                found.append(f"{label}: expired_at {raw!r} is not a YYYY-MM-DD date")
                continue
            if expiry <= today:
                found.append(f"{label}: expired on {expiry}; re-read the entry and renew or remove it")
            elif expiry > today + timedelta(days=MAX_DAYS_AHEAD):
                found.append(f"{label}: expires {expiry}, more than {MAX_DAYS_AHEAD} days ahead")
    found.extend(f"{name}: listed more than once" for name in sorted({i for i in ids if ids.count(i) > 1}))
    return found


GOOD = {
    "id": "CVE-2026-0001",
    "statement": "the flawed tool is installed but nothing in the lab edition runs it and the container has no shell",
    "owner": OWNER_OF_RECORD,
    "expired_at": "2027-01-23",
}
TODAY = date(2026, 12, 18)


def test_the_register_is_sound_today():
    entries = parse_register(REGISTER.read_text(encoding="utf-8"))
    assert entries, "the register lists the accepted findings; an empty file should say `vulnerabilities: []`"
    assert problems(entries, date.today()) == []


def test_a_sound_entry_passes():
    assert problems([dict(GOOD)], TODAY) == []


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"statement": ""}, "no statement"),
        ({"statement": "not reachable from the application"}, "reason is too short"),
        ({"owner": ""}, "no owner"),
        ({"owner": "someone-else"}, f"owner is not {OWNER_OF_RECORD}"),
        ({"expired_at": ""}, "no expired_at"),
        ({"expired_at": "next quarter"}, "not a YYYY-MM-DD date"),
        ({"expired_at": "2027-1-23"}, "not a YYYY-MM-DD date"),
        ({"expired_at": "2027-02-30"}, "not a YYYY-MM-DD date"),
        ({"expired_at": "2026-12-18"}, "expired on 2026-12-18"),
        ({"expired_at": "2026-01-01"}, "expired on 2026-01-01"),
        ({"expired_at": "2027-06-17"}, "more than 180 days ahead"),
        ({"id": "fake finding"}, "not a CVE, GHSA, DSA or DLA identifier"),
        ({"id": ""}, "no id"),
        ({"reason": "an extra field"}, "unknown field reason"),
    ],
)
def test_each_way_an_entry_can_be_wrong_is_reported(change, expected):
    entry = {**GOOD, **change}
    assert any(expected in line for line in problems([entry], TODAY)), problems([entry], TODAY)


def test_the_last_allowed_day_is_exactly_180_days_ahead():
    assert problems([{**GOOD, "expired_at": "2027-06-16"}], TODAY) == []


def test_an_entry_missing_its_review_date_altogether_is_reported():
    entry = {k: v for k, v in GOOD.items() if k != "expired_at"}
    assert problems([entry], TODAY) == [f"{GOOD['id']}: no expired_at"]


def test_a_duplicate_id_is_reported():
    assert "CVE-2026-0001: listed more than once" in problems([dict(GOOD), dict(GOOD)], TODAY)


def test_the_parser_reads_quoted_plain_and_folded_values():
    text = (
        "# comment\nvulnerabilities:\n  - id: CVE-2026-0001\n    statement: >-\n      first part\n      second part\n"
        '    owner: "someone"\n    expired_at: 2027-01-23\n'
    )
    assert parse_register(text) == [
        {"id": "CVE-2026-0001", "statement": "first part second part", "owner": "someone", "expired_at": "2027-01-23"}
    ]


@pytest.mark.parametrize(
    "text",
    [
        "- id: CVE-2026-0001\n",
        "vulnerabilities:\n    id: CVE-2026-0001\n",
        "vulnerabilities:\n  - id: CVE-2026-0001\n    id: CVE-2026-0002\n",
        "vulnerabilities:\n  - id: CVE-2026-0001\n  stray: line\n",
        "misconfigurations:\n  - id: AVD-1\n",
    ],
)
def test_a_register_the_parser_cannot_read_is_an_error_not_a_pass(text):
    with pytest.raises(ValueError):
        parse_register(text)


def test_an_empty_register_is_allowed():
    assert parse_register("vulnerabilities: []\n") == []


# --- the workflow -----------------------------------------------------------------------------------------------------


def _steps() -> list[str]:
    text = WORKFLOW.read_text(encoding="utf-8").replace("\r\n", "\n")
    # Comment lines are removed before anything is matched, so a comment can never satisfy an assertion.
    code = "\n".join(line for line in text.split("\n") if not line.lstrip().startswith("#"))
    jobs = dict(re.findall(r"(?ms)^  ([a-z-]+):\n(.*?)(?=^  [a-z-]+:\n|\Z)", code.split("\njobs:\n", 1)[1]))
    return re.split(r"(?m)^ {6}- ", jobs["build-scan-publish"])[1:]


STEPS = _steps()
TRIVY_STEPS = [s for s in STEPS if TRIVY_ACTION in s]


def _setting(step: str, name: str) -> str | None:
    """The value of one `with:` input, whether written as a block line or inside a `{ ... }` flow mapping."""
    match = re.search(rf"(?:^|[\s{{,]){re.escape(name)}:\s*(\"[^\"]*\"|'[^']*'|[^,}}\n]+)", step, re.M)
    return match.group(1).strip().strip("\"'") if match else None


def test_there_are_exactly_two_trivy_passes_on_the_same_pinned_action():
    assert len(TRIVY_STEPS) == 2, "publish-images.yml scans twice: the gate, then the register pass"
    pins = {re.search(r"aquasecurity/trivy-action@([0-9a-f]{40}) ", s).group(1) for s in TRIVY_STEPS}  # type: ignore[union-attr]
    assert len(pins) == 1, "both passes use the same SHA-pinned trivy-action"


def test_the_gate_fails_on_fixable_high_and_critical_and_reads_no_ignore_file():
    gate = TRIVY_STEPS[0]
    assert _setting(gate, "ignore-unfixed") == "true"
    assert _setting(gate, "exit-code") == "1"
    assert _setting(gate, "severity") == "HIGH,CRITICAL"
    for forbidden in ("trivyignores", "TRIVY_IGNOREFILE", "trivy-config", "ignore-policy", "continue-on-error"):
        assert forbidden not in gate, f"the gate must not use {forbidden}"
    assert not re.search(r"(?m)^\s*if:", gate), "the gate runs on every run"


def test_nothing_feeds_an_ignore_file_to_the_gate_by_another_route():
    body = WORKFLOW.read_text(encoding="utf-8")
    assert "TRIVY_IGNOREFILE" not in body, "an environment variable would reach the gate too"
    assert "GITHUB_ENV" not in body
    assert not (ROOT / ".trivyignore").exists(), "Trivy reads a file named .trivyignore by itself, gate included"
    for name in ("trivy.yaml", "trivy.yml"):
        assert not (ROOT / name).exists(), f"Trivy reads {name} by itself, gate included"


def _env_block(text: str, indent: int) -> str:
    """The body of the `env:` mapping written at exactly `indent` spaces (block or flow form), or ''."""
    pad = " " * indent
    match = re.search(rf"(?m)^{pad}env:[ \t]*(\{{[^\n]*\}})?[ \t]*\n((?:{pad}  [^\n]*\n)*)", text)
    return (match.group(1) or "") + match.group(2) if match else ""


def test_no_trivy_setting_sits_in_the_workflow_or_job_environment():
    # A TRIVY_* key at workflow or job level reaches every step, the gate included; the register pass's own settings
    # live on that step alone.
    code = "\n".join(
        line
        for line in WORKFLOW.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
        if not line.lstrip().startswith("#")
    )
    head, jobs = code.split("\njobs:\n", 1)
    assert "TRIVY_" not in _env_block(head + "\n", 0), "no TRIVY_ setting in the workflow-level env"
    for job in re.split(r"(?m)^  (?=[a-z-]+:\n)", jobs):
        before_steps = job.split("\n    steps:", 1)[0] + "\n"
        assert "TRIVY_" not in _env_block(before_steps, 4), "no TRIVY_ setting in a job-level env"


def test_both_trivy_passes_share_the_default_cache_directory():
    for step in TRIVY_STEPS:
        assert _setting(step, "cache-dir") is None, "both passes use the default cache, so they share one database"


def test_the_register_pass_follows_the_gate_reads_the_register_and_does_not_fail_the_run():
    gate_index, register_index = (STEPS.index(s) for s in TRIVY_STEPS)
    publish_gate = next(i for i, s in enumerate(STEPS) if s.startswith("name: Publishing is enabled"))
    assert gate_index < register_index < publish_gate, "gate, then register pass, then the decision to publish"
    register = TRIVY_STEPS[1]
    assert _setting(register, "trivyignores") == ".trivyignore.yaml"
    assert _setting(register, "ignore-unfixed") == "false", "the register pass must see the unfixed findings"
    assert _setting(register, "exit-code") == "0"
    assert _setting(register, "severity") == "HIGH,CRITICAL"
    assert _setting(register, "format") == "json"
    assert _setting(register, "skip-setup-trivy") == "true", "reuse the Trivy binary the gate installed"
    assert _setting(register, "version") is None, "the Trivy version is the one the gate used"
    assert not re.search(r"(?m)^\s*if:", register)


def test_the_register_pass_reuses_the_gates_database_and_is_advisory():
    register = TRIVY_STEPS[1]
    # The pinned trivy-action restores its own actions/cache on every call unless cache is "false", and Trivy would
    # download the databases again without the two skip settings; the gate has just fetched them.
    assert _setting(register, "cache") == "false"
    assert _setting(register, "TRIVY_SKIP_DB_UPDATE") == "true"
    assert _setting(register, "TRIVY_SKIP_JAVA_DB_UPDATE") == "true"
    # Advisory: a broken register pass must not stop a release the gate has already passed.
    assert re.search(r"(?m)^\s*continue-on-error:\s*true\s*$", register)


def test_the_gate_keeps_its_teeth():
    gate = TRIVY_STEPS[0]
    assert "continue-on-error" not in gate
    assert not re.search(r"(?m)^\s*if:", gate)
    assert "TRIVY_SKIP" not in gate and _setting(gate, "cache") is None, "the gate fetches a fresh database"


# 0.72.0 is the first Trivy release with the plugin path-traversal fix (GHSA-69fq-xp46-6x23); the pinned trivy-action's
# own default is older, so the gate names a version itself. The register pass installs nothing (skip-setup-trivy) and
# runs the binary the gate put on PATH, so this one pin covers both passes.
MIN_TRIVY = (0, 72, 0)


def trivy_version_problem(version: str | None) -> str | None:
    """Why a gate's `version:` input is not acceptable, or None when it is an exact release at or above MIN_TRIVY."""
    if version is None:
        return "the gate must set version: (the action's default Trivy is older than 0.72.0)"
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", version)
    if not match:
        return f"version {version!r} is not an exact release such as v0.76.1 (latest, ranges and blanks move)"
    if tuple(int(part) for part in match.groups()) < MIN_TRIVY:
        return f"version {version} is older than 0.72.0, which has the plugin path-traversal fix"
    return None


def test_the_gate_pins_trivy_at_or_above_the_fixed_release():
    assert trivy_version_problem(_setting(TRIVY_STEPS[0], "version")) is None


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        (None, "must set version"),
        ("latest", "not an exact release"),
        ("0.76.1", "not an exact release"),
        ("v0.76", "not an exact release"),
        ("", "not an exact release"),
        ("v0.70.0", "older than 0.72.0"),
        ("v0.71.9", "older than 0.72.0"),
    ],
)
def test_a_missing_moving_or_old_trivy_version_is_refused(version, expected):
    problem = trivy_version_problem(version)
    assert problem is not None and expected in problem


@pytest.mark.parametrize("version", ["v0.72.0", "v0.76.1", "v1.0.0"])
def test_the_fixed_release_and_later_are_accepted(version):
    assert trivy_version_problem(version) is None


def test_the_report_step_turns_the_register_pass_into_warnings():
    register = TRIVY_STEPS[1]
    output = _setting(register, "output")
    assert output and output.endswith("trivy-register.json")
    report = STEPS[STEPS.index(register) + 1]
    assert "python scripts/image_scan_register.py" in report
    assert _setting(report, "REPORT") == output
    assert "continue-on-error" not in report
    conditions = re.findall(r"(?m)^\s*if:\s*(.+?)\s*$", report)
    assert conditions == ["always()"], "the report runs even when the register pass breaks, so the break is shown"


# --- the report script ------------------------------------------------------------------------------------------------


def _vuln(vid: str, severity: str = "HIGH", pkg: str = "libexample1", **extra: str) -> dict[str, str]:
    return {"VulnerabilityID": vid, "Severity": severity, "PkgName": pkg, "InstalledVersion": "1.0-1", **extra}


REPORT = {
    "Results": [
        {
            "Target": "img (debian 13.8)",
            "Vulnerabilities": [
                _vuln("CVE-2026-0002", pkg="libexample1", Status="affected"),
                _vuln("CVE-2026-0002", pkg="libexample2", Status="affected"),
                _vuln("CVE-2026-0001", severity="CRITICAL", Status="affected"),
                _vuln("CVE-2026-0003", severity="MEDIUM"),
            ],
        },
        {"Target": "Python", "Vulnerabilities": None},
    ]
}


def test_the_report_lists_each_unaccepted_id_once_most_severe_first():
    rows = report_script.unaccepted(REPORT)
    assert [r["id"] for r in rows] == ["CVE-2026-0001", "CVE-2026-0002"]
    assert rows[1]["packages"] == "libexample1 1.0-1, libexample2 1.0-1"


def test_each_unaccepted_id_is_a_warning_and_a_table_row(tmp_path, monkeypatch, capsys):
    path = tmp_path / "report.json"
    path.write_text(json.dumps(REPORT), encoding="utf-8")
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert report_script.main(["x", str(path)]) == 0
    out = capsys.readouterr().out
    assert out.count("::warning title=Image scan register::") == 2
    assert "CRITICAL CVE-2026-0001" in out and "CVE-2026-0003" not in out
    written = summary.read_text(encoding="utf-8")
    assert "| CRITICAL | CVE-2026-0001 |" in written and "2 HIGH or CRITICAL vulnerability id(s)" in written


def test_a_clean_register_pass_says_so_and_warns_nothing(tmp_path, monkeypatch, capsys):
    path = tmp_path / "report.json"
    path.write_text(json.dumps({"Results": [{"Target": "img", "Vulnerabilities": []}]}), encoding="utf-8")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert report_script.main(["x", str(path)]) == 0
    out = capsys.readouterr().out
    assert "::warning" not in out and "Nothing to decide." in out


@pytest.mark.parametrize("content", [None, "not json", "[]", "{}", '{"Something": 1}', b"\xff\xfe"])
def test_a_missing_or_unreadable_report_is_a_warning_and_exits_0(tmp_path, capsys, content):
    path = tmp_path / "report.json"
    if isinstance(content, bytes):
        path.write_bytes(content)
    elif content is not None:
        path.write_text(content, encoding="utf-8")
    assert report_script.main(["x", str(path)]) == 0
    assert "::warning title=Image scan register::the register pass left no readable report" in capsys.readouterr().out


def test_a_package_name_cannot_inject_a_second_workflow_command():
    hostile = {"Results": [{"Vulnerabilities": [_vuln("CVE-2026-0004", pkg="evil\n::error::x")]}]}
    rows = report_script.unaccepted(hostile)
    warnings, summary = report_script.render(rows)
    assert len(warnings) == 1 and "\n" not in warnings[0] and "%0A::error::x" in warnings[0]
    assert "evil ::error::x" in summary


@pytest.mark.parametrize(
    "report",
    [
        {"Results": ["x"]},
        {"Results": {"a": 1}},
        {"Results": [{"Vulnerabilities": ["x"]}]},
        {"Results": [{"Vulnerabilities": {"a": 1}}]},
        {"Results": "x"},
        {"SchemaVersion": 2, "Results": [None, 3, {"Vulnerabilities": [None, _vuln("CVE-2026-0005")]}]},
    ],
)
def test_an_unexpected_shape_is_a_warning_not_a_crash_or_a_clean_bill(tmp_path, monkeypatch, capsys, report):
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert report_script.main(["x", str(path)]) == 0
    out = capsys.readouterr().out
    assert "are not of the shape Trivy writes" in out
    assert "Nothing to decide." not in out and "Nothing to decide." not in summary.read_text(encoding="utf-8")


def test_well_formed_entries_beside_odd_ones_are_still_reported(capsys):
    report = {"Results": [None, {"Vulnerabilities": [None, _vuln("CVE-2026-0005")]}]}
    assert [r["id"] for r in report_script.unaccepted(report)] == ["CVE-2026-0005"]
    assert report_script.odd_entries(report) == 2


def test_a_trivy_report_with_no_results_key_is_read_as_clean(tmp_path, monkeypatch, capsys):
    # Trivy leaves Results out when it found nothing; SchemaVersion says the file is a Trivy report.
    path = tmp_path / "report.json"
    path.write_text(json.dumps({"SchemaVersion": 2, "ArtifactName": "img"}), encoding="utf-8")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    assert report_script.main(["x", str(path)]) == 0
    out = capsys.readouterr().out
    assert "::warning" not in out and "Nothing to decide." in out


def test_a_step_summary_that_cannot_be_written_is_a_warning_and_exits_0(tmp_path, monkeypatch, capsys):
    path = tmp_path / "report.json"
    path.write_text(json.dumps(REPORT), encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "no-such-folder" / "summary.md"))
    assert report_script.main(["x", str(path)]) == 0
    assert "::warning title=Image scan register::the step summary could not be written" in capsys.readouterr().out


def test_a_wrong_number_of_arguments_is_a_warning_and_exits_0(capsys):
    assert report_script.main(["x"]) == 0
    assert "::warning title=Image scan register::" in capsys.readouterr().out


def test_anything_unexpected_is_a_warning_and_exits_0(monkeypatch, capsys):
    def boom(_argv):
        raise RuntimeError("unexpected")

    monkeypatch.setattr(report_script, "_main", boom)
    assert report_script.main(["x", "y"]) == 0
    assert "::warning title=Image scan register::the report could not be read (RuntimeError)" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("raw", "cell"),
    [
        ("a|b", "a\\|b"),
        ("a\\|b", "a\\\\\\|b"),
        ("a\\b", "a\\\\b"),
        ("a\r\nb", "a b"),
        ("a\rb", "a b"),
        ("  a   b  ", "a b"),
    ],
)
def test_a_table_cell_cannot_break_the_table(raw, cell):
    assert report_script._cell(raw) == cell
