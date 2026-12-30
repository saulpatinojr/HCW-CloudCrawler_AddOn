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

The author check is read from the shape of the `if:`, not from where its lines break (the website repository's copy had
the same two gaps, https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1950). The condition is cut at every `||`
that is outside all brackets and quotes, however deep a branch is nested, and each piece must be an `&&` chain that
names its event and asks who wrote it. The workflow must also hold no job but `claude`, because a second job would have
its own `if:` that nothing here reads. The last tests feed the checks edited copies of the workflow text, the edits the
old cut (only at a `||` that ends a line, only the `claude` job) let through, so a check that stops working fails here
too. The real workflow file is never edited by a test.
"""

import re
from pathlib import Path

# Computed from this file's place, not imported from conftest, so the file is the same in every add-on repository.
ROOT = Path(__file__).resolve().parents[2]
TEXT = (ROOT / ".github" / "workflows" / "claude.yml").read_text(encoding="utf-8").replace("\r\n", "\n")
# Which payload object holds the author for each event.
AUTHOR_OF = {"issue_comment": "comment", "issues": "issue"}
EVENT_TERM = re.compile(r"github\.event_name == '([a-z_]+)'")


def _code(text: str) -> str:
    """The workflow without comment lines and end-of-line comments, so a comment can never satisfy an assertion."""
    return "\n".join(re.sub(r"\s+#\s.*$", "", line) for line in text.split("\n") if not line.lstrip().startswith("#"))


def _job_names(text: str) -> list[str]:
    """Every job in the workflow: the keys one level under `jobs:`, whatever their indent."""
    block = re.search(r"(?ms)^jobs:[ \t]*\n(.*?)(?=^\S|\Z)", _code(text)).group(1)
    lines = [line for line in block.split("\n") if line.strip()]
    indent = min(len(line) - len(line.lstrip()) for line in lines)
    keys = [line.strip() for line in lines if len(line) - len(line.lstrip()) == indent]
    return [re.match(r"""["']?([^"':]+)["']?\s*:""", key).group(1) for key in keys]


def _other_jobs(text: str) -> list[str]:
    """Every job but `claude`: each would have an `if:` this file does not read."""
    return [name for name in _job_names(text) if name != "claude"]


def _job_if(text: str) -> str:
    """The `claude` job's `if: |` block: the lines indented deeper than `if:` itself."""
    return re.search(r"(?m)^  claude:\n(?:(?: {4}.*)?\n)*? {4}if: \|\n((?: {6,}.*\n)+)", _code(text)).group(1)


def _gate(subject: str) -> str:
    return f"""contains(fromJSON('["OWNER", "MEMBER", "COLLABORATOR"]'), github.event.{subject}.author_association)"""


def _split_top_level(expr: str, op: str) -> list[str]:
    """Cut `expr` at each `op` (`||` or `&&`) outside every bracket and quoted string, wherever it sits on its line."""
    parts, depth, quote, start, i = [], 0, None, 0, 0
    while i < len(expr):
        ch = expr[i]
        if quote:
            quote = None if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
            assert depth >= 0, f"unbalanced brackets in: {expr}"
        elif depth == 0 and expr.startswith(op, i):
            parts.append(expr[start:i])
            start = i + len(op)
            i = start - 1
        i += 1
    assert depth == 0 and not quote, f"unbalanced brackets or quotes in: {expr}"
    parts.append(expr[start:])
    return [part.strip() for part in parts]


def _closing_bracket(text: str) -> int:
    """Where the bracket that opens `text` is closed, skipping quoted strings."""
    depth, quote = 0, None
    for i, ch in enumerate(text):
        if quote:
            quote = None if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _unwrap(expr: str) -> str:
    """Drop brackets that wrap the whole expression, `((a && b))` to `a && b`, but not the two pairs of `(a) && (b)`."""
    text = expr.strip()
    while text.startswith("(") and _closing_bracket(text) == len(text) - 1:
        text = text[1:-1].strip()
    return text


def _branches(expr: str) -> list[list[str]]:
    """Every way the condition can be true, as the `&&` chains it is made of.

    A `||` at the top of a branch, even inside its outer brackets, makes more branches.
    """
    pieces = _split_top_level(_unwrap(expr), "||")
    if len(pieces) > 1:
        return [branch for piece in pieces for branch in _branches(piece)]
    return [[re.sub(r"\s+", " ", _unwrap(term)) for term in _split_top_level(_unwrap(expr), "&&")]]


