# AGENTS.md — guidance for coding agents (Copilot coding agent, Codex, Claude)

This is `saulpatinojr/HCW-CloudCrawler_AddOn`: the lab edition of Cloud Crawler. It checks evidence a visitor uploads
(an Azure Resource Graph export, or a Terraform state or plan) against an architecture decision, holds the result in
memory for two hours, and has no cloud connectivity by design. The engine, `cloud-crawler-core`, is written and
released by `saulpatinojr/HCW-CloudCrawler_App` (ADR 0001) and installed here as its release wheel, pinned by URL in
`pyproject.toml` (the `# CORE_REF` line) and by sha256 in `uv.lock`; `core-update.yml` opens the pull request for each
new release. Detector and tool changes go upstream first. Read `UPSTREAM.md` before changing behaviour.

Build and test: `uv sync --all-packages`, then `uv run ruff check . && uv run ruff format --check .` and
`uv run pytest -q --cov=src --cov-fail-under=85`. Record what ran and what did not in `VALIDATION.md`.

Rules and things that must never be weakened: `CLAUDE.md`. The contribution contract: `CONTRIBUTING.md`. Review
expectations: `.github/copilot-instructions.md`. Where each document is: the HCW documentation site, https://docs.hybridcloudworks.com/addons/cloud-crawler/
(`CLAUDE.md`, "Documentation model"; this repository has no `docs/` folder). A change made by an agent
goes through review, fixes, and a check of the current head before it is merged.
