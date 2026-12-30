"""A version that is already published is not published again.

`publish-images.yml` builds the lab image on a version tag and pushes it to Docker Hub, where it can be pulled at
once. Every build applies Debian's security updates, so a second build of the same commit is a different image.
"Re-run jobs" on an old release run keeps the tag, so without a check it would build the version again and move the
version tag to the new image. These tests hold what stops that:

* `scripts/refuse-published-tag.sh` asks Docker Hub whether the version tag exists. It goes on only when the answer is
  "no" (HTTP 404), refuses when it is "yes" (200), and also refuses when it cannot tell. The tests run it with a
  stand-in `curl`, so nothing here touches the network.
* The workflow asks before it builds anything, pushes the image by digest with no tag, and gives the version tag last.
* Every step that can reach Docker Hub needs a pushed `v*` tag: the event and the ref, both.
* A manual run is only allowed on `main`, and only a `vX.Y.Z` tag starts the workflow.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
WORKFLOWS = ROOT / ".github" / "workflows"
SCRIPT = SCRIPTS / "refuse-published-tag.sh"
REPOSITORY = "hybridcloudworks/img-cc-lab-addon"
IMAGE = f"docker.io/{REPOSITORY}"
ON_A_TAG = "github.event_name == 'push' && startsWith(github.ref, 'refs/tags/v')"
PUSHING = f"steps.gate.outputs.push == 'true' && {ON_A_TAG}"
TAG_FILTER = '  push:\n    tags: ["v[0-9]+.[0-9]+.[0-9]+"]\n'

BASH = shutil.which("bash")
needs_bash = pytest.mark.skipif(BASH is None, reason="bash not on PATH")
needs_jq = pytest.mark.skipif(shutil.which("jq") is None, reason="jq not on PATH")


# --- scripts/refuse-published-tag.sh: a published image tag is never rebuilt or moved -----------------------------

FAKE_REGISTRY_CURL = r"""#!/usr/bin/env bash
echo "curl $*" >> "$FAKE_LOG"
args=" $* "
if [[ "$args" == *"auth.docker.io/token"* ]]; then
  [ "${FAKE_TOKEN_EXIT:-0}" = 0 ] || exit "$FAKE_TOKEN_EXIT"
  printf '%s' "${FAKE_TOKEN_JSON-{\"token\":\"hcw-sample-read-token\"\}}"
  exit 0
fi
if [[ "$args" == *"registry-1.docker.io/v2/"* ]]; then
  [ "${FAKE_REGISTRY_EXIT:-0}" = 0 ] || exit "$FAKE_REGISTRY_EXIT"
  printf '%s' "${FAKE_STATUS:-404}"
  exit 0