def _event(terms: list[str]) -> str | None:
    """The event a branch names, when one of its terms is exactly `github.event_name == '...'`."""
    return next((found.group(1) for found in map(EVENT_TERM.fullmatch, terms) if found), None)


def _unchecked(text: str) -> list[str]:
    """Each way into the `claude` job that does not name a known event, or does not ask who wrote it."""
    return [
        " && ".join(terms)
        for terms in _branches(_job_if(text))
        if (event := _event(terms)) not in AUTHOR_OF or _gate(AUTHOR_OF[event]) not in terms
    ]


def _edited(old: str, new: str) -> str:
    """A copy of the workflow text with one edit, which must be found exactly once. The file on disk is not touched."""
    assert TEXT.count(old) == 1, f"expected exactly one place to edit: {old}"
    return TEXT.replace(old, new)


def test_starts_only_on_a_new_comment_and_on_an_issue_opened_or_assigned():
    # The `on:` block: every line after `on:` up to the next top-level key.
    on = re.search(r"(?ms)^on:\n(.*?)(?=^\S)", _code(TEXT)).group(1).strip("\n")
    assert on == "  issue_comment:\n    types: [created]\n  issues:\n    types: [opened, assigned]"


def test_has_no_review_trigger_so_a_copilot_review_starts_no_held_run():
    assert "pull_request_review" not in _code(TEXT), "a review trigger, or an if: branch for one, is back"


def test_still_answers_a_comment_from_the_owner_a_member_or_a_collaborator_only():
    # issue_comment covers comments on issues and on a pull request's conversation tab.
    job_if = _job_if(TEXT)
    assert "github.event_name == 'issue_comment' && contains(github.event.comment.body, '@claude')" in job_if
    assert _gate("comment") in job_if
    assert _gate("issue") in job_if


def test_every_way_in_checks_who_wrote_it():
    # A branch without the author check would let any commenter start the job, and the job holds the sign-in secret.
    branches = _branches(_job_if(TEXT))
    assert branches
    assert _unchecked(TEXT) == []
    assert sorted(_event(terms) for terms in branches) == sorted(AUTHOR_OF)


def test_has_no_job_but_claude_so_no_second_job_can_skip_the_author_check():
    assert _job_names(TEXT) == ["claude"]
    assert _other_jobs(TEXT) == []


def test_catches_a_bare_condition_joined_by_or_in_the_middle_of_a_line():
    # The edits the old cut (only at a `||` that ends a line) let through. First, a bare `contains(...)` after `||`
    # on the line of the comment branch: it would let anyone whose comment says "please" start the job.
    bare = _edited(
        "contains(github.event.comment.body, '@claude') &&",
        "contains(github.event.comment.body, '@claude') || contains(github.event.comment.body, 'please') &&",
    )
    assert _unchecked(bare) == [
        "github.event_name == 'issue_comment' && contains(github.event.comment.body, '@claude')",
        f"contains(github.event.comment.body, 'please') && {_gate('comment')}",
    ]
    # The same, outside the branch's brackets and still in the middle of the line.
    after = _edited(
        "github.event.comment.author_association)) ||",
        "github.event.comment.author_association)) || contains(github.event.comment.body, '@claude') ||",
    )
    assert _unchecked(after) == ["contains(github.event.comment.body, '@claude')"]
    # A whole extra branch that names its event but asks nothing about the author.
    extra = _edited(
        "github.event.comment.author_association)) ||",
        "github.event.comment.author_association)) || (github.event_name == 'issues') ||",
    )
    assert _unchecked(extra) == ["github.event_name == 'issues'"]
    # A bare `|| true` inside a branch's brackets.
    always = _edited("github.event.issue.author_association))", "github.event.issue.author_association) || true)")
    assert _unchecked(always) == ["true"]


def test_the_old_cut_at_a_line_ending_or_missed_those_edits():
    # Why the cut changed: the old one, kept here only as a record, finds nothing wrong with the bare condition.
    bare = _edited(
        "contains(github.event.comment.body, '@claude') &&",
        "contains(github.event.comment.body, '@claude') || contains(github.event.comment.body, 'please') &&",
    )
    old_branches = [branch.strip() for branch in re.split(r"\|\|\s*\n", _job_if(bare)) if branch.strip()]
    assert all(_gate(AUTHOR_OF[EVENT_TERM.search(branch).group(1)]) in branch for branch in old_branches)
    assert _unchecked(bare) != []


