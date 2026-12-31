"""A new engine release is adopted only when its build provenance checks out.

`scripts/verify-engine-provenance.sh` downloads the release's wheel and its signed provenance file (the record of which
repository, workflow and tag built the file) and lets `gh attestation verify` check the signature. These tests run the
script with a stand-in `curl` and a stand-in `gh`, so nothing here touches the network; they hold what the script does
with each answer, and where core-update.yml runs it. Whether a real signature is accepted is decided by the real `gh`
(VALIDATION.md has that run)."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "verify-engine-provenance.sh"
WORKFLOW = (ROOT / ".github" / "workflows" / "core-update.yml").read_text(encoding="utf-8").replace("\r\n", "\n")
UPSTREAM = "saulpatinojr/HCW-CloudCrawler_App"
SIGNER = f"{UPSTREAM}/.github/workflows/publish-core.yml"
TAG = "v9.8.7"
WHEEL = "cloud_crawler_core-9.8.7-py3-none-any.whl"
PROVENANCE = "cloud_crawler_core-9.8.7.intoto.jsonl"
RELEASE = f"https://github.com/{UPSTREAM}/releases/download/{TAG}"
CONTENT = b"a stand-in wheel\n"

BASH = shutil.which("bash")
needs_bash = pytest.mark.skipif(BASH is None, reason="bash not on PATH")

FAKE_CURL = r"""#!/usr/bin/env bash
echo "curl $*" >> "$FAKE_LOG"
[ "${FAKE_CURL_EXIT:-0}" = 0 ] || exit "$FAKE_CURL_EXIT"
while [ $# -gt 0 ]; do if [ "$1" = -o ]; then out="$2"; fi; shift; done
printf 'a stand-in wheel\n' > "$out"
"""
FAKE_GH = r"""#!/usr/bin/env bash
echo "gh $*" >> "$FAKE_LOG"
exit "${FAKE_GH_EXIT:-0}"
"""


def lock_line(url: str = f"{RELEASE}/{WHEEL}", content: bytes = CONTENT) -> str:
    return f'    {{ url = "{url}", hash = "sha256:{hashlib.sha256(content).hexdigest()}" }},\n'


def run(tmp_path: Path, *args: str, lock: str | None = None, **answers: str) -> tuple[subprocess.CompletedProcess, str]:
    for name, text in (("curl", FAKE_CURL), ("gh", FAKE_GH)):
        (tmp_path / name).write_text(text, encoding="utf-8", newline="\n")
        (tmp_path / name).chmod(0o755)
    (tmp_path / "uv.lock").write_text(lock_line() if lock is None else lock, encoding="utf-8", newline="\n")
    log = tmp_path / "calls.log"
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}", "FAKE_LOG": str(log), **answers}
    result = subprocess.run(
        [BASH, str(SCRIPT), *args], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=120
    )
    return result, log.read_text(encoding="utf-8") if log.exists() else ""


@needs_bash
def test_a_release_with_a_valid_signature_passes_and_the_signer_is_pinned_exactly(tmp_path):
    result, calls = run(tmp_path, TAG)
    assert result.returncode == 0, result.stdout + result.stderr
    assert f"{RELEASE}/{WHEEL}" in calls and f"{RELEASE}/{PROVENANCE}" in calls
    (verify,) = [line for line in calls.splitlines() if line.startswith("gh ")]
    assert verify.startswith("gh attestation verify ") and f"/{WHEEL} " in verify
    assert f" --repo {UPSTREAM} " in verify and f"/{PROVENANCE} " in verify
    assert f" --cert-identity https://github.com/{SIGNER}@refs/tags/{TAG} " in verify
    assert verify.endswith(" --deny-self-hosted-runners")


@needs_bash
@pytest.mark.parametrize(
    ("lock", "answers", "words", "asked_gh"),
    [
        (None, {"FAKE_GH_EXIT": "1"}, "has no valid provenance", True),
        (None, {"FAKE_CURL_EXIT": "22"}, "could not be downloaded", False),
        (lock_line(content=b"another file"), {}, "is not the file uv.lock pins", False),
        ("", {}, "does not pin", False),
        (lock_line() * 2, {}, "does not pin", False),
        (lock_line(url=f"https://example.invalid/{WHEEL}"), {}, "does not pin", False),
    ],
    ids=["bad signature", "no download", "another file", "no pin", "two pins", "another address"],
)
def test_anything_else_is_refused(tmp_path, lock, answers, words, asked_gh):
    result, calls = run(tmp_path, TAG, lock=lock, **answers)
    assert result.returncode == 1, result.stdout + result.stderr
    assert words in result.stderr and "Nothing was adopted" in result.stderr
    assert "ok: " not in result.stdout, "fail closed"
    assert ("gh attestation" in calls) is asked_gh


@needs_bash
@pytest.mark.parametrize("args", [(), ("",), ("9.8.7",), (f"{TAG}-rc.1",), (f"{TAG}/../x",), (TAG, TAG)])
def test_only_a_plain_release_tag_is_accepted(tmp_path, args):
    result, calls = run(tmp_path, *args)
    assert result.returncode == 2 and "usage:" in result.stderr and calls == ""


def test_core_update_verifies_in_both_jobs_before_the_engine_runs_and_before_the_app_token():
    bump, pull_request = WORKFLOW.split("\n  pull-request:\n", 1)
    call = 'run: bash scripts/verify-engine-provenance.sh "$LATEST"'
    for job, before, after in (
        (bump, "uv lock --no-build", "id: compat"),
        (pull_request, "id: apply", "uses: actions/create-github-app-token@"),
    ):
        assert job.count(call) == 1
        assert job.index(before) < job.index(call) < job.index(after)
        (step,) = [s for s in re.split(r"(?m)^ {6}- ", job) if call in s]
        assert "continue-on-error" not in step, "a refusal must stop the job"
        assert "secrets." not in step and "TOKEN" not in step, "the check is given no token"