fi
exit 64
"""


@pytest.fixture
def registry(tmp_path):
    script = tmp_path / "curl"
    script.write_text(FAKE_REGISTRY_CURL, encoding="utf-8", newline="\n")
    script.chmod(0o755)
    return tmp_path, tmp_path / "curl.log"


def published(registry, ref=f"{IMAGE}:v0.1.2", image=IMAGE, **answers: str):
    path, log = registry
    env = {"PATH": f"{path}{os.pathsep}{os.environ['PATH']}", "FAKE_LOG": str(log), **answers}
    if image is not None:
        env["IMAGE"] = image
    result = subprocess.run([BASH, str(SCRIPT), ref], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    return result, log


@needs_bash
@needs_jq
def test_an_image_version_that_is_not_published_yet_may_go_on(registry):
    result, log = published(registry, FAKE_STATUS="404")
    assert result.returncode == 0, result.stdout + result.stderr
    assert f"ok: {IMAGE}:v0.1.2 is not published yet" in result.stdout
    calls = log.read_text(encoding="utf-8")
    assert f"scope=repository:{REPOSITORY}:pull" in calls, "a read-only token for this image"
    assert f"https://registry-1.docker.io/v2/{REPOSITORY}/manifests/v0.1.2" in calls
    assert "--head" in calls, "a HEAD request: nothing is downloaded"
    assert "hcw-sample-read-token" not in result.stdout + result.stderr, "the token is never printed"


@needs_bash
@needs_jq
def test_an_image_version_that_is_already_published_is_refused_and_says_nothing_was_changed(registry):
    result, _ = published(registry, FAKE_STATUS="200")
    assert result.returncode == 1
    assert "this version is already published; nothing was changed" in result.stderr
    assert "is not published yet" not in result.stdout


@needs_bash
@needs_jq
@pytest.mark.parametrize(
    ("answers", "words"),
    [
        ({"FAKE_STATUS": "401"}, "the registry answered HTTP 401"),
        ({"FAKE_STATUS": "403"}, "the registry answered HTTP 403"),
        ({"FAKE_STATUS": "429"}, "the registry answered HTTP 429"),
        ({"FAKE_STATUS": "500"}, "the registry answered HTTP 500"),
        ({"FAKE_STATUS": "503"}, "the registry answered HTTP 503"),
        ({"FAKE_STATUS": "301"}, "the registry answered HTTP 301"),
        ({"FAKE_STATUS": "000"}, "the registry answered HTTP 000"),
        ({"FAKE_STATUS": " "}, "the registry answered HTTP"),
        ({"FAKE_REGISTRY_EXIT": "6"}, "the registry did not answer"),
        ({"FAKE_REGISTRY_EXIT": "28"}, "the registry did not answer"),
        ({"FAKE_TOKEN_EXIT": "22"}, "Docker Hub gave no read token"),
        ({"FAKE_TOKEN_JSON": "{}"}, "the read token answer held no token"),
        ({"FAKE_TOKEN_JSON": '{"token":""}'}, "the read token answer held no token"),
        ({"FAKE_TOKEN_JSON": "<html>busy</html>"}, "the read token answer"),
    ],
)
def test_not_being_able_to_ask_the_registry_is_a_failure_and_never_reads_as_not_published(registry, answers, words):
    result, _ = published(registry, **answers)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "could not tell whether" in result.stderr and words in result.stderr
    assert "Nothing was built, pushed or changed" in result.stderr
    assert "is not published yet" not in result.stdout, "fail closed"


@needs_bash
@pytest.mark.parametrize(
    "ref",
    [
        "",
        IMAGE,
        f"{IMAGE}:latest",
        f"{IMAGE}:vtest",
        f"{IMAGE}:v0.1",
        f"{IMAGE}:v0.1.2-rc.1",
        f"{IMAGE}:v0.1.2-dev",
        f"{IMAGE}@sha256:{'0' * 64}",
        "docker.io/hcw-sample/other:v0.1.2",
        f"{IMAGE}-other:v0.1.2",
        f"{IMAGE}:v0.1.2/../../x",
    ],
)
def test_the_registry_guard_only_looks_at_a_version_tag_of_the_one_image(registry, ref):
    result, log = published(registry, ref=ref)
    assert result.returncode == 2 and "expects" in result.stderr
    assert not log.exists(), "nothing was asked of Docker Hub"


@needs_bash
def test_the_registry_guard_needs_the_image_name_from_the_workflow(registry):
    result, log = published(registry, image=None)
    assert result.returncode == 2 and "usage:" in result.stderr and not log.exists()
    result, log = published(registry, image=f"ghcr.io/{REPOSITORY}")
    assert result.returncode == 2 and not log.exists()


def test_only_two_status_codes_decide_and_everything_else_fails_closed():
    script = SCRIPT.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert script.startswith("#!/usr/bin/env bash\n") and "\nset -euo pipefail\n" in script
    assert "curl -k" not in script and "--insecure" not in script
    cases = script.split('case "$status" in', 1)[1].split("esac", 1)[0]
    assert re.findall(r"(?m)^  (\S+)\)$", cases) == ["404", "200", "429", "*"], (
        "404 goes on, 200 refuses, 429 and the rest cannot tell"
    )
    too_many = cases.split("  429)", 1)[1].split("  *)", 1)[0]
    assert too_many.count("cannot_tell ") == 1 and "the registry answered HTTP 429" in too_many, (
        "429 cannot tell either; it only says where to look"
    )
    go_on = cases.split("  200)", 1)[0]
    assert go_on.count("exit") == 0 and "is not published yet" in go_on, "only 404 goes on"
    code = "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))
    assert "exit 0" not in code, "the only way to exit 0 is to reach the end after a 404"
    assert "^v[0-9]+\\.[0-9]+\\.[0-9]+$" in script, "the same tag shape the workflow's filter lets through"
    assert f"IMAGE={IMAGE} bash scripts/refuse-published-tag.sh" in script, "the header names this repository's image"


# --- the workflow: where the check runs, and what a publishing step needs ---------------------------------------


def _text(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8").replace("\r\n", "\n")


def _code(name: str) -> str:
    # Comment lines are removed before anything is matched, so a comment can never satisfy an assertion.
    return "\n".join(line for line in _text(name).split("\n") if not line.lstrip().startswith("#"))


def _steps() -> list[str]:
    """The steps of the one job in publish-images.yml, each as its text without the leading `- `."""
    job = _code("publish-images.yml").split("\n  build-scan-publish:\n", 1)[1]
    return re.split(r"(?m)^ {6}- ", job)[1:]


def _at(steps: list[str], needle: str) -> int:
    (position,) = [n for n, step in enumerate(steps) if needle in step]
    return position


def _condition(step: str) -> str | None:
    found = re.search(r"(?m)^(?: {8})?if: (.*)$", step)
    return found.group(1) if found else None


STEPS = _steps()


def test_a_tag_starts_the_workflow_only_when_it_is_a_plain_version():
    """`v*` also matched `vtest` and `v1.2.3-rc.1`. The release guard refuses anything but a plain X.Y.Z, and so does
    the script above, so the stricter filter stops no tag that could have been published."""
    text = _text("publish-images.yml")
    assert TAG_FILTER in text
    assert '"v*"' not in _code("publish-images.yml")
    tagged = [p.name for p in sorted(WORKFLOWS.glob("*.yml")) if re.search(r"(?m)^    tags:", _code(p.name))]
    assert tagged == ["publish-images.yml"], "one workflow starts on a tag; a second one needs the same checks"


def test_a_manual_run_is_only_allowed_on_main_and_that_is_the_first_step():
    first = STEPS[0]
    assert first.startswith("name: A manual run is only allowed on main\n")
    assert _condition(first) == "github.event_name != 'push' && github.ref != 'refs/heads/main'"
    assert "exit 1" in first and "continue-on-error" not in first
    assert "${{ github.ref }}" in first.split("run: |", 1)[0], "the ref reaches the script through env, not inline"
    assert "${{" not in first.split("run: |", 1)[1]


def test_the_image_release_asks_before_it_builds_and_tags_the_digest_last():
    code = _code("publish-images.yml")
    guard_at = _at(STEPS, "refuse-published-tag.sh")
    assert STEPS[guard_at].rstrip("\n").split("\n") == [
        "name: This version is not already published (a published image tag is never moved)",
        "        if: vars.DOCKERHUB_ENABLED == 'true'",
        '        env: { VERSION: "${{ steps.version.outputs.version }}" }',
        '        run: bash scripts/refuse-published-tag.sh "${IMAGE}:v${VERSION%-dev}"',
    ]
    assert f"\nenv:\n  IMAGE: {IMAGE}\n" in code
    version_check = _at(STEPS, "--ancestor-of origin/main")
    version = _at(STEPS, "id: version\n")
    first_build = min(n for n, s in enumerate(STEPS) if re.search(r"(?m)^(?: {8})?uses: docker/", s))
    login = _at(STEPS, "uses: docker/login-action@")
    push = _at(STEPS, "push=true\n")
    attest = _at(STEPS, "uses: actions/attest-build-provenance@")
    tag = _at(STEPS, "name: Tag the attested digest")
    record = _at(STEPS, "## Published")
    # Asked before anything is built, with no login: the question is an anonymous read.
    assert 0 < version_check < version < guard_at < first_build < login < push < attest < tag < record
    assert record == len(STEPS) - 1
    for position in (login, push, attest, tag, record):
        assert _condition(STEPS[position]) == PUSHING, STEPS[position].split("\n", 2)[:2]
    # Nothing before the login may carry the publishing condition by accident, and nothing after it may lack it.
    assert [n for n, s in enumerate(STEPS) if _condition(s) == PUSHING] == [login, push, attest, tag, record]
    # The image is pushed by digest with no tag; only the tag step gives a tag, the version tag first.
    pushing = STEPS[push]
    assert "id: build\n" in pushing and "tags:" not in pushing and "push: true" not in pushing
    assert "outputs: type=image,name=${{ env.IMAGE }},push-by-digest=true,name-canonical=true,push=true\n" in pushing
    assert "subject-digest: ${{ steps.build.outputs.digest }}" in STEPS[attest]
    tagging = STEPS[tag]
    assert (
        'env: { DIGEST: "${{ steps.build.outputs.digest }}", VERSION: "${{ steps.version.outputs.version }}" }'
        in tagging
    )
    run = tagging.split("run: |\n", 1)[1]
    assert "${{" not in run and "=~ ^sha256:[0-9a-f]{64}$" in run and "set -euo pipefail" in run
    version_tag = 'docker buildx imagetools create --tag "${IMAGE}:v${VERSION}" "${IMAGE}@${DIGEST}"'
    commit_tag = 'docker buildx imagetools create --tag "${IMAGE}:sha-${GITHUB_SHA}" "${IMAGE}@${DIGEST}"'
    assert run.index("exit 1") < run.index(version_tag) < run.index(commit_tag)
    assert run.count("imagetools create") == 2 and code.count("imagetools create") == 2
    # Nothing else can reach Docker Hub: every other build keeps the image on the runner.
    builds = [n for n, s in enumerate(STEPS) if "uses: docker/build-push-action@" in s]
    assert len(builds) == 2 and builds[1] == push
    assert "push: false\n" in STEPS[builds[0]] and "load: true\n" in STEPS[builds[0]]
    assert "docker push" not in code and "docker tag" not in code
    assert "continue-on-error" not in "".join(STEPS[n] for n in (0, guard_at, login, push, attest, tag))


def test_the_publishing_switch_needs_a_pushed_tag_in_the_shell_too():
    """The `gate` step decides `push`; it says no unless the event is a push and the ref is a v* tag."""
    gate = STEPS[_at(STEPS, "id: gate\n")]
    run = gate.split("run: |\n", 1)[1]
    lines = [line.strip() for line in run.splitlines()]
    assert lines[0] == "set -euo pipefail"
    assert lines[1] == 'if [ "${GITHUB_EVENT_NAME}" != "push" ] || [[ "${GITHUB_REF}" != refs/tags/v* ]]; then'
    assert lines[2] == 'echo "push=false" >> "$GITHUB_OUTPUT"' and lines[4] == "exit 0" and lines[5] == "fi"
    assert run.index('echo "push=false"') < run.index('echo "push=true"')
    assert run.count('echo "push=true"') == 1 and lines[-1] == 'echo "push=true" >> "$GITHUB_OUTPUT"'


@needs_bash
@pytest.mark.parametrize(
    ("event", "ref", "expected"),
    [
        ("push", "refs/tags/v0.1.2", "push=true\n"),
        ("workflow_dispatch", "refs/tags/v0.1.2", "push=false\n"),
        ("workflow_dispatch", "refs/heads/main", "push=false\n"),
        ("push", "refs/heads/main", "push=false\n"),
    ],
)
def test_the_gate_script_says_no_to_a_manual_run_on_a_tag(tmp_path, event, ref, expected):
    """The gate's own script, run with bash as the workflow runs it; GITHUB_OUTPUT is a file, as under Actions."""
    gate = STEPS[_at(STEPS, "id: gate\n")]
    script = "\n".join(line[10:] for line in gate.split("run: |\n", 1)[1].splitlines())
    output = tmp_path / "output"
    output.write_text("", encoding="utf-8")
    env = {
        "PATH": os.environ["PATH"],
        "GITHUB_EVENT_NAME": event,
        "GITHUB_REF": ref,
        "GITHUB_OUTPUT": str(output),
        "ENABLED": "true",
        "CONNECTION": "00000000-0000-0000-0000-000000000001",
    }
    result = subprocess.run([BASH, "-c", script], env=env, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.read_text(encoding="utf-8") == expected, f"{event} on {ref}"


def test_no_workflow_can_overwrite_a_file_on_a_release():
    """This repository attaches no file to a GitHub Release today. If a workflow ever does, it must not be able to
    replace one: `--clobber` is the flag that would."""
    for path in sorted(WORKFLOWS.glob("*.yml")):
        code = _code(path.name)
        assert "--clobber" not in code, path.name
        assert "gh release upload" not in code and "gh release create" not in code, (
            f"{path.name} writes to a GitHub Release: it needs its own already-published check first"
        )


def test_the_readme_says_what_to_do_on_a_re_run_and_after_a_release_that_stopped_half_way():
    readme = (ROOT / "README.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert "**If a release stops half-way" in readme, "the workflow's comments point at this heading"
    section = readme.split("**If a release stops half-way", 1)[1].split("</details>", 1)[0]
    for needle in (
        "next patch version",
        "Re-run",
        "could not tell",
        "refuse-published-tag.sh",
        "This version is not already published",
        "30 days",
        REPOSITORY,
    ):
        assert needle in section, needle
    assert SCRIPT.is_file()