def test_catches_a_second_job_the_edit_that_reading_only_the_claude_job_let_through():
    second = "  other:\n    if: github.event_name == 'issue_comment'\n    runs-on: ubuntu-26.04\n    steps: []\n"
    before = _edited("\njobs:\n", f"\njobs:\n{second}")
    assert _other_jobs(before) == ["other"]
    # After the `claude` job as well, where the first `if:` in the file is still the checked one.
    assert _other_jobs(TEXT.rstrip("\n") + "\n\n" + second) == ["other"]
    # The `claude` job's own condition is still read correctly beside the extra job.
    assert _unchecked(before) == []


def test_never_uses_pull_request_target():
    # pull_request_target runs with a token that can write, on code from a fork.
    assert "pull_request_target" not in _code(TEXT)


def _setups(text: str, tool: str) -> set[tuple[str, str]]:
    """Each actions/setup-<tool> step's commit and the version it asks for, with `${{ env.X }}` read from the file."""
    code = _code(text)
    found = set()
    for step in re.split(r"(?m)^ {6}- ", code)[1:]:
        uses = re.search(rf"uses: actions/setup-{tool}@(\S+)", step)
        if not uses:
            continue
        asked = re.search(rf"{tool}-version: *[\"']?(\$\{{\{{ *env\.(\w+) *\}}\}}|[\w.]+)", step)
        assert asked, f"a setup-{tool} step names no version"
        version = asked[1]
        if asked[2]:
            version = re.search(rf"(?m)^  {asked[2]}: *[\"']?([\w.]+)", code)[1]
        found.add((uses[1], version))
    return found


def test_runs_on_the_same_python_and_node_as_ci():
    # The runner's own Python and Node.js are older than this repository needs, so a job that sets up neither can fail,
    # or test on the wrong version, for that reason alone. A repository whose ci.yml sets up no Node.js needs none here.
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert _setups(ci, "python")
    for tool in ("python", "node"):
        assert _setups(TEXT, tool) == _setups(ci, tool), tool


def test_sets_everything_up_after_the_checkout_and_before_claude_starts():
    # ci.yml's lint job checks that this uv is the version every other workflow installs.
    code = _code(TEXT)
    steps = ["actions/checkout@", "actions/setup-python@", 'pip install "uv==', "anthropics/claude-code-action@"]
    if "actions/setup-node@" in code:
        steps.insert(3, "actions/setup-node@")
    assert [code.count(step) for step in steps] == [1] * len(steps)
    places = [code.index(step) for step in steps]
    assert places == sorted(places)
    # A failed set-up that is passed over would leave the runner's own version in use.
    assert "continue-on-error" not in code


def test_keeps_no_package_cache():
    # A comment can start this job, and a cache it saved could be read by other workflows. setup-node caches by itself
    # when package.json names npm, so it is switched off by name.
    code = _code(TEXT)
    assert "actions/cache" not in code
    assert not re.search(r"(?m)^\s*cache:", code)
    assert code.count("actions/setup-node@") == code.count("package-manager-cache: false")


def _group_condition(text: str) -> str:
    """The condition in the workflow's concurrency group: what stands before `&& github.event.issue.number`."""
    block = re.search(r"(?m)^concurrency:\n  group: >-\n((?: {4}.*\n)+)  cancel-in-progress: false$", _code(text))
    assert block, "claude.yml needs a concurrency block that never cancels a run in progress"
    group = " ".join(line.strip() for line in block.group(1).splitlines())
    found = re.fullmatch(r"claude-\$\{\{ (.*) && github\.event\.issue\.number \|\| github\.run_id \}\}", group)
    assert found, "the group is the ticket's number for a request, and the run's own id for anything else"
    return found.group(1)


def _ways(expr: str) -> list[list[str]]:
    """The branches of a condition with their terms sorted, so two conditions compare whatever order they are in."""
    return sorted(sorted(terms) for terms in _branches(expr))


def test_requests_on_one_ticket_run_one_at_a_time_and_the_group_asks_what_the_job_asks():
    # A run the job's `if:` will skip must not share a ticket's group: GitHub keeps one waiting run in a group, so
    # a plain comment would replace a request that is waiting. The group's condition is the job's, term for term.
    assert _ways(_group_condition(TEXT)) == _ways(_job_if(TEXT))
    # With the author check gone from the group, anyone's `@claude` comment would join the ticket's group again.
    loose = _edited(f"{_gate('comment')} &&\n    contains(", "contains(")
    assert _ways(_group_condition(loose)) != _ways(_job_if(loose))
