"""register-expiry.yml reminds, once, before an entry of the accepted-risk register (`.trivyignore.yaml`) expires.

On an entry's `expired_at` date Trivy stops hiding its finding and tests/security/test_image_scan_register.py starts
failing on every pull request. The weekly workflow opens one issue labelled `image-scan-register` when an entry is due
within 14 days (or already past), never a second while one is open, and goes red when it cannot read the register.
The first half of this file checks the workflow's text (triggers, permissions, pins, no expression inside a script);
each check is a function that returns its problems, so a test can show the check refuses a broken copy. The second
half runs the step's real `run:` script with bash, with `gh`, `date` and `yq` replaced by stand-ins on PATH, so the
decisions are tested without a token or a network (set REGISTER_EXPIRY_YQ to a mikefarah yq to use it in place of the
`yq` stand-in). A last test runs the workflow's own yq expression on the real register with mikefarah yq, the `yq`
GitHub's runners ship. How GitHub behaves on a real run is recorded in VALIDATION.md.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "register-expiry.yml"
REGISTER = ROOT / ".trivyignore.yaml"
LABEL = "image-scan-register"
YQ_EXPRESSION = r'.vulnerabilities[] | "\(.expired_at) \(.id)"'
# Set REGISTER_EXPIRY_YQ to a mikefarah yq v4 binary (what GitHub's runners ship) to run every script test with it in
# place of the stand-in below.
REAL_YQ_FOR_SCRIPT = os.environ.get("REGISTER_EXPIRY_YQ")

TEXT = WORKFLOW.read_text(encoding="utf-8").replace("\r\n", "\n")


def _code(text: str) -> str:
    """The workflow without its comment lines, so a comment can never satisfy (or hide) an assertion."""
    return "\n".join(line for line in text.split("\n") if not line.lstrip().startswith("#"))


def _run_bodies(text: str) -> list[str]:
    """Every `run:` value: a one-line value, or the lines of a block scalar (`|`, `|-`, `>`...)."""
    bodies: list[str] = []
    lines = text.split("\n")
    for index, line in enumerate(lines):
        match = re.match(r"^(\s*)(?:- )?run:\s*(.*)$", line)
        if not match:
            continue
        indent, rest = len(match.group(1)), match.group(2)
        if re.fullmatch(r"[|>][+-]?", rest):
            block = []
            for follower in lines[index + 1 :]:
                if follower.strip() and len(follower) - len(follower.lstrip()) <= indent:
                    break
                block.append(follower)
            bodies.append(textwrap.dedent("\n".join(block)))
        else:
            bodies.append(rest)
    return bodies


# --- the workflow's text ----------------------------------------------------------------------------------------------


def trigger_problems(text: str) -> list[str]:
    code = _code(text)
    on = re.search(r"(?ms)^on:\n(.*?)(?=^\S)", code)
    if not on:
        return ["no block-form on: section"]
    events = re.findall(r"(?m)^  ([a-z_]+):", on.group(1))
    problems = []
    if sorted(events) != ["schedule", "workflow_dispatch"]:
        problems.append(f"triggers are {events}, expected exactly schedule and workflow_dispatch")
    if '- cron: "41 3 * * 1"' not in on.group(1):
        problems.append("the schedule is not Mondays 03:41 UTC")
    if re.search(r"(?m)^  workflow_dispatch:\s*\S", on.group(1)) or "inputs:" in on.group(1):
        problems.append("workflow_dispatch takes inputs")
    return problems


def permission_problems(text: str) -> list[str]:
    code = _code(text)
    problems = []
    if not re.search(r"(?m)^permissions: \{\}\s*$", code):
        problems.append("the top-level permissions are not empty")
    jobs = code.split("\njobs:\n", 1)[1]
    names = re.findall(r"(?m)^  ([a-z-]+):\s*$", jobs)
    if len(names) != 1:
        problems.append(f"expected one job, found {names}")
    block = re.search(r"(?m)^    permissions:\n((?:      [^\n]*\n)+)", jobs)
    granted = sorted(line.strip() for line in block.group(1).splitlines()) if block else []
    if granted != ["contents: read", "issues: write"]:
        problems.append(f"the job's permissions are {granted}, expected contents: read and issues: write")
    return problems


def pin_problems(text: str) -> list[str]:
    problems = []
    uses = re.findall(r"(?m)^\s*(?:- )?uses:\s*(\S+)", _code(text))
    if not uses:
        problems.append("no uses: line at all")
    problems += [f"{ref} is not pinned to a full commit SHA" for ref in uses if not re.search(r"@[0-9a-f]{40}$", ref)]
    if not re.search(r"(?m)^\s+persist-credentials: false\s*$", _code(text)):
        problems.append("the checkout keeps its credentials")
    return problems


def script_problems(text: str) -> list[str]:
    bodies = _run_bodies(_code(text))
    problems = [f"an expression sits inside a run: script: {b[:60]!r}" for b in bodies if "${{" in b]
    if len(bodies) != 1:
        return [*problems, f"expected one run: script, found {len(bodies)}"]
    script = bodies[0]
    if "register=.trivyignore.yaml" not in script:
        problems.append("the script does not read .trivyignore.yaml")
    if "date -u -d '+14 days' +%F" not in script:
        problems.append("the script does not use the 14-day window")
    if f"label={LABEL}" not in script:
        problems.append(f"the script does not use the {LABEL} label")
    if f"yq -r '{YQ_EXPRESSION}'" not in script:
        problems.append("the yq expression differs from the one the stand-in below implements")
    listing = script.find('open="$(gh issue list --label "$label" --state open --json number --jq length)"')
    creating = script.find("gh issue create")
    if listing < 0 or creating < 0 or listing > creating:
        problems.append("the script does not look for an open issue before it creates one")
    counted = script.find(COUNT_IS_A_NUMBER)
    if counted < listing or counted > script.find('if [ "$open" != "0" ]'):
        problems.append("the script does not check that the count of open issues is a number before it reads it")
    env = re.search(r"(?m)^        env:\n((?:          [^\n]*\n)+)", _code(text))
    if (
        not env
        or "GH_TOKEN: ${{ github.token }}" not in env.group(1)
        or "GH_REPO: ${{ github.repository }}" not in (env.group(1))
    ):
        problems.append("the step's env does not pass GH_TOKEN and GH_REPO")
    return problems


def runner_problems(text: str) -> list[str]:
    code = _code(text)
    problems = []
    if not re.search(r"(?m)^    runs-on: ubuntu-26\.04\s*$", code):
        problems.append("the job does not run on ubuntu-26.04, the label every other workflow here uses")
    if not re.search(r"(?m)^    timeout-minutes: 5\s*$", code):
        problems.append("the job has no 5-minute timeout")
    if not re.search(r"(?m)^concurrency: \{ group: register-expiry, cancel-in-progress: false \}\s*$", code):
        problems.append("the concurrency group is missing or cancels a run in progress")
    return problems


# The line that refuses a count of open issues that is not a number (an empty answer included).
COUNT_IS_A_NUMBER = 'if ! [[ "$open" =~ ^[0-9]+$ ]]; then'

CHECKS = [trigger_problems, permission_problems, pin_problems, script_problems, runner_problems]


@pytest.mark.parametrize("check", CHECKS, ids=lambda c: c.__name__)
def test_the_workflow_passes_each_check(check):
    assert check(TEXT) == []


# Each broken copy must be refused by the check named beside it: proof that the check bites.
BROKEN = [
    (trigger_problems, '    - cron: "41 3 * * 1"\n', '    - cron: "41 3 * * 1"\n  push:\n'),
    (trigger_problems, '"41 3 * * 1"', '"41 3 * * 2"'),
    (permission_problems, "permissions: {}\n", "permissions: write-all\n"),
    (permission_problems, "      issues: write\n", "      issues: write\n      pull-requests: write\n"),
    (permission_problems, "      contents: read\n", "      contents: write\n"),
    (pin_problems, "@3d3c42e5aac5ba805825da76410c181273ba90b1", "@v7"),
    (pin_problems, "persist-credentials: false", "persist-credentials: true"),
    (script_problems, "register=.trivyignore.yaml", 'register="${{ github.workspace }}/.trivyignore.yaml"'),
    (script_problems, "'+14 days'", "'+7 days'"),
    (script_problems, f"label={LABEL}", "label=other"),
    (script_problems, r'| "\(.expired_at) \(.id)"', '| (.expired_at + " " + .id)'),
    (script_problems, 'open="$(gh issue list', 'open="$(echo 0'),
    (script_problems, COUNT_IS_A_NUMBER, "if false; then"),
    (script_problems, "GH_TOKEN: ${{ github.token }}", "GH_TOKEN: ${{ secrets.SOME_PAT }}"),
    (runner_problems, "runs-on: ubuntu-26.04", "runs-on: ubuntu-latest"),
    (runner_problems, "cancel-in-progress: false", "cancel-in-progress: true"),
]


@pytest.mark.parametrize(("check", "old", "new"), BROKEN, ids=[f"{c.__name__}-{i}" for i, (c, *_) in enumerate(BROKEN)])
def test_each_check_refuses_a_broken_copy(check, old, new):
    assert old in TEXT, f"the test's anchor {old!r} is no longer in the workflow"
    assert check(TEXT.replace(old, new, 1)) != []


# --- running the step's script ----------------------------------------------------------------------------------------


def _find_bash() -> str | None:
    if sys.platform == "win32":
        for candidate in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"):
            if Path(candidate).is_file():
                return candidate
        return None
    return shutil.which("bash")


BASH = _find_bash()
REAL_DATE = shutil.which("date")
needs_bash = pytest.mark.skipif(BASH is None or REAL_DATE is None, reason="bash and date are needed")
SCRIPT = _run_bodies(_code(TEXT))[0]
LIMIT = "2027-01-04"  # what the stand-in `date -u -d '+14 days' +%F` prints

GH_STUB = """\
printf '%s\\n' "$*" >> "$STUB_DIR/gh.log"
case "$1 $2" in
  "label create") exit 0 ;;
  "issue list")
    case "$*" in
      *"--jq length"*) printf '%s\\n' "${OPEN_COUNT-0}" ;;
      *) printf '%s\\n' 42 ;;
    esac ;;
  "issue create")
    while [ $# -gt 0 ]; do
      if [ "$1" = "--body-file" ]; then cp "$2" "$STUB_DIR/body.md"; fi
      shift
    done
    echo "https://github.com/example/example/issues/43" ;;
  *) echo "unexpected gh call: $*" >&2; exit 2 ;;
