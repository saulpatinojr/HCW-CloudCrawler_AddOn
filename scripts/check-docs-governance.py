#!/usr/bin/env python
"""Documentation governance gate (owner decisions 2026-12-20 and 2026-12-21; CLAUDE.md "Documentation model").

The long-form documentation of this repository (the user guide, the API, the deployment pages, the runbook, the threat
model, the website routes and the decision records) lives on the HCW documentation site,
https://docs.hybridcloudworks.com/addons/cloud-crawler/, written in the `docs/addons/cloud-crawler/` folder of the
website repository saulpatinojr/HCW-HybridCloudWorks. In the owner's words: "the wiki does not exist anymore and /docs
should not [be] documentation". So this repository has no `docs/` folder and no `wiki/` folder, and Markdown is allowed
only in the files listed in ALLOWED and under ALLOWED_PREFIXES. Every relative link in those files must point at a file
or folder that exists, so nothing points at a page that has moved. Exits non-zero otherwise.

Two root files stay because something reads them, and are listed below with that reader: `UPSTREAM.md` (the running
note about the App that agents read before every change and `core-update.yml` names) and `INTEGRATION.md` (the website
integration guide, whose pasted catalogue row `guide-drift.yml` hands to the website's check).

The pattern is the Cloud Crawler App's `scripts/check-docs-governance.py`; this repository's lists are its own.

uv run python scripts/check-docs-governance.py            # validate (CI: tests/unit/test_docs_governance.py)
uv run python scripts/check-docs-governance.py --root DIR # validate another tree (tests)
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

DOCS_SITE = "https://docs.hybridcloudworks.com/addons/cloud-crawler/"
SITE_FOLDER = "docs/addons/cloud-crawler/"
ALLOWED = (
    # the repository's front page, its record of changes and its record of what was checked
    "README.md",
    "CHANGELOG.md",
    "VALIDATION.md",
    # the running note about the upstream App: agents read it before every change, core-update.yml names it
    "UPSTREAM.md",
    # the website integration guide: guide-drift.yml hands it to the website's check, which reads its catalogue row
    "INTEGRATION.md",
    # community files GitHub reads from the root
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    # the working agreements for AI coding agents
    "CLAUDE.md",
    "AGENTS.md",
    # files GitHub itself reads from .github/
    ".github/SECURITY.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/copilot-instructions.md",
    # short folder READMEs that say what the folder holds, next to the files they describe
    "infrastructure/README.md",
    "samples/README.md",
)
# Issue forms GitHub reads, and the authoring templates kept beside them (copied, then filled in).
ALLOWED_PREFIXES = (".github/ISSUE_TEMPLATE/", ".github/templates/")
# The authoring templates carry placeholder links meant for the place a copy is saved, so their links are not checked.
NO_LINK_CHECK_PREFIXES = (".github/templates/",)
MARKDOWN = {".md", ".markdown", ".mdx", ".rst"}
SKIP_PARTS = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache"}
LINK = re.compile(r"\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")


def files(root: Path) -> list[str]:
    """Tracked and untracked-but-not-ignored files; a plain walk where git is not available (tests)."""
    try:
        out = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        listed = [line for line in out.splitlines() if line]
    except subprocess.CalledProcessError, FileNotFoundError:
        listed = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    return [rel for rel in listed if not SKIP_PARTS.intersection(Path(rel).parts) and (root / rel).is_file()]


def is_markdown(rel: str) -> bool:
    path = Path(rel)
    return path.suffix.lower() in MARKDOWN or path.name.upper() == "README"


def check(root: Path) -> list[str]:
    problems: list[str] = []
    allowed_present: list[str] = []
    where = (
        f"documentation goes on the documentation site ({DOCS_SITE}), "
        f"written in the website repository's {SITE_FOLDER} folder"
    )
    for rel in files(root):
        parts = [part.lower() for part in Path(rel).parts]
        if parts[0] == "docs":
            problems.append(f"{rel}: this repository has no docs/ folder; {where}")
            continue
        if "wiki" in parts[:-1]:
            problems.append(f"{rel}: this repository has no wiki/ folder; {where}")
            continue
        if not is_markdown(rel):
            continue
        if rel in ALLOWED or rel.startswith(ALLOWED_PREFIXES):
            allowed_present.append(rel)
            continue
        problems.append(f"{rel}: Markdown outside the allowed list; {where} (see CLAUDE.md 'Documentation model')")
    for rel in allowed_present:
        if rel.startswith(NO_LINK_CHECK_PREFIXES):
            continue
        path = root / rel
        text = path.read_text(encoding="utf-8")
        for target in LINK.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            base = root if target.startswith("/") else path.parent
            if (base / target.lstrip("/")).exists():
                continue
            problems.append(f"{rel}: link target {target!r} does not exist")
    return problems


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[1]
    if "--root" in argv:
        root = Path(argv[argv.index("--root") + 1]).resolve()
    problems = check(root)
    for problem in problems:
        print(f"ERROR: {problem}", file=sys.stderr)
    if not problems:
        print("docs governance: no docs/ or wiki/ folder, Markdown only where allowed, every relative link resolves")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
