"""scripts/check-docs-governance.py: no docs/ or wiki/ folder, Markdown only where CLAUDE.md allows it, live links.

The guides and decision records moved to the HCW documentation site on 2026-12-21 (owner decisions of 2026-12-20 and
2026-12-21; CLAUDE.md "Documentation model"). This test runs the gate on the repository itself, so the `test` job
enforces it, and proves on a small made-up tree that it fails for each thing it is meant to catch.
"""

from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check-docs-governance.py"


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, check=False)


def _tree(tmp_path: Path) -> Path:
    tree = tmp_path / "repo"
    (tree / "samples").mkdir(parents=True)
    (tree / "README.md").write_text("# x\n[changes](CHANGELOG.md) [samples](samples/README.md)\n", "utf-8")
    changelog = "# changes\n[site](https://docs.hybridcloudworks.com/) [top](#changes)\n"
    (tree / "CHANGELOG.md").write_text(changelog, "utf-8")
    (tree / "UPSTREAM.md").write_text("# upstream\n[front](README.md)\n", "utf-8")
    (tree / "samples" / "README.md").write_text("[up](../README.md)\n", "utf-8")
    return tree


def test_the_repository_itself_passes():
    result = _run()
    assert result.returncode == 0, result.stderr
    assert not (ROOT / "docs").exists(), "this repository has no docs/ folder"


def test_the_files_that_readers_need_stay_where_they_are_read():
    assert (ROOT / "UPSTREAM.md").is_file(), "core-update.yml and CLAUDE.md name UPSTREAM.md"
    guide = (ROOT / "INTEGRATION.md").read_text(encoding="utf-8")
    assert "## Catalogue row" in guide and "```js" in guide, "the website's check reads the row under this heading"
    workflow = (ROOT / ".github" / "workflows" / "guide-drift.yml").read_text(encoding="utf-8")
    assert "guide-path: INTEGRATION.md" in workflow
    assert (ROOT / ".github" / "assets" / "cloud-crawler-sample-result.png").is_file(), "the README shows this picture"


def test_a_clean_tree_passes(tmp_path):
    result = _run("--root", str(_tree(tmp_path)))
    assert result.returncode == 0, result.stderr


def test_any_file_under_docs_is_refused_and_the_message_names_the_site(tmp_path):
    tree = _tree(tmp_path)
    site = runpy.run_path(str(SCRIPT))["DOCS_SITE"]
    for stray in ("docs/api.md", "docs/adr/0005-new.md", "docs/assets/picture.png", "Docs/runbook.md"):
        path = tree / stray
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n", encoding="utf-8")
        bad = _run("--root", str(tree))
        assert bad.returncode == 1 and stray in bad.stderr, stray
        assert site in bad.stderr and "wiki" not in bad.stderr.lower()
        path.unlink()


def test_a_wiki_folder_is_refused_anywhere(tmp_path):
    tree = _tree(tmp_path)
    for stray in ("wiki/Home.md", ".github/wiki/page.txt", "Wiki/data.json"):
        path = tree / stray
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n", encoding="utf-8")
        bad = _run("--root", str(tree))
        assert bad.returncode == 1 and stray in bad.stderr and "wiki/" in bad.stderr, stray
        path.unlink()
    (tree / "wiki.py").write_text("x = 1\n", encoding="utf-8")
    assert _run("--root", str(tree)).returncode == 0, "a file merely named wiki is not a wiki folder"


def test_markdown_outside_the_allowed_list_is_refused(tmp_path):
    tree = _tree(tmp_path)
    for stray in ("guide.md", "src/notes.md", ".github/docs/runbook.md", "samples/more/README.md", "web/help.rst"):
        path = tree / stray
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# stray\n", encoding="utf-8")
        bad = _run("--root", str(tree))
        assert bad.returncode == 1 and stray in bad.stderr, stray
        path.unlink()
    for allowed in (".github/ISSUE_TEMPLATE/task.md", ".github/templates/task.md"):
        path = tree / allowed
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# form\n[placeholder](./related-tool.md)\n", encoding="utf-8")
    result = _run("--root", str(tree))
    assert result.returncode == 1, "an issue form's links are checked"
    assert ".github/ISSUE_TEMPLATE/task.md" in result.stderr and ".github/templates/" not in result.stderr
    (tree / ".github" / "ISSUE_TEMPLATE" / "task.md").write_text("# form\n", encoding="utf-8")
    assert _run("--root", str(tree)).returncode == 0, "an authoring template's placeholder links are not checked"


def test_a_relative_link_to_a_missing_file_is_refused(tmp_path):
    tree = _tree(tmp_path)
    (tree / "README.md").write_text("[moved](docs/api.md#limits)\n", encoding="utf-8")
    bad = _run("--root", str(tree))
    assert bad.returncode == 1 and "docs/api.md" in bad.stderr
    (tree / "README.md").write_text("# x\n", encoding="utf-8")
    (tree / "samples" / "README.md").write_text("[gone](../docs/api.md)\n", encoding="utf-8")
    bad = _run("--root", str(tree))
    assert bad.returncode == 1 and "../docs/api.md" in bad.stderr
