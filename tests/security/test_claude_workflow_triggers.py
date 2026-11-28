"""What starts claude.yml (the `@claude` mention workflow), read from the workflow text.

The workflow used to start on `pull_request_review` and `pull_request_review_comment` as well. Every Copilot review
started both, and GitHub holds a run that Copilot starts until a person approves it
(https://github.blog/changelog/2025-04-15-upcoming-breaking-changes-and-releases-for-github-actions/). The hold comes
before any job, so the job's `if:` cannot prevent it; in the website repository each review left a held run per line
comment and a red "failure" run with no jobs (https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1946). No
review here had asked for `@claude`, so both triggers were removed. `@claude` still works in an issue and in any comment
on an issue or on a pull request's conversation tab (both are `issue_comment`).

These tests fail if either review trigger comes back, or if any way in stops checking who wrote the comment or issue.
If a review trigger is really needed again, read the header of claude.yml first: the held runs will return with it.
"""

import re
from pathlib import Path

# Computed from this file's place, not imported from conftest, so the file is the same in every add-on repository.
ROOT = Path(__file__).resolve().parents[2]
TEXT = (ROOT / ".github" / "workflows" / "claude.yml").read_text(encoding="utf-8").replace("\r\n", "\n")
# Comment lines, and comments at the end of a line, are removed first, so a comment can never satisfy an assertion.
CODE = "\n".join(re.sub(r"\s+#\s.*$", "", line) for line in TEXT.split("\n") if not line.lstrip().startswith("#"))
# The `on:` block: every line after `on:` up to the next top-level key.
ON = re.search(r"(?ms)^on:\n(.*?)(?=^\S)", CODE).group(1).strip("\n")
# The job's `if: |` block: the lines indented deeper than `if:` itself.
JOB_IF = re.search(r"(?m)^    if: \|\n((?: {6,}.*\n)+)", CODE).group(1)
# One branch per event, joined by `||` at the end of a line (the `||` inside the issues branch sits mid-line).
BRANCHES = [branch.strip() for branch in re.split(r"\|\|\s*\n", JOB_IF) if branch.strip()]
# Which payload object holds the author for each event.
AUTHOR_OF = {"issue_comment": "comment", "issues": "issue"}


def _gate(subject: str) -> str:
    return f"""contains(fromJSON('["OWNER", "MEMBER", "COLLABORATOR"]'), github.event.{subject}.author_association)"""


def _event(branch: str) -> str | None:
    found = re.search(r"github\.event_name == '([a-z_]+)'", branch)
    return found.group(1) if found else None


def test_starts_only_on_a_new_comment_and_on_an_issue_opened_or_assigned():
    assert ON == "  issue_comment:\n    types: [created]\n  issues:\n    types: [opened, assigned]"


def test_has_no_review_trigger_so_a_copilot_review_starts_no_held_run():
    assert "pull_request_review" not in CODE, "a review trigger, or an if: branch for one, is back"


def test_still_answers_a_comment_from_the_owner_a_member_or_a_collaborator_only():
    # issue_comment covers comments on issues and on a pull request's conversation tab.
    assert "github.event_name == 'issue_comment' && contains(github.event.comment.body, '@claude')" in JOB_IF
    assert _gate("comment") in JOB_IF
    assert _gate("issue") in JOB_IF


def test_every_way_in_checks_who_wrote_it():
    # A branch without the author check would let any commenter start the job, and the job holds the sign-in secret.
    assert BRANCHES
    for branch in BRANCHES:
        event = _event(branch)
        assert event in AUTHOR_OF, f"unknown event in: {branch}"
        assert _gate(AUTHOR_OF[event]) in branch, f"no author check in the {event} branch"
    assert sorted(_event(branch) for branch in BRANCHES) == sorted(AUTHOR_OF)


def test_never_uses_pull_request_target():
    # pull_request_target runs with a token that can write, on code from a fork.
    assert "pull_request_target" not in CODE