esac
"""

DATE_STUB = f"""\
if [ "$*" = "-u -d +14 days +%F" ]; then echo "{LIMIT}"; exit 0; fi
exec "{REAL_DATE}" "$@"
"""


def _write_stubs(bin_dir: Path) -> None:
    """`gh` logs its calls and answers from OPEN_COUNT; `date` gives LIMIT for the window. `yq` is the real binary
    named by REGISTER_EXPIRY_YQ when set; otherwise a stand-in implements exactly YQ_EXPRESSION over the register's
    narrow format the way mikefarah yq v4 does (a missing field prints `null`; an empty or absent list prints one
    space) and refuses any other call."""
    bin_dir.mkdir()
    reader = bin_dir / "yq_standin.py"
    reader.write_text(
        textwrap.dedent(
            f"""\
            import re
            import sys

            args = sys.argv[1:]
            if args[:2] != ["-r", {YQ_EXPRESSION!r}] or len(args) != 3:
                print("unexpected yq call", args, file=sys.stderr)
                sys.exit(2)
            try:
                text = open(args[2], encoding="utf-8").read()
            except OSError as error:
                print("Error:", error, file=sys.stderr)
                sys.exit(1)
            entries = []
            for line in text.splitlines():
                start = re.fullmatch(r"  - (\\w+): ?(.*)", line)
                field = re.fullmatch(r"    (\\w+): ?(.*)", line)
                if start:
                    entries.append({{}})
                if (start or field) and entries:
                    match = start or field
                    entries[-1][match.group(1)] = match.group(2).strip().strip("\\"'")
            for entry in entries:
                print(entry.get("expired_at", "null"), entry.get("id", "null"))
            if not entries:
                print(" ")  # mikefarah yq v4 prints one space for an empty or absent list
            """
        ),
        encoding="utf-8",
    )
    stubs = {
        "gh": GH_STUB,
        "date": DATE_STUB,
        "yq": f'exec "{REAL_YQ_FOR_SCRIPT}" "$@"\n'
        if REAL_YQ_FOR_SCRIPT
        else f'exec "{Path(sys.executable).as_posix()}" -I "{reader.as_posix()}" "$@"\n',
    }
    for name, body in stubs.items():
        (bin_dir / name).write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8", newline="\n")
        (bin_dir / name).chmod(0o755)


def _run(tmp_path: Path, register: str | None, open_count: int | str = 0):
    """Run the step's script the way GitHub does (`bash -e file`) in a folder holding `register` as .trivyignore.yaml
    (none when None). Returns the exit code, the output, the gh calls and the issue body (or None)."""
    _write_stubs(tmp_path / "bin")
    work = tmp_path / "work"
    work.mkdir()
    if register is not None:
        (work / ".trivyignore.yaml").write_text(register, encoding="utf-8", newline="\n")
    stub_dir = tmp_path / "stub"
    stub_dir.mkdir()
    (stub_dir / "gh.log").write_text("", encoding="utf-8")
    script = tmp_path / "step.sh"
    script.write_text(SCRIPT, encoding="utf-8", newline="\n")
    env = {
        **os.environ,
        "PATH": os.pathsep.join([(tmp_path / "bin").as_posix(), os.environ.get("PATH", "")]),
        "STUB_DIR": stub_dir.as_posix(),
        "OPEN_COUNT": str(open_count),
        "GH_TOKEN": "not-a-token",
        "GH_REPO": "example/example",
    }
    assert BASH is not None
    result = subprocess.run(
        [BASH, "-e", script.as_posix()], cwd=work, env=env, capture_output=True, text=True, timeout=60
    )
    calls = (stub_dir / "gh.log").read_text(encoding="utf-8").splitlines()
    body = stub_dir / "body.md"
    return (
        result.returncode,
        result.stdout + result.stderr,
        calls,
        body.read_text(encoding="utf-8") if body.exists() else None,
    )


def _register(*entries: tuple[str, str]) -> str:
    lines = ["vulnerabilities:"]
    for vuln_id, when in entries:
        lines += [f"  - id: {vuln_id}", "    statement: >-", "      A made-up reason.", "    owner: someone"]
        lines += [f"    expired_at: {when}"]
    return "\n".join(lines) + "\n"


def _creates(calls: list[str]) -> list[str]:
    return [c for c in calls if c.startswith("issue create")]


@needs_bash
def test_nothing_due_exits_0_and_opens_nothing(tmp_path):
    code, log, calls, body = _run(tmp_path, _register(("CVE-2026-0001", "2027-02-01"), ("CVE-2026-0002", "2027-01-05")))
    assert code == 0, log
    assert calls == [] and body is None
    assert "earliest expired_at is 2027-01-05" in log


@needs_bash
def test_the_real_register_is_not_due_today_and_opens_nothing(tmp_path):
    # The seven SQLite entries expire 2027-01-15, eleven days after the stand-in's limit.
    code, log, calls, _ = _run(tmp_path, REGISTER.read_text(encoding="utf-8"))
    assert code == 0, log
    assert calls == []
    assert "earliest expired_at is 2027-01-15" in log


@needs_bash
def test_one_due_entry_opens_exactly_one_issue(tmp_path):
    code, log, calls, body = _run(tmp_path, _register(("CVE-2026-0001", "2027-02-01"), ("CVE-2026-0002", LIMIT)))
    assert code == 0, log
    assert len(_creates(calls)) == 1
    assert f"--title Image scan register: entries due for review by {LIMIT} --label {LABEL}" in _creates(calls)[0]
    assert calls[0].startswith(f"label create {LABEL} --color D93F0B")
    assert calls.index(next(c for c in calls if c.startswith("issue list"))) < calls.index(_creates(calls)[0])
    assert body is not None
    assert f"| CVE-2026-0002 | {LIMIT} |" in body and "CVE-2026-0001" not in body
    assert "https://github.com/example/example/blob/main/.trivyignore.yaml" in body
    assert "180 days" in body and "Never move a date only to make a run green" in body
    assert (
        "Close this issue in the pull request that removes the entries or moves their dates; while it stays open, "
        "the next reminder is not opened." in body
    )
    assert body.endswith("---\n_Opened by the weekly register-expiry workflow._\n")


@needs_bash
def test_an_entry_already_past_its_date_is_due(tmp_path):
    code, log, calls, body = _run(tmp_path, _register(("CVE-2026-0003", "2026-11-30")))
    assert code == 0, log
    assert len(_creates(calls)) == 1 and body is not None and "| CVE-2026-0003 | 2026-11-30 |" in body


@needs_bash
def test_an_open_issue_means_no_second_one(tmp_path):
    code, log, calls, body = _run(tmp_path, _register(("CVE-2026-0002", "2027-01-01")), open_count=1)
    assert code == 0, log
    assert _creates(calls) == [] and body is None
    assert "already exists: 42" in log


@needs_bash
@pytest.mark.parametrize("answer", ["", "null", "not found"], ids=["empty", "null", "words"])
def test_a_count_that_is_not_a_number_fails_the_run_and_opens_nothing(tmp_path, answer):
    """Until 2026-12-30 any answer other than "0" was read as "an issue is already open": the run ended green and the
    reminder was never opened. An answer that is not a number now fails the run."""
    code, log, calls, body = _run(tmp_path, _register(("CVE-2026-0002", "2027-01-01")), open_count=answer)
    assert code == 1, log
    assert "could not count the open image-scan-register issues" in log
    assert "already exists" not in log
    assert _creates(calls) == [] and body is None


@needs_bash
@pytest.mark.parametrize(
    ("register", "message"),
    [
        (None, ".trivyignore.yaml is missing"),
        ("", "has no entries to check"),
        ("vulnerabilities: []\n", "has no entries to check"),
        ("vulnerabilities:\n  - id: CVE-2026-0004\n    owner: someone\n", "no YYYY-MM-DD expired_at"),
        ("vulnerabilities:\n  - id: CVE-2026-0004\n    expired_at: soon\n", "no YYYY-MM-DD expired_at"),
        ("vulnerabilities:\n  - owner: someone\n    expired_at: 2027-01-01\n", "no CVE/GHSA id"),
        ("vulnerabilities:\n  - id: RANDOM-1\n    expired_at: 2027-01-01\n", "no CVE/GHSA id"),
    ],
    ids=["missing", "empty-file", "no-entries", "no-date", "not-a-date", "no-id", "not-cve-or-ghsa"],
)
def test_a_register_that_cannot_be_checked_fails_the_run(tmp_path, register, message):
    code, log, calls, _ = _run(tmp_path, register)
    assert code != 0, log
    assert "::error::" in log and message in log, log
    assert calls == []


def _mikefarah_yq() -> str | None:
    """A mikefarah yq v4 (what GitHub's runners ship): REGISTER_EXPIRY_YQ, or `yq` on PATH, when its version says so."""
    for candidate in (os.environ.get("REGISTER_EXPIRY_YQ"), shutil.which("yq")):
        if not candidate:
            continue
        try:
            version = subprocess.run([candidate, "--version"], capture_output=True, text=True, timeout=10).stdout
        except OSError:
            continue
        if "mikefarah" in version:
            return candidate
    return None


MIKEFARAH_YQ = _mikefarah_yq()


@pytest.mark.skipif(MIKEFARAH_YQ is None, reason="no mikefarah yq installed (yq --version lacks 'mikefarah')")
def test_the_workflows_own_yq_expression_reads_the_real_register_on_mikefarah_yq():
    # The expression is taken from the workflow's script, not from this file, so a change there is what is tested.
    # The tempting `.expired_at + " " + .id` fails here ("unable to parse duration"): an unquoted date is a timestamp.
    assert MIKEFARAH_YQ is not None
    expression = re.search(r"yq -r '([^']+)' \"\$register\"", SCRIPT)
    assert expression, "the script's yq call was not found"
    result = subprocess.run(
        [MIKEFARAH_YQ, "-r", expression.group(1), REGISTER.as_posix()], capture_output=True, text=True, timeout=30
    )
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert len(lines) == 17
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2} CVE-\d{4}-\d+", line) for line in lines), lines
    assert "2027-01-15 CVE-2026-119586" in lines
