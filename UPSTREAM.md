# What's new upstream

The memory file for this repository about its upstream, `saulpatinojr/HCW-CloudCrawler_App` (the App edition). Newest
entries first. Written for a reader, human or Claude session, who has not seen earlier conversations.

Until 2026-12-21 this file was `docs/whats-new-upstream.md`. It moved to the root when the rest of `docs/` moved to the
HCW documentation site (https://docs.hybridcloudworks.com/addons/cloud-crawler/): it stays in the repository because agents read it before every
change and `core-update.yml` names it. An older entry below that names a `docs/...` file names where that file was then;
those pages are now on the site.

## How to use this file

Read it before you change behaviour here, adopt a new engine release, or answer a question about what the App has
done. When the App changes something that reaches this repository, add an entry at the top of "What changed" in the
same change set (the App's `CLAUDE.md` asks for this too), and refresh the table below.

## Current upstream state

Written on 2026-10-26 against the App's release [v0.1.0](https://github.com/saulpatinojr/HCW-CloudCrawler_App/releases/tag/v0.1.0);
the table below was refreshed on 2026-12-27 against [v0.4.1](https://github.com/saulpatinojr/HCW-CloudCrawler_App/releases/tag/v0.4.1),
the release this repository pins since pull request 170 (before that, `v0.4.0` from pull request 164, `v0.2.0` from pull request 138 and `v0.1.1` from
pull request 51).
`v0.1.0` was published
2026-10-26 04:00 UTC from commit `8142b69`. Before that, on 2026-10-24, the App's `main` was at commit `9bad3d1`
(merge of pull request [34](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/34), Microsoft Entra sign-in in the App
host); nothing under `packages/` had changed since commit `4ba5add`.

| Question | Answer | How it was checked |
| --- | --- | --- |
| Has the App published a release? | **Yes: `v0.1.0`** (2026-10-26), **`v0.1.1`** (2026-11-04), **`v0.2.0`** (2026-12-18; see the entries of 2026-12-18), **`v0.2.1`** and **`v0.3.0`** (both 2026-12-26), **`v0.4.0`** (2026-12-27; see the entries of 2026-12-26) and **`v0.4.1`** (2026-12-27, fixes only, the engine pinned here). `v0.1.0` and `v0.1.1` have three files each, named for their version: the wheel, the source archive and `cloud-crawler-core.cdx.json` (the software bill of materials). From `v0.2.0` on there is a fourth, `cloud_crawler_core-<version>.intoto.jsonl` (the provenance file). | `gh api repos/saulpatinojr/HCW-CloudCrawler_App/releases/tags/v0.2.0`, read on 2026-12-18; `gh release list` for `v0.2.1` and `v0.3.0`, 2026-12-26; `gh release view` for `v0.4.0` and `v0.4.1`, 2026-12-27 |
| What does `core-update.yml` do today? | It reads the `# CORE_REF v0.4.1` line now in `pyproject.toml` and compares it with the App's latest release. At `v0.4.1` it reports "already at v0.4.1" and stops; when the App tags a newer release it opens the bump pull request, moving the pin and the version line of the engine's static metadata (marker `# CORE_METADATA`, see "First adoption", the paragraph after item 7) together. Since 2026-10-31 it does this in **two jobs**: `bump` runs the new engine through this edition's lint and tests with no secret; `pull-request` runs no project or engine code, regenerates `pyproject.toml` and `uv.lock` itself, refuses the first job's files unless they match exactly, and only then uses the App key (see the entry of 2026-10-31 below). | `.github/workflows/core-update.yml`; the first adoption added the line by hand (see "First adoption", done) |
| Engine version in the App | `cloud-crawler-core` 0.4.1; the App edition is also 0.4.1 | Read from the `v0.4.1` tag on 2026-12-27 |
| What this repository pins | **`cloud-crawler-core` 0.4.1**, by release-asset URL on one line of `pyproject.toml`, with the wheel's sha256 `d0e7e66dc180f40b30081595ca19a1ebc7b9febd94bba17dfd64a754692ca7ec` recorded in `uv.lock` (pull request 170). On 2026-12-27 that sha256 matched the digest GitHub reports for the release asset, and `gh attestation verify` accepted the wheel's signed build proof. Before it, 0.4.0 (sha256 `ab23f875…`, pull request 164), 0.2.0 (sha256 `19f48f6e…`, pull request 138) and 0.1.1 (sha256 `45a5def5…`). | `gh release view v0.4.1` (asset digest), `gh attestation verify` and `uv.lock`, 2026-12-27 |
| Does the engine's log-word list match the lab's? | **No, and it is not copied any more.** The old copy of the engine's redaction module had drifted: ten words that only the lab logs (`session_opened`, `session_closed`, the five `turnstile_*` outcomes, `unsupported_media_type`, `arg-json`, `arg-csv`) are not in the engine's list. `security/redaction.py` is now a thin module: the engine's `scrub`, `VisitorDataError` and guard, plus those ten words. | `tests/security/test_engine_adoption.py` |
| Compatible with this repository's pins? | **Yes, with the 0.4.1 wheel pinned here**; nothing had to change for it (0.4.0 needed this edition to serve the fourth report file, the entry of 2026-12-26). The engine 0.4.1 still requires Python `>=3.15.2,<3.16` and only `pydantic>=2.14,<3`. The earlier history of the Python floor is in the entries of 2026-11-03 and 2026-11-14 below. | The wheel's metadata, and pull request 170's checks, 2026-12-27 |
| Azure MCP Server | Pinned to 3.0.0 in the App (ADR 0001). **This repository never calls it.** | App ADR 0001 and 0003 |

## What changed

### 2026-12-28: release 0.5.0 of this edition is prepared (nothing new upstream to adopt)

- The App's `v0.4.1` is still its newest release and is pinned here. This repository's release pull request moves its own
  version to `0.5.0` (`pyproject.toml`, `__version__`, `uv.lock`) and folds the changelog.
- The App's own `0.5.0` is prepared on the same day. It changes the App's web page and no engine code, so nothing here waits
  for it. `core-update.yml` opens the usual pull request once it is published.

### 2026-12-27: the engine guards `findings.csv` for semicolon computers itself (released as `v0.4.1`)

- [App pull request 146](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/146) makes the engine put an apostrophe in front of text that would start a
  formula after a semicolon, a line break or a tab inside a name, not only at the start of a cell. The App
  published it in [`v0.4.1`](https://github.com/saulpatinojr/HCW-CloudCrawler_App/releases/tag/v0.4.1) on 2026-12-27; it is the engine's only change since `v0.4.0`.
- Adopted here in pull request 170. **Nothing had to change for it**; visitors get it with this edition's next image. `_spreadsheet_text` in `analysis.py` already guards semicolons and
  line breaks, and adds nothing where the engine has put an apostrophe. Keep it: it also adds the UTF-8 mark, which the
  engine does not. The tests here that read `findings.csv` passed with the changed engine on 2026-12-27.

### 2026-12-27: release 0.4.0 of this edition is prepared (nothing new upstream)

- Nothing changed upstream since the App's `v0.4.0`, which is pinned here (entry below). This repository's release pull
  request moves its own version to `0.4.0` (`pyproject.toml`, `__version__`, `uv.lock`) and folds the changelog. That
  both versions read 0.4.0 is a coincidence. It is the first image with an engine newer than 0.1.1.

### 2026-12-26: five more rules, a fourth report file, and records that can be kept (released as `v0.4.0`)

The App published [`v0.4.0`](https://github.com/saulpatinojr/HCW-CloudCrawler_App/releases/tag/v0.4.0) on 2026-12-27.
`core-update.yml` looks every six hours and opens the usual pull request, now from `v0.2.0` straight to `v0.4.0`, so the
entry about `v0.3.0` below applies as well. Read both before merging it. The changes came with
[App pull request 142](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/142).

- **This one needed a change here, made in pull request 164.** `findings.csv` is served as a download (`FILES` in
  `routes/uploads.py`) and the pane has a button for it. `analysis.py` adds the UTF-8 mark and guards the character after
  a semicolon or a line break too, for computers whose list separator is a semicolon. `decisions.py` accepts a list for the
  parameter `patterns` of `name-pattern`, which it refused for every parameter. What was written before the change:
- `report.bundle` now returns a fourth file, `findings.csv`. `analysis.py` passes on
  every file `bundle` returns, `routes/uploads.py` knows the content type of three, and `tests/unit/test_upload_api.py`
  expects exactly three. `tests/security/test_report_markdown.py` fails too: it wants no text from an upload to appear raw
  in any report file, and a CSV file carries names as they are. So the bump's tests will fail (checked on 2026-12-26 by
  running this repository's tests against the branch) until this edition either serves the file (type
  `text/csv; charset=utf-8`, as a download; the website's pane then lists it) or leaves it out on purpose. The engine
  guards its cells against being run as spreadsheet formulas. The note in `analysis.py` that says "one of the three report files" changes with it.
- **Five new detector ids:** `https-only`, `tls-minimum`, `customer-managed-key`, `type-allowed`, `name-pattern`. A
  visitor's decision may name them as soon as the engine is adopted, because `decisions.py` accepts what `DETECTORS`
  holds. No id was renamed. A Terraform row carries none of the first three settings, so it answers `unknown`.
- **Verdicts that change for the same upload:**
    - A Resource Graph export that Azure cut short is marked `truncated`, and a rule over it says that part is `unknown`.
    - A subscription in the decision's scope that no evidence describes gives an `unknown` instead of nothing.
    - A payload nested more than 100 levels deep is refused (`too_large`) for every kind, not only Terraform. This
      edition never gets there: it refuses anything deeper than 64 levels first (`too_complex`).
    - Name filters in a scope ignore letter case.
- **Evidence from `group_resource_list`** (Azure MCP) gives resources with a name, type and region only. Rules about
  settings do not judge them, and a resource that a later whole reading of its subscription lacks no longer counts. This edition collects nothing from Azure, so it does not meet them.
- **`InMemoryLedger` has `dump`, `load`, `prune` and `evaluations`,** and `TABLES` and `LEDGER_SCHEMA` describe what is
  dumped. A contradiction is now one per claim, resource and Advisor recommendation, and closes when the claim is answered in
  full without it. A declined review is asked again only when something new breaks. Nothing in this repository's `src/` uses the ledger.
- **New engine models:** `Evaluation` and `ListedResourceRow`; Advisor rows gain `description`, `benefits` and
  `learnMoreLink`. **New log words:** `decision_retired`, `superseded`, `deprecated`, `rejected`.
- **Tool schemas in the App, additions only:** new tools `detector_list`, `adr_retire`, `drift_history` and
  `report_bundle`; `adr_create` takes `supersedes`; `drift_list` answers with `countsUntil`. The tool layer is not part of
  the engine.
- **App only, nothing reaches this edition:** the fuller web page, keeping records in a file or in Azure Storage, and
  reading Azure on a timer (App decision record 0011; the next is 0012).

### 2026-12-26: the App gains a web page, and the engine judges only what was read (released as `v0.3.0`)

The App published [`v0.3.0`](https://github.com/saulpatinojr/HCW-CloudCrawler_App/releases/tag/v0.3.0) on
2026-12-26 ([engine run](https://github.com/saulpatinojr/HCW-CloudCrawler_App/actions/runs/52059307546)).
When this was written the same day, this repository still pinned `v0.2.0` and the bump pull request was not open yet: the
last scheduled run of `core-update.yml` was before the release. A later run (every six hours) should open it. Read this
before merging it.

- **The pull request goes from `v0.2.0` straight past `v0.2.1`, and since 2026-12-27 to `v0.4.0`.** `v0.2.1`, published earlier the same day,
  changed only the version number in the engine; its fix is in the App's own Azure reading.
- **The web page is the App's own.** It is served by the App's program, not by the engine, and nothing of it reaches this
  edition. The website keeps framing this edition's pane.
- **The three observation detectors answer `unknown` more often** (`advisor-findings`, `retirement-exposure`,
  `policy-assignment-present`). They read only Azure MCP results, which this edition does not collect, so a visitor's
  uploads are judged as before. Ids, versions, parameters and expectations are the same. What is now `unknown` instead
  of `supported`: a subscription in scope with no answer, an answer marked `truncated`, a question the query did not
  ask, a retirement window longer than the query looked ahead, and a recommendation without a known status.
- **Other changes in the same detectors:** of a collection run's answers only the newest to each question counts; a
  recommendation two records carry is counted once; and `policy-assignment-present` finds an assignment at a management
  group, and one at the subscription when the decision names resource groups.
- **`InMemoryLedger.record` keeps one open proposal per contradicted claim.** Evaluating again updates it (same id, new
  evidence ids) instead of adding a copy. Nothing in this repository's `src/` uses that ledger today.
- **Tool schemas in the App, additions only:** `drift_list` takes `latestOnly` and answers with `evaluatedAt`, `summary`
  and `byClaim`; `review_decide` takes `seenEvidenceIds`. The App's tool layer is not part of the engine, so copy them only
  if this edition wants them.
- **The next App decision record is 0011**; 0009 (open to listed addresses) and 0010 (the web page) are on the site.

### 2026-12-21: this repository's own documentation moved to the HCW documentation site (no upstream change)

- **Not an upstream change; recorded here because this file moved.** The owner approved on 2026-12-21 moving the
  add-ons' own documentation the way the App's moved on 2026-12-20. This repository's `docs/` pages (the user guide,
  the output bundle, the HTTP API, the lab-host and appliance pages, the runbook, the threat model and the website
  routes) and its decision records 0001 to 0004 are now in the
  [Cloud Crawler AddOn](https://docs.hybridcloudworks.com/addons/cloud-crawler/) section of the site, written in the
  website repository's `docs/addons/cloud-crawler/` folder. New decision records for this edition are written there
  (next number 0005).
- **This file is now `UPSTREAM.md`, at the root**, and every reference to it moved with it (`CLAUDE.md`, `AGENTS.md`,
  `README.md`, the comment in `core-update.yml`, and the App's `CLAUDE.md`, pull request template, Copilot
  instructions and README, which ask that App changes be recorded here).
- **The website integration guide** stayed in the repository too, as `INTEGRATION.md` at the root, because the
  weekly website check reads its pasted catalogue row; `guide-drift.yml` names it with `guide-path`.
- `scripts/check-docs-governance.py` (run by `tests/unit/test_docs_governance.py`) now refuses a `docs/` or `wiki/`
  folder and Markdown outside the allowed list. The engine, its pin and `core-update.yml`'s behaviour are untouched.

### 2026-12-20: the App's documentation moved to the HCW documentation site (nothing changes here)

- **Where to read the App now.** The owner decided on 2026-12-20 that the App repositories keep no wiki and no
  `docs/` folder. The App's guide pages (configuration, troubleshooting, known limitations, Deploy to Azure and the
  rest) and its decision records 0001 to 0008 moved to
  [docs.hybridcloudworks.com/apps/cloud-crawler](https://docs.hybridcloudworks.com/apps/cloud-crawler/), written in
  the website repository's `docs/apps/cloud-crawler/` folder. A link to `HCW-CloudCrawler_App/blob/main/docs/...` now
  points at a deleted file: use the site instead. The links in this file and in `CLAUDE.md` were updated.
- **New App decision records are written on the site** (the App's next number is 0009), and the App's own GitHub
  Pages build was retired. The App gained `scripts/check-docs-governance.py`, which refuses a `docs/` folder there.
- **Nothing reaches this edition.** The engine, its release files and `core-update.yml` are untouched; there is
  nothing to run here. This repository's own `docs/` folder was not moved by that change.

### 2026-12-18: `v0.2.0` adopted (pull request 138)

- The App published `v0.2.0` at 11:43 UTC from commit `cd47d78`
  ([release](https://github.com/saulpatinojr/HCW-CloudCrawler_App/releases/tag/v0.2.0)). It has four files, the
  provenance file being new.
- `core-update.yml`, started by hand at 11:45 UTC, opened pull request 138 ("adopt upstream v0.2.0 (compatible)"). It
  changed only the pin, the engine's static-metadata version and its entry in `uv.lock`. The new sha256 equals the
  release asset's digest. Its checks were green and it merged; `main` stayed green.
- Nothing in this edition changed: the engine's code is the same as 0.1.1. The table above is refreshed.

### 2026-12-18: the App prepares release `v0.2.0` (the engine's code is unchanged)

- **A new engine version is on its way.** The App moves its version from 0.1.1 to 0.2.0 (App pull request
  [126](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/126)). The owner pushes the tag `v0.2.0` once that
  is merged and both of the App's dry runs are green.
- **The engine's code is the same as in 0.1.1.** Between `v0.1.1` and the release commit, `packages/cloud-crawler-core/src`
  differs in two lines: the version constant and one word in a comment. Nothing that runs changed. What differs is the
  package around it, all of which this edition already meets: it needs Python 3.15.2 or later (this repository requires
  `>=3.15.2,<3.16`), and the wheel and source archive carry the licence text.
- **The release has a fourth file**, `cloud_crawler_core-0.2.0.intoto.jsonl`: signed proof of which workflow, tag and
  commit built the wheel. `core-update.yml` pins the wheel by URL and sha256 as before and does not need it.
- **What happens here:** once `v0.2.0` is published, `core-update.yml` (every six hours, or started by hand) opens the
  pull request that moves the `# CORE_REF` pin from `v0.1.1` to `v0.2.0`. That pull request is reviewed and merged like
  any other; update the "Current upstream state" table above when it merges.

### 2026-12-18: the App gains an image release workflow and a hosted run (nothing changes here)

- **A second workflow now runs on the App's release tags.** From the first release after `v0.1.1`, a version tag in
  the App also starts `publish-images.yml`, which publishes the App's own appliance image once the owner switches
  it on (App pull request [125](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/125), following App
  ADR [0008](https://docs.hybridcloudworks.com/apps/cloud-crawler/decisions/0008-hosted-run-on-container-apps-with-azure-mcp-over-http/)).
  It has no write access to the repository and never touches the GitHub Release.
- **Nothing changes for this edition.** The engine wheel, its URL, its sha256, the release's files and the App's
  `publish-core.yml` are untouched, and nothing under the App's `packages/` changed. `core-update.yml` needs no
  change, and there is nothing to run here.
- **The App can now be hosted** (App pull request [120](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/120)):
  it reaches Azure MCP Server 3.0.0 over HTTP with a managed identity. That is the App's own host code. This
  edition still never calls Azure MCP and still cannot construct an Azure credential.

### 2026-12-16: release 0.3.4 of this edition is prepared (nothing new upstream)

- Nothing changed upstream: the App's newest release is still `v0.1.1` (read on 2026-12-16), and the pin here stays
  `cloud-crawler-core` 0.1.1. This repository's release pull request moves its own version to `0.3.4`
  (`pyproject.toml`, `__version__`, `uv.lock`) and folds the changelog. The release exists only to publish the lab
  image again on the `python:3.15.3-slim-trixie` base, because the website's weekly Docker Scout check flags two
  fixable high-severity `glibc` vulnerabilities in `v0.3.3`
  ([run 49742442018](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/49742442018)).

### 2026-12-02: release 0.3.3 of this edition is prepared (nothing new upstream)

- Nothing changed upstream: the App's newest tag is still `v0.1.1` (read on 2026-12-02), and the pin here stays
  `cloud-crawler-core` 0.1.1. This repository's release pull request moves its own version to `0.3.3`
  (`pyproject.toml`, `__version__`, `uv.lock`) and folds the changelog. The release exists only to rebuild the lab
  image, so that its Debian upgrade step picks up the fixed `libzstd1` (`1.5.7+dfsg-1+deb13u1`) for CVE-2026-124851,
  which the website's weekly image scan found in `v0.3.2`
  ([HCW-HybridCloudWorks#2009](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/2009)).

### 2026-11-24: App releases gain a provenance file (no change needed here)

- From the first App release after `v0.1.1`, the release page carries a fourth file,
  `cloud_crawler_core-<version>.intoto.jsonl`, next to the wheel, the sdist and `cloud-crawler-core.cdx.json`. It is
  the wheel's build provenance (a signed record of which workflow, tag and commit built it), the same proof GitHub
  already kept in its attestation store, now also attached as a file
  ([HCW-CloudCrawler_App#104](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/104), merged 2026-11-24).
- Reaches this repository? No. `core-update.yml` reads only the newest release's tag and fetches the wheel by its
  exact address; `uv.lock` pins the wheel's sha256. The wheel's name, address and contents are unchanged, and
  `v0.1.0` and `v0.1.1` are untouched.
- What to run: nothing. Optional check of an adopted wheel, with the two files downloaded into one folder (the
  version is the release adopted): `gh attestation verify cloud_crawler_core-0.1.2-py3-none-any.whl --repo
  saulpatinojr/HCW-CloudCrawler_App --bundle cloud_crawler_core-0.1.2.intoto.jsonl`. Exit code 0 means the wheel is
  the one that workflow built. Not run yet: no release carries the file until the next App release.

### 2026-11-23: release 0.3.2 of this edition is prepared (nothing new upstream)

- Nothing changed upstream: the App's latest release is still `v0.1.1` (read on 2026-11-23), and the pin here stays
  `cloud-crawler-core` 0.1.1. This repository's release pull request moves its own version to `0.3.2`
  (`pyproject.toml`, `__version__`, `uv.lock`) and folds the changelog. The release exists only to rebuild the lab
  image, so that its Debian upgrade step picks up the fixed `glibc` (`libc6` and `libc-bin` `2.41-12+deb13u5`) for
  CVE-2026-19499 and CVE-2026-5435, which the website's image scan found in `v0.3.1`
  ([run 45092780931](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/45092780931)).

### 2026-11-14: the workflow runtime check moves to round five, the last planned round (website [#1726](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1726), NetworkEyes_App [#405](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/405))

- The check that every workflow step running Python or Node.js sets its version up first has a fifth round: a step whose
  `shell:` is written but empty (`shell:`, `~`, `null`, a comment alone, `''`) now uses the job's or the workflow's
  default shell, as GitHub's runner does, and a job whose own `defaults.run.shell` is null now uses the workflow's. Its
  canonical copy is the Python one in HCW-NetworkEyes_App
  ([HCW-NetworkEyes_App#405](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/405), merged on 2026-11-14); the
  website's JavaScript twin merged in
  [HCW-HybridCloudWorks#1726](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1726). This repository's
  `tests/security/test_workflow_runtime_setup.py` is refreshed from the canonical copy in the same pull request as this
  entry; only its own lists stay its own.
- **The last planned round.** The owner decided on 2026-11-14 that round five is the last planned round. After it, this
  check changes only when (1) a real HCW workflow trips it or would get past it, or (2) a reviewer shows a way past it
  that a workflow could plausibly be written with. Any other edge case a reviewer raises is added to the known-limits
  list in the test file's header, not to a new round.
- **Reaches this edition? Only as this test.** No engine, catalog, rule, wheel or release change comes with it, so
  `core-update.yml` has nothing to adopt. The App (HCW-CloudCrawler_App) keeps its own copy
  (`tests/unit/test_workflow_runtime_setup.py`); it moves to round five in
  [HCW-CloudCrawler_App#95](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/95), opened alongside this one.
- What the test now reads is in this repository's `CHANGELOG.md` entry of the same date.

### 2026-11-14: the workflow runtime check moves to round four (website [#1725](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1725), NetworkEyes_App [#403](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/403))

- The check that every workflow step running Python or Node.js sets its version up first has a fourth round: it
  reads `coproc`, reads a step's `shell:` as the runner passes it on (no shell fills in `$PATH` there), treats a
  `shell:` holding a GitHub expression it cannot read as able to run either runtime, and holds Python to 3.15.2, the
  newest 3.15 release. Its canonical copy is the Python one in HCW-NetworkEyes_App
  ([HCW-NetworkEyes_App#403](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/403), merged on 2026-11-14); the website's JavaScript twin merged
  in [HCW-HybridCloudWorks#1725](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1725). This repository's `tests/security/test_workflow_runtime_setup.py` is refreshed from the
  canonical copy in the same pull request as this entry; only its own lists stay its own.
- **Reaches this edition? Only as this test.** No engine, catalog, rule, wheel or release change comes with it, so
  `core-update.yml` has nothing to adopt. The App (HCW-CloudCrawler_App) keeps its own copy (`tests/unit/test_workflow_runtime_setup.py`); it moved to round four in
  [HCW-CloudCrawler_App#91](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/91), merged on 2026-11-14
  together with the Python 3.15.2 change in the entry below.
- What the test now reads is in this repository's `CHANGELOG.md` entry of the same date.

### 2026-11-14: the App and this repository both require Python 3.15.2 (owner decision)

- The owner decided on 2026-11-14 that every Hybrid Cloud Works Python repository requires the latest stable release
  of Python 3.15, which is 3.15.2 (released 2026-10-25). The App, in
  [HCW-CloudCrawler_App#91](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/91) (merged on 2026-11-14, merge
  commit `9b32b20`, together with round four of the runtime check in the entry above), moved `requires-python` from
  `>=3.15.1,<3.16` to `>=3.15.2,<3.16` in both of its `pyproject.toml` files, including the engine
  `cloud-crawler-core`, and re-locked `uv.lock` with uv 0.13.8
  (no package version moved; its `requirements.lock.txt` is unchanged). A wheel built from that change says
  `Requires-Python: <3.16,>=3.15.2`. This repository makes the same move in its own pull request.
- **What reaches this repository:** the engine's `Requires-Python`, at the App's next release. That wheel will not
  install on Python 3.15.0 or 3.15.1. This repository then requires the same range and runs 3.15.2
  (`infrastructure/docker/versions.env`), so `core-update.yml` adopts it as usual and
  `test_wheel_accepts_every_python_the_project_allows` stays green. The `v0.1.1` pin (`<3.16,>=3.14.6`) is unaffected.
- Not checked: the App's next release, which is not tagged yet (the newest App release was still `v0.1.1` when this was
  re-read on 2026-11-14, after the merge).

### 2026-11-14: the workflow runtime check moves to round three here and in the App (website [#1722](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1722), NetworkEyes_App [#399](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/399))

- The check that every workflow step running Python or Node.js sets its version up first has a third round of rules
  (the list on [HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707), plus the fixes
  from its review). Its canonical copy is the Python one in HCW-NetworkEyes_App
  ([HCW-NetworkEyes_App#399](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/399), merged); the website's
  JavaScript twin merged in [HCW-HybridCloudWorks#1722](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1722).
  This repository's `tests/security/test_workflow_runtime_setup.py` is refreshed from the canonical copy in the same
  pull request as this entry; only its own lists stay its own.
- **Reaches this edition? Only as this test.** No engine, catalog, rule, wheel or release change comes with it, so
  `core-update.yml` has nothing to adopt. The App (HCW-CloudCrawler_App) gets the same change in its own pull request,
  so its copy (`tests/unit/test_workflow_runtime_setup.py`) and this one stay alike.
- Copilot's review of these pull requests found six more ways past the check, a review of those fixes one more, and
  Copilot's second round six more (a `sudo` inside a script `sudo` runs, a PATH replaced, removed or cleared for one
  command, the runner's interpreter named directly, one-line `case` clauses, `${{ matrix.* }}` in the workflow-level
  `env:`, pipx under a step's `shell:`, free-threaded Python names such as `python3.14t`, a listed step under a sudo
  `shell:`, and a `defaults:` written as a one-line mapping); they were fixed in the canonical copies first and are in
  this repository's copy in the same pull request, still with nothing to adopt.
- What the test now reads is in this repository's `CHANGELOG.md` entry of the same date.

### 2026-11-13: the App's release workflows move to uv 0.13.8 (no change in what the release holds)

- The App's [pull request 88](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/88) (website [#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)) moves every App workflow from uv 0.13.7 to
  0.13.8, a bug-fix release, the same version this repository adopts in its own pull request. It changes no engine
  code, no detector, no tool schema and no lockfile.
- **What reaches this repository:** nothing that differs in content. Built in two scratch copies of the App's `main`
  on 2026-11-13, the engine wheel and its source archive from uv 0.13.8 are byte-identical to 0.13.7's (the wheel's
  sha256 is `68945ea9…fd0a` with both). The software bill of materials, `cloud-crawler-core.cdx.json`, lists the same
  five packages in the same shape and size; only its tool version line (now uv 0.13.8), its random serial number and
  its timestamp differ, and the last two change on every run anyway.
- **Nothing to do here:** `core-update.yml` reads only the release's tag and the wheel's address and sha256; nothing in
  this repository reads the bill of materials.

### 2026-11-13: the workflow runtime check moves to round two here and in the App

- The check that every workflow step running Python or Node.js sets its version up first has a second round of rules.
  Its canonical copy is the Python one in HCW-NetworkEyes_App
  ([HCW-NetworkEyes_App#395](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/395)); the website's JavaScript
  twin merged in [HCW-HybridCloudWorks#1719](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1719). This
  repository's `tests/security/test_workflow_runtime_setup.py` is refreshed from the canonical copy in the same pull
  request as this entry; only its own lists stay its own.
- **Reaches this edition? Only as this test.** No engine, catalog, rule, wheel or release change comes with it, so
  `core-update.yml` has nothing to adopt. The App (HCW-CloudCrawler_App) gets the same change in its own pull request,
  so its copy (`tests/unit/test_workflow_runtime_setup.py`) and this one stay alike.
- What the test now reads is in this repository's `CHANGELOG.md` entry of the same date.

### 2026-11-13: the App's release workflows move to uv 0.13.7, and the bill of materials grows

- The App's pull request `claude/runtime-followups-1707` (HCW-HybridCloudWorks#1707) moves every App workflow from
  uv 0.11.32 to 0.13.7, the same version this repository's own pull request of that name adopts. It changes no engine
  code, no detector, no tool schema and no lockfile.
- **What reaches this repository:** the next App release's software bill of materials, `cloud-crawler-core.cdx.json`
  (the list of what the engine wheel depends on), is written by uv 0.13.7. It lists the same five packages, but each
  entry now also carries its download addresses and sha256 hashes, so the file grows from about 2 KB to about 19 KB.
  The wheel built by 0.13.7 is byte-identical to 0.11.32's (checked in a scratch copy on 2026-11-13).
- **Nothing to do here:** `core-update.yml` reads only the release's tag and the wheel's address and sha256; nothing in
  this repository reads the bill of materials. If a later change starts reading it, expect the 0.13.7 shape.

### 2026-11-09: release 0.3.1 of this edition is prepared (nothing new upstream)

- Nothing changed upstream: the App's latest release is still `v0.1.1` (read on 2026-11-09), and the pin here stays
  `cloud-crawler-core` 0.1.1. This repository's release pull request moves its own version to `0.3.1`
  (`pyproject.toml`, `__version__`, `uv.lock`) and folds the changelog. The release exists only to rebuild the lab
  image, so that its Debian security upgrade picks up the fixed `zlib` for CVE-2026-76844 and CVE-2026-85091
  ([HCW-HybridCloudWorks#1600](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1600)).

### 2026-11-05: release 0.3.0 of this edition is prepared (nothing new upstream)

- Nothing changed upstream: the App's latest release is still `v0.1.1`, and `core-update.yml` reports "already at
  v0.1.1". This repository's release pull request moves its own version to `0.3.0` (`pyproject.toml`, `__version__`,
  `uv.lock`), folds the changelog, and adds the release guard `scripts/check_release_version.py` so that the dry run
  of `publish-images.yml` refuses everything a tag would be refused for (`CHANGELOG.md`, `[0.3.0]`). The image that
  the tag `v0.3.0` publishes is the first with engine 0.1.1, so it is the first that reads Terraform; the lab host's
  digest bump and the website row's Terraform wording follow it ([issue
  29](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/29)).

### 2026-11-05: the HCW Main Admin App is also used by two App repositories (credential notes only)

- On 2026-11-04 the lockfile workflow upstream (`HCW-CloudCrawler_App`, this edition's App) and in `HCW-CloudAssessor_App` were changed to push Dependabot's regenerated
  lockfile exports with the HCW Main Admin GitHub App, the App this repository's `core-update.yml` uses ([HCW-CloudCrawler_App#71](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/71), [HCW-CloudAssessor_App#87](https://github.com/saulpatinojr/HCW-CloudAssessor_App/pull/87); owner decision on [HCW-CloudCrawler_App#70](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/70)). Once the owner installs it there, the App is on six repositories, not four.
- **Reaches this edition? Only the notes.** No engine, pin, workflow behaviour or test changes here. Those two
  repositories hold a separate private key as Dependabot secrets, so rotating this repository's key is unchanged. The
  `core-update.yml` comment and `VALIDATION.md` now say where the App is installed, and the accepted-risk note says a
  stolen key could reach those two repositories as well, whose `main` still needs an approved pull request.

### 2026-11-04, 21:30 UTC: `v0.1.1` is tagged and this pull request pins it

- The App tagged [`v0.1.1`](https://github.com/saulpatinojr/HCW-CloudCrawler_App/releases/tag/v0.1.1) on 2026-11-04 (tag run
  [41914618418](https://github.com/saulpatinojr/HCW-CloudCrawler_App/actions/runs/41914618418): build, attest and release
  green). The pin moved with `scripts/bump_core_pin.py bump --from v0.1.0 --tag v0.1.1`; `uv.lock` records the wheel's
  sha256 `45a5def595b2de85f0d07693bc4e8fcdd4c6afd65a052d4a5fa3288a66012edc`, the same value as a fresh download of the
  release asset, re-locked with CI's uv 0.11.32 on CPython 3.15.2; `bump_core_pin.py check-lock` against this branch's
  own previous lock reports "only cloud-crawler-core moved".

### 2026-11-04, later the same day: this repository is adapted to engine `0.1.1` (issue 29)

- Nothing new upstream since the entry below (the App's `main` is still `b8a238f`, `v0.1.1` still not tagged). This
  repository did the adaptation that entry describes, on the branch `fix/python-315-base`, so that the bump pull
  request for `v0.1.1` comes out green:
  - The four tests that failed with 0.1.1 are rewritten against real-shaped Terraform documents
    (`tests/terraform_documents.py`: a state with a zone-redundant storage account, a SQL database that is not, an
    unmapped resource group and a data source; a plan with an update, a create without an Azure id, an update whose
    `env` tag is only known after apply, and a delete). They assert what the engine now reads: rows, correlations by
    Azure id or Terraform address, the content-free summary, `unknown` with its reason where the document cannot
    answer, and that a resource a plan creates (no Azure id) lies outside a decision scoped to a subscription.
  - `evidence.py` describes a Terraform file as read, with a note per kind (a plan is "what Terraform would build")
    and the engine's `terraform` summary; `docs/api.md`, `README.md`, `samples/README.md`, `web/index.html` and
    `web/app.js` say the same.
  - The `MAX_TOKEN_STARTS` guard in `inputs.py` is removed (App ticket 53 is fixed in 0.1.1: `_TOKEN_IN_RUN` in the
    engine's `redaction.py`, checked in the App source at `b8a238f`), and the two tests that proved the refusal now
    prove the same hostile upload is accepted in linear time with no thread stalled.
- **Still waiting on the tag:** the pin line and `uv.lock` stay at `v0.1.0` (never pin a wheel built here). When the
  owner tags `v0.1.1`, `core-update.yml` opens the bump pull request; with this adaptation merged first, that bump
  should be `compatible`. Then a new add-on release, the lab host's digest bump, and the website row's `terraform`
  tag and "or your Terraform" summary restored together with the copy in `docs/website-integration/integration-guide.md`
  (issue 29's remaining boxes).

### 2026-11-04: the App prepared engine `0.1.1` (not tagged yet): it accepts Python 3.15 and reads Terraform, so taking it is an adaptation, not a pin swap

- The App's `main` is at commit `b8a238f` (pull request
  [67](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/67), merged 2026-11-04): version `0.1.1` in every
  place the release check reads, a dated `[0.1.1] - 2026-11-03` changelog section, and `requires-python =
  ">=3.14.6,<3.16"` in the engine and the App. The tag `v0.1.1` did not exist when this was written; pushing it is the
  owner's step. When it does, fill in here: release URL `https://github.com/saulpatinojr/HCW-CloudCrawler_App/releases/tag/v0.1.1`
  (to be confirmed), and the wheel's sha256 from the release notes (to be filled; see the next point).
- **The wheel was built here, in advance.** On 2026-11-04 the engine wheel was built from that commit exactly as the
  App's `publish-core.yml` builds it (Python 3.14, uv 0.11.32, `uv build --no-create-gitignore --package
  cloud-crawler-core`, in a throwaway container): `cloud_crawler_core-0.1.1-py3-none-any.whl`, sha256
  `14e0fa05cb6e451c4323f773b017820f38e6282576584e2225ed5ee46ce6eb3c`, 24 files, `Requires-Dist: pydantic<3,>=2.14`,
  `Requires-Python: <3.16,>=3.14.6` (the App's own `scripts/verify-core-wheel.py` accepted it). Hatchling builds are
  reproducible, so the release asset should carry the same digest; still, compare the asset's sha256 with the release
  notes and with `gh attestation verify` before `uv lock` records it, as the first adoption did. Do not pin a wheel
  built here: the pin is always the release asset (`bump_core_pin.py` builds the URL from the tag).
- **What was proven with that wheel (local, 2026-11-04, Docker Desktop `desktop-linux`):** with the pin pointed at the
  local wheel, `uv lock --no-build --upgrade-package cloud-crawler-core` (uv 0.11.32) recorded it, the image built on
  `python:3.15.2-slim-trixie`, and every check of `ci.yml`'s `image` job passed by hand: `import azure` fails, the
  container refuses an identity endpoint, uid 10001, the hardened start with the upload round trip (`smoke.py`), Python
  3.15.2 equals `BASE_PYTHON_VERSION`, licence label `MIT`. So the Python 3.15 block described in the entry below is
  lifted by this release: `pip install --require-hashes` accepts the wheel and
  `test_wheel_accepts_every_python_the_project_allows` passes.
- **What changed in the engine, and what it breaks here** (`git diff v0.1.0..main -- packages/cloud-crawler-core`,
  27 files, 5,016 lines added):
  1. **The engine reads Terraform state and plan** (App ticket
     [54](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/54), pull request
     [60](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/60)). `NORMALISED_KINDS` now holds `tf-state` and
     `tf-plan`; a document is bounded, parsed through a provider-type table (hashicorp/azurerm only), rows are made
     for the types the table knows, and the stored payload is the rows plus a content-free summary. A state or plan
     that is not real Terraform (the stubs these tests use, `{"version": 4, "resources": [{}]}`) is now refused with
     `invalid_request`, where 0.1.0 stored it unread. New field `NormalizedResource.notCarried` (identity, tags or
     zones the evidence cannot answer, for example a plan whose tags are only known after apply): a detector or scope
     that reads such a field answers `unknown` instead of "absent". In the drift engine, a plan row never replaces a
     row of another kind and never closes a contradiction. **Here, four tests fail with 0.1.1 for these reasons
     (run on 2026-11-04 on Python 3.15.2 in a container):**
     `tests/unit/test_evidence.py::test_terraform_state_and_plan_are_recorded_but_not_read_by_this_engine`,
     `tests/unit/test_upload_api.py::test_several_files_and_terraform_are_accepted_and_the_response_says_what_was_read`,
     `tests/unit/test_upload_api.py::test_a_claim_nothing_can_read_is_unknown_never_a_guess` and
     `tests/security/test_upload_hardening.py::test_claims_times_resources_is_capped_before_the_engine_evaluates_anything`
     (its comment "Terraform files read into no resources, so they never count against it" is no longer true). The
     words "this version of the engine does not read Terraform yet" in `src/cloud_crawler_lab/evidence.py`,
     `docs/api.md`, `README.md`, `web/index.html` and `web/app.js` become wrong at the same moment. That is
     [issue 29](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/29) here: the bump pull request that
     `core-update.yml` opens for `v0.1.1` will come out red and labelled `needs-adaptation`, and the adaptation (tests
     with real-shaped Terraform documents, the route's note, the pane wording, then the website row) is done on it or
     on a branch of its own before it merges. Everything else in the suite passed with the new engine (587 passed;
     the 57 remaining failures in that run came from the temporary local-wheel pin, which is not the GitHub URL shape
     that `tests/unit/test_bump_core_pin.py` and six tests in `tests/security/test_engine_adoption.py` expect, and
     disappear with the real pin).
  2. **The secret-shape pattern is linear and the glued-token regression is fixed** (App ticket
     [53](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/53), pull requests
     [59](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/59) and
     [61](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/61)). Once 0.1.1 is pinned, the `MAX_TOKEN_STARTS`
     guard in `src/cloud_crawler_lab/inputs.py` (and its tests) can go, as the table of open decisions below said.
  3. **Dependencies and the static metadata are unchanged:** the wheel still requires only `pydantic>=2.14,<3`, so the
     `CORE_METADATA` entry needs only its version line moved, which `bump_core_pin.py` does.
- **App-only, nothing reaches here:** the appliance now refuses to start without sign-in on a non-loopback address,
  the optional app-role check, the real-tenant sign-in record and the new guide pages. This repository runs its own
  server, never the appliance's.

### 2026-11-03: this repository moved to Python 3.15; the engine 0.1.0 does not accept it yet

- Nothing changed upstream. This repository followed the website's lab base to `python:3.15.2-slim-trixie`
  ([saulpatinojr/HCW-HybridCloudWorks#1386](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1386)) and
  now requires Python `>=3.15.2,<3.16`.
- What it means for the engine: the pinned release, `cloud-crawler-core` 0.1.0, says `Requires-Python: <3.15,>=3.14.6`
  (read from the wheel's `METADATA`), and `packages/cloud-crawler-core/pyproject.toml` on the App's `main` says the
  same. `pip` refuses a wheel whose range excludes the running Python, so the image build stops at its `pip install`
  step with `Package 'cloud-crawler-core' requires a different Python: 3.15.2 not in '<3.15,>=3.14.6'`, and
  `test_wheel_accepts_every_python_the_project_allows` fails for the same reason. The next App release needs
  `requires-python` to cover 3.15; `core-update.yml` then opens the bump pull request as usual, and both go green with
  it. Do not work around this with `--ignore-requires-python`: the refusal is the engine's own statement about what it
  was tested on.

### 2026-10-31: `core-update.yml` split into two jobs (this repository's change, not the App's)

- Nothing changed upstream. This repository changed how it adopts the next upstream release: the job that runs the new
  engine's code (the compatibility check) no longer holds the GitHub App key. The second job checks the first job's
  `pyproject.toml` and `uv.lock` against ones it made itself, without running any engine code, and only then opens the
  pull request. The same split was merged in the Cloud Assessor and Network Eyes add-ons on 2026-10-31.
- What it means for the next release: the bump pull request looks the same (it changes `pyproject.toml` and `uv.lock`
  only, labelled `compatible` or `needs-adaptation`). If the run goes red in the `pull-request` job with "the bump
  artifact is refused", the two jobs disagreed; read that job's log before anything else, and do not re-run it
  hoping for green. The pin and the `CORE_METADATA` line are now moved by `scripts/bump_core_pin.py` (an exact
  replacement) instead of `sed`, so the two lines must keep exactly the shape shown in "First adoption", item 2, and the
  metadata line `version = "<version>"  # CORE_METADATA` (two spaces before the `#`).
- Not yet proven: the two-job layout has not run on GitHub, because no release newer than `v0.1.0` exists. Keep the
  repository variable `CORE_AUTOMERGE` unset (or `false`) until it has opened one bump pull request that a person has
  looked at.

### 2026-10-26: the App's first release, `v0.1.0`, adopted here

- The App tagged `v0.1.0`: the engine `cloud-crawler-core` 0.1.0 (wheel, sdist, CycloneDX bill of materials, build
  provenance), the App edition 0.1.0 and its optional Microsoft Entra sign-in (off by default, ADR 0004). The engine
  itself is the same code that was prepared on 2026-10-21.
- Reaches this repository? **Yes, adopted.** `pyproject.toml` pins the wheel by URL, `uv.lock` records its sha256, and the
  redaction module is now a thin layer over the engine's. See "First adoption" for what was done and what was not.

### 2026-10-24: Microsoft Entra sign-in in the App host (App pull request 34, merged; ADR 0004, App ticket 8)

- The App's server can now require a Microsoft Entra access token on `/api` and `/mcp` (everything except `GET /api/health`).
  It is **off by default** (`CC_AUTH_MODE=off`), so nothing changes until the App is configured. The tools meant for a
  person (`adr_accept`, `review_decide`, `collection_run_azure`) take the actor from the token instead of from what the
  caller types, and their `actorId` argument became **optional** in the App's tool schemas.
- The engine (`cloud-crawler-core`) is unchanged: no new dependency, model, detector or evidence kind, so the next
  `core-update` brings nothing from this.
- Reaches this repository? **No code, no wheel, no action.** This repository keeps its own rules: no Azure credential, no
  validation of Entra tokens, human verification on uploads, `callsAzure: false` on every tool. If this repository's
  security suite ever compares the App's tool list with its own, `actorId` moving from required to optional is the only
  schema difference.

### 2026-10-24: App tests and coverage (App pull request 33, merged)

- The App's secret-scan test now asks git which files exist (`git ls-files --cached --others --exclude-standard`) instead
  of walking the folder, and the App's coverage figure now counts source files only (the CI gate went from 85 to 96
  percent). A new test runs the App's `__main__` and the Azure MCP host with a stand-in client.
- Reaches this repository? **No.** `tests/security/test_no_secrets.py` here already lists files with git, and this
  repository's own coverage gate is separate. Action: none.

### 2026-10-24: documents and rules (App pull request 24, merged)

- **Is there a user interface in the App?** No, by design. The App is an API plus an MCP server. The screens are in the
  website (sign-in, tenant and subscription pickers, chat, evidence and drift views, approvals) and in this
  repository's pane (`web/`). The App marks a sign-in and chat of its own as optional, for an "enterprise package",
  and has built neither. Source: the website proposal *Azure Architecture MCP Appliance on Azure MCP Server 3.0*,
  sections 7, 9 and 17.
- The App README now says so, documents its branch and tag protection, and its release steps match its changelog.
- Reaches this repository? **No code.** Action: none.

### 2026-10-24: the GUID-scan test (App pull requests 22 and 23, merged)

- The App's test that looks for real-looking identifiers read compiled Python caches, which embed the checkout path;
  a checkout whose path contained a GUID failed with dozens of false hits. It now skips caches (and a second test
  proves a `.pyc` or `.pyo` outside `__pycache__` is also skipped), and a real-looking GUID in source is still caught.
- Reaches this repository? **No, and no change is needed.** `tests/security/test_no_secrets.py` here lists files with
  `git ls-files --cached --others --exclude-standard`, and `.gitignore` ignores `__pycache__/`, so bytecode is never
  read. If you ever copy the App's scan, copy the fixed one.

### 2026-10-24: release pipeline hardened (App pull request 21, merged)

- `publish-core.yml` no longer overwrites published files: attaching an asset whose name already exists **fails**
  (delete the asset by hand to retry). It now also writes a CycloneDX software bill of materials of the engine's locked
  runtime dependencies and attests it, and attests the wheel's build provenance (`actions/attest` and
  `actions/attest-build-provenance`, both v4.2.2, pinned by commit). `codeql.yml` and `dependency-review.yml` use the
  same runner label as every other workflow.
- Reaches this repository? **Yes, at the first release.** A release will carry three files, not two:
  `cloud_crawler_core-<version>-py3-none-any.whl`, `cloud_crawler_core-<version>.tar.gz` and
  `cloud-crawler-core.cdx.json`. `core-update.yml` here reads only the latest release's tag name and builds the wheel
  URL from it, so the extra file does not matter.
- **Not yet proven:** the release path has never run. Treat the first release as the test (App ticket
  [16](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/16)).

### 2026-10-24: repository rules switched on (App pull request 19, merged)

- The App has two rulesets: `main` takes changes only through a pull request with the checks `lint`, `test`,
  `contract`, `pip-audit`, `secret-scan` and `image` passing, and `v*` tags **cannot be moved or deleted** once pushed.
  They were applied by the App's manual `repository-admin` workflow. It needs no approving review (count 0).
- Reaches this repository? **Yes, indirectly.** If a wrong tag is pushed, the fix is a new version number, never
  re-tagging, so `core-update.yml` here should be ready to move from one tag to a later one. It compares tag strings
  and handles that.

### 2026-10-24: working rules (App `CLAUDE.md`, pull requests 6, 18 and 20)

- Owner communication rules (plain language, numbered steps, answerable questions, exact values with descriptions for
  form fields, secrets never in chat, pull requests or documents) and a rule to keep this file current.
- Reaches this repository? **Process only.** This repository's `CLAUDE.md` now carries the same communication rules.

### 2026-10-21: first implementation slice and release preparation (App pull requests 2 and 5, merged)

- The engine `cloud-crawler-core` 0.1.0: evidence, provenance, collection-run, decision, claim, drift-finding,
  contradiction and review models; canonical hashing; redaction; the Azure Resource Graph export normaliser; ten
  detectors (`zone-redundancy`, `public-access-disabled`, `private-endpoint-present`, `managed-identity`,
  `tag-required`, `sku-allowed`, `region-allowed` and the observation detectors `advisor-findings`,
  `retirement-exposure`, `policy-assignment-present`); the drift engine; the in-memory ledger; the report bundle.
- **What the wheel does not contain:** the MCP server, the HTTP API, the Azure MCP host and every tool that calls
  Azure. They live in the App's `src/cloud_crawler_appliance` and never enter the engine (App ADR 0002, item 4), so
  this repository writes its own MCP server and API on top of the engine.
- The tool catalogue this repository's MCP server should match (App README): `adr_create`, `adr_get`, `adr_list`,
  `evidence_ingest`, `evidence_list`, `evidence_get`, `drift_evaluate`, `drift_list`, `contradiction_list`,
  `review_list`, `review_get` and `review_propose` for the model; the human-only `adr_accept` and `review_decide`.
  Every tool declares `meta.caller` and `meta.callsAzure`. The App's `collection_run_azure` (the only tool with
  `callsAzure: true`) is **App only** and must never appear here; this repository's security suite fails if any
  tool says `true`.
- Reaches this repository? **Yes, at adoption.** Action: see "First adoption".

## First adoption (done 2026-10-26, engine `v0.1.0`)

`core-update.yml` could not do the first step; it needs an existing `CORE_REF` line. It was done by hand, once. What was
done, and where it differed from the plan this file used to carry:

1. Confirmed the release exists and lists the three files. Downloaded them into a scratch folder, hashed them, and
   checked the wheel's build provenance with `gh attestation verify` (the bill of materials is attested against the wheel).
2. In `pyproject.toml`, added to `dependencies`, on one line (`scripts/bump_core_pin.py`, which moves it, expects exactly this shape; until 2026-10-31 the workflow used `sed`):
   `"cloud-crawler-core @ https://github.com/saulpatinojr/HCW-CloudCrawler_App/releases/download/v0.1.0/cloud_crawler_core-0.1.0-py3-none-any.whl",  # CORE_REF v0.1.0`
   **One more line was needed that the plan did not know about:** `[tool.hatch.metadata] allow-direct-references = true`.
   Without it the build tool (hatchling) refuses a dependency that is a URL, and `uv sync` fails. It only matters for
   building this project's own wheel, which is never published (the image copies the source tree).
3. Ran `uv lock` (CI's uv, 0.11.32). It recorded the wheel's sha256 in `uv.lock`; the image build's
   `pip install --require-hashes` verifies it, and a local image build proved that.
4. **Did not delete `security/redaction.py`.** The plan said to delete it and import the engine's module, on the belief
   that the two files were identical. They were not (see the table above), and using the engine's guard alone would
   have made the lab refuse to log `turnstile_disabled` at startup. The file now re-exports the engine's `scrub`,
   `VisitorDataError` and guard, and adds the ten lab-only words. If the App ever adds those words to the engine, remove
   them from `LAB_ONLY_WORDS` (a test fails while a word is in both lists).
5. **Not done at adoption, on purpose: the upload route, the MCP server and the trusted-caller session API.** `edition.py`'s
   `CAPABILITIES` stayed `("health", "pane")` because it must only list what exists. This is feature work, not adoption,
   and it decides whether the website can honestly show the tool as available.
   **Update, 2026-10-26: the upload route is built** ([issue 16](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/16),
   [ADR 0004](https://docs.hybridcloudworks.com/addons/cloud-crawler/decisions/0004-the-upload-route/), [the HTTP API](https://docs.hybridcloudworks.com/addons/cloud-crawler/api/)); it is the content of release `0.2.0`, and
   `CAPABILITIES` now lists it. It calls the engine's `ingest` and `evaluate_decision` and `bundle` as published, and builds
   the decision record the way the App's `adr_create` tool does (the engine does not contain that step: it lives in the
   App's `mcp_server.py`, so the lab keeps its own copy with limits, and the App's golden verdicts hold it to the same
   answers). Still not done: the MCP server surface and the trusted-caller session API (later releases).
6. Ran `uv sync --all-packages`, `uv run ruff check . && uv run ruff format --check .` and
   `uv run pytest -q --cov=src --cov-fail-under=85` (70 passed, 95 percent), and built the image locally.
7. Updated `CHANGELOG.md`, `VALIDATION.md` and the "Current upstream state" table here.

**Missed at adoption, added 2026-10-27 ([issue 33](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/33)): the
engine's metadata.** Pinning the wheel (the Python package file) by address made Dependabot's Python job fail for every
package, because uv asked that address for the wheel's metadata each time it rebuilt the lock. `pyproject.toml` now
carries a `[[tool.uv.dependency-metadata]]` entry for the engine (its version line ends in `# CORE_METADATA`),
`core-update.yml` moves that version with the pin, and a test compares the entry's dependency list with the installed
wheel. So an engine release that changes the engine's dependencies turns the bump pull request red until the list is
updated by hand. Runbook: "Keeping Dependabot's Python updates working" in the operations runbook,
https://docs.hybridcloudworks.com/addons/cloud-crawler/runbook/.

## Upstream decisions you can cite (not copied here)

The App's decision records are on the HCW documentation site, in its
[decision log](https://docs.hybridcloudworks.com/apps/cloud-crawler/decision-log/) (eight so far, 0001 to 0008). The three
that bind this repository most directly are [0001](https://docs.hybridcloudworks.com/apps/cloud-crawler/decisions/0001-pin-azure-mcp-server-3-0-0/)
(Azure MCP Server pinned to 3.0.0), [0002](https://docs.hybridcloudworks.com/apps/cloud-crawler/decisions/0002-engine-moves-downstream-unchanged/)
(the engine moves downstream unchanged) and [0003](https://docs.hybridcloudworks.com/apps/cloud-crawler/decisions/0003-the-addon-never-calls-azure/)
(only the App and the website call Azure MCP); [0008](https://docs.hybridcloudworks.com/apps/cloud-crawler/decisions/0008-hosted-run-on-container-apps-with-azure-mcp-over-http/)
(the App's hosted run) changes nothing here. This repository's own decisions are on the same site, in the
[Cloud Crawler AddOn decision log](https://docs.hybridcloudworks.com/addons/cloud-crawler/decision-log/) (0001 to 0004).

## Open upstream decisions that affect this repository

| App ticket | What it is | Why it matters here |
| --- | --- | --- |
| [7](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/7): tag and release `v0.1.0` | Done 2026-10-26 | The engine is adopted here (see "First adoption"). |
| [8](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/8): no sign-in on the App's `/api` and `/mcp` | The "human only" gate is a non-empty `actorId` today; an authentication model needs an owner decision | The caller classes and identity model it picks may change the tool contract this repository must match. Here, identity stays the website's job (asserted claims only); watch for a contract change. |
| [9](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/9): protect `main` and tags | Partly done: pull request plus six checks, `v*` tags locked, but no approving review is required and `CODEOWNERS` still has placeholders | None directly. |
| [13](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/13): GUID-scan false alarm | Fixed for bytecode; "scan only tracked files" is not done in the App | This repository already scans only files git lists. |
| [54](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/54): Terraform state and plan readers | **Released upstream** in `v0.1.1` on 2026-11-04 (pull request 60) and pinned here since pull request 51; the engine reads `tf-state` and `tf-plan` | The website row will promise Terraform again. This edition is adapted to 0.1.1 ([issue 29](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/29); entries of 2026-11-04 below), release 0.3.0 carries it (entry of 2026-11-05), and the row's Terraform wording is restored once the lab host runs the `v0.3.0` image. |
| [53](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/53): the secret-shape pattern is quadratic on repeated `eyJ` | **Fixed upstream** (pull requests 59 and 61, in engine 0.1.1, released 2026-11-04 and pinned here). In the earlier 0.1.0 a 64 KB string of `eyJ` repeats held the process for 1 to 3 s | The `MAX_TOKEN_STARTS` guard in `inputs.py` is removed (pull request 51); `tests/security/test_upload_abuse.py` proves the hostile string is accepted in linear time. |
| [16](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/16): release hygiene | Proven by the `v0.1.0` release: the three files are there and the wheel's provenance verifies | The first adoption used those files. |
