# Changelog

All notable changes to this repository are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html) where it versions
anything.

Add an entry under **Unreleased** in the same pull request as the change.
Several open pull requests collide on this section, so when two are open at
once, merge one before rebasing the next.

## [Unreleased]

### Security

- One more flaw in SQLite's full-text search, CVE-2026-159452, is reviewed and accepted until 2027-01-15 in
  `.trivyignore.yaml`, like the two of 2026-12-27. SQLite comes with the base image, has no fixed Debian 13 package, and
  is not used by the lab: no installed file of the application names it, and importing every module does not load it.

### Fixed

- **A security advisory was named by the wrong number.** The image scan needs Trivy 0.72.0 or later because older
  versions have a flaw in how they install plugins. The notes, a workflow comment and a test message called it
  GHSA-69fq-xp46-6x23, which is another event: the malicious Trivy releases of March 2026. The right number is
  GHSA-8rc5-4fr6-64pw. The version used, 0.76.1, was right and has not changed.

## [0.5.1] - 2026-12-31

Fixes to how the lab handles its visitors' requests, and to how this repository builds and releases. The engine moves from
`cloud-crawler-core` 0.4.1 to 0.5.0, which changes only its version number, so no verdict changes. Publishing the image is the tag `v0.5.1`, which is not part of the pull request that prepares this version.

### Security

- **A new engine release is taken only when GitHub's signed record says the App built it.** `core-update.yml` pins
  each release by hash, but a hash only proves that the file has not changed since the pin was written; it does not
  say who made the file. The App attaches build provenance to its releases: a signed record of which repository,
  workflow and tag built them. Nothing here read it. Now `scripts/verify-engine-provenance.sh` downloads the release's
  wheel and that record, checks the hash against `uv.lock`, and has `gh attestation verify` check that the App's own
  `publish-core.yml` built it for that tag. It runs before any of the new engine's code runs, and again before the
  pull request is opened. If the record is missing, wrong or cannot be read, the run stops and nothing is adopted. It
  uses no token and needs no new permission. A release older than `v0.2.0` has no such record, so `core-update.yml`
  can no longer be told to go back to one. Ordinary CI runs and image builds are unchanged and make no extra download.

### Added

- **One contract test, the same in every add-on.** The four add-ons follow one integration standard, and nothing checked
  that they still do. `tests/contract/addon-contract.json` now lists 22 of its rules (the health answer, the headers,
  the error shape, the limits, human verification, owner tokens, expiry, the log), and `tests/contract/test_addon_contract.py`
  tests each one against the running app, offline, in the `test` job. A failure starts with the rule that is broken.
  Both files are shared with the other add-ons: `tests/contract/addon-contract.sha256` holds their fingerprints, and a
  change made here alone fails with the steps to follow.

### Fixed

- **An unexpected error no longer writes its text to the log, and its answer has the standard headers.** The handler for
  errors nobody planned for ran outside the part that adds the headers. Its 500 answer had none of them, and the server
  then wrote the error's full text and traceback to the container log, where it could quote an upload. The error is now
  caught inside that part. The answer is the same `internal_error`, and the log gets the error's class name only.
- **An IPv6 visitor's network is no longer sent as an address.** For an IPv6 client the lab counts requests by its /64
  network, and that text was also sent to the human-verification service as the visitor's address, which it is not. The
  field is optional, so it is now left out for those visitors.
- **A release that is already published is not published again.** `publish-images.yml` builds the lab image on a
  version tag and pushes it to Docker Hub. Two things could have published a version a second time. Pressing
  **Re-run jobs** on an old release run keeps the tag, so the run would have built a new image (every build applies
  Debian's security updates, so it is never the same image twice) and moved the version tag to it. And the **Run
  workflow** box lets a person pick a tag, and such a run was treated as a release, because only the ref was
  checked and not what started the run. Now the workflow asks first, in a step named "This version is not already
  published": `scripts/refuse-published-tag.sh` asks Docker Hub, without signing in, whether `img-cc-lab-addon:vX.Y.Z`
  exists, and stops the run when the answer is yes or when it cannot get an answer. It is the script
  HCW-CloudAssessor_App uses, with only the image name in its header changed. The dry run asks the same question
  about the version it rehearses. A run started by hand is only allowed on `main` (a first step refuses any other
  ref), and every step that can reach Docker Hub now needs the event to be a tag push, not only the ref to be a tag.
  The image is pushed without a tag and gets its `vX.Y.Z` tag last, after the attestation, so a run that stops
  half-way leaves no version tag and can be re-run. The workflow now starts only for a tag of the form `vX.Y.Z`
  (`v[0-9]+.[0-9]+.[0-9]+`), not for any tag that begins with `v`; the release guard already refused every other
  shape. The check covers versions released from this change onward: a re-run uses the workflow as it was when its
  run started, so these release runs must not be re-run while GitHub still offers it (30 days after a run
  started): [v0.3.3](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/47458545948) (until 4 January 2027), [v0.3.4](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/49744801121) (until 15 January 2027), [v0.4.0](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/52077867268) (until 26 January 2027), [v0.5.0](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/52446622318) (until 28 January 2027).
  No job is renamed, so the required checks are the same. What to do on a re-run and after a release that stopped
  half-way is in [README.md](README.md), "If a release stops half-way". `tests/unit/test_refuse_published.py`
  holds the script and the order of the steps. No behavior changes for visitors.
- **The weekly register reminder no longer skips itself when GitHub's answer is not a number.** Before it opens the
  reminder issue, `register-expiry.yml` counts the issues already open with the `image-scan-register` label. Any answer
  other than `0` was read as "an issue is already open", so an empty answer ended the run green with no reminder
  opened. The count must now be a number, and anything else fails the run, which is what the other HCW repositories'
  copies of this job already did. A test runs the step with an empty answer. No behavior changes for visitors.

### Changed

- **Every workflow has a concurrency group and every job a time limit.** A concurrency group is GitHub's rule that
  runs sharing a name go one at a time. A newer push to a pull request now cancels the run on its older commit, which
  nobody needs. A push to `main` is never cancelled: its group is named after the commit, so every merged commit keeps
  a run of its own. A publish is never cancelled and each tag has a group of its own. `core-update` and the `@claude`
  job wait for a run in progress and never cancel it; `@claude` requests on different tickets do not wait for each
  other. If three `@claude` requests land on one ticket while the first is still running, the second is dropped and
  shows as cancelled, because GitHub keeps only one waiting run in a group. Each job that had no `timeout-minutes` has
  one now: about three times its longest successful run of the last 30, and never under 5 minutes (30 for the publish,
  so that a slow run is not cut between the push and the attestation step that follows it; 10 for the `core-update`
  job that runs the lint and the tests when it finds a release), so a stuck job stops then and not after GitHub's
  default of six hours. The names of the required checks are unchanged. `codeql.yml` already had a group, which
  cancelled the scan of a merged commit when the next merge landed; it now follows the same rule as `ci.yml`. Tests
  hold both rules. No behavior changes. - **The Qlty scan no longer reports `assert` lines in tests.** pytest tests
  are written with `assert`, and Qlty listed each new one as a blocking issue (bandit rule B101). Only that rule is
  ignored, and only under `tests/`; a test keeps it that narrow. No behavior changes.
- **The `@claude` job sets up Python 3.15 and uv, like `ci.yml`.** It used the GitHub runner's own Python 3.14, and the
  runner has no uv. A test keeps the job on the versions `ci.yml` uses. No behavior changes.
- **The `@claude` job writes no credit line and commits under the owner's name.** The owner is the only author of this
  repository. The job now tells Claude never to add a `Co-authored-by`, `Generated with`, `Generated by` or
  `Claude-Session` line, to push its branch and leave the pull request to a session, and it saves commits under the
  owner's GitHub name, not `claude[bot]`. These are the same three settings the website repository's `claude.yml` has
  had since 2026-12-28; this copy lacked them. No behavior changes for visitors.
- **The logo file no longer carries an embedded file-credential record.** `web/logo.svg` held a C2PA record that the
  tool that saved it had added. Only that metadata is gone: the drawing is the same, and the file goes from 8.3 KB to
  0.6 KB. No behavior changes.
- **The README pictures have the new HCW app look.** The banner (`.github/assets/banner.svg`) is redrawn in Cloud
  Crawler's own green, with the Raincloud logo and the Figtree lettering, and it follows the reader's light or dark
  setting. The sample-result picture shows today's pane with the same built-in sample and the same numbers as before.
  The banner's description and the badge colors follow. No behavior changes.

## [0.5.0] - 2026-12-28

The pane gets the look that the Hybrid Cloud Works website and every HCW app now share: the Raincloud logo, Cloud Crawler's own
green and the Figtree font. The engine moves to `cloud-crawler-core` 0.4.1, and no verdict changes. Publishing the image is the
tag `v0.5.0`, which is the owner's call and is not part of this change.

### Changed

- **The pane has the new HCW app look.** Cloud Crawler's own color (green), the Raincloud logo, the Figtree font and a row of
  places that stays in view: Evidence and Decision, then Result, Findings, Review notes and Report once there is one.
  `web/theme.css`, `web/styles.css` and `web/places.js` are the shared design files that every HCW app holds, so they are
  the same in the other AddOns. Each severity has a shape of its own before the word. What the pane does, its words, its
  addresses and what it says to the website are unchanged.

- The engine moves from `cloud-crawler-core` 0.4.0 to 0.4.1. It guards `findings.csv` itself against text that a
  spreadsheet would run as a formula after a semicolon or a line break, which this edition already did, and now also
  after a tab. No verdict changes.

- The lab's libraries move to `fastapi` 0.168.4, `filelock` 4.7.0 and `pygments` 2.21.1.

### Security

- Two new flaws in SQLite's full-text search, CVE-2026-154739 and CVE-2026-154740, are reviewed and accepted until
  2027-01-15 in `.trivyignore.yaml`. SQLite comes with the base image, has no fixed Debian package yet, and is not used by
  the lab; a test fails if the lab's own source starts to use it.

## [0.4.0] - 2026-12-27

The first release since `v0.3.0` that changes what a visitor gets. The findings can be downloaded as a spreadsheet file, a
decision can use five more rules, and the engine moves from `cloud-crawler-core` 0.1.1, which the published `v0.3.4`
image carries, to 0.4.0, so the same upload can get a different answer (see "Changed"). The image is built on a newer
build of its base. Publishing the image is the tag `v0.4.0`, which is the owner's call and is not part of this change.

### Security

- **`starlette` moves from 1.10.0 to 1.11.2** (reported by a third-party dependency scanner on 2026-12-21). 1.11.2
  stops a route pattern with two parameters in one path segment from backtracking, a denial-of-service fix, and 1.11.1
  anchors route patterns to the true end of the path. No route here uses two parameters in one segment, so no route
  changes behaviour. `uv.lock` was regenerated with `uv lock --upgrade-package starlette` using the pinned uv 0.13.8.
  The same scanner's low-severity "timing attack" note on `turnstile_required` in `config.py` was a false alarm (it
  compared the secret with an empty string, which tells an attacker nothing); the line now reads
  `bool(self.turnstile_secret)`, which means the same and no longer trips the scanner.

### Changed

- **The engine moves to `cloud-crawler-core` 0.4.0** (the App's release
  [v0.4.0](https://github.com/saulpatinojr/HCW-CloudCrawler_App/releases/tag/v0.4.0), pull request
  [164](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/pull/164)), from 0.2.0 on `main` and 0.1.1 in the
  published image; 0.2.0 changed no engine code. The same upload can now get a different
  answer: a rule over a Resource Graph export that Azure cut short says `unknown` for the part that is missing; a
  subscription the decision names and no file describes gives an `unknown`; and name filters ignore letter case.
  [`UPSTREAM.md`](UPSTREAM.md) lists every change.
- **The base image is a newer build of `python:3.15.3-slim-trixie`** (`sha256:0f67aa500f18…`, pull request
  [159](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/pull/159), which followed the website's pin), in place of `sha256:b70a7fb3e60c…`.
- **Packages in the image:** fastapi 0.167.0 to 0.168.3, uvicorn 0.56.0 to 0.58.0 and opentelemetry-api 1.46.1 to 1.46.2,
  besides starlette above. For development only: ruff 0.17.7 to 0.17.8, filelock, markdown-it-py, platformdirs,
  pyparsing and urllib3.

### Added

- **The findings as a spreadsheet file.** A result carries a fourth report file, `findings.csv`, with one row per listed
  finding; the pane has a button for it, **Download findings (spreadsheet, CSV)**. Two things are done so that it opens
  well in a spreadsheet program: the file starts with the UTF-8 mark, without which Excel garbles accented letters, and
  a name that would start a formula gets an apostrophe in front. The engine guards the start of each cell; this edition also
  guards what follows a semicolon or a line break, because a computer whose list separator is a semicolon starts a new
  cell there.
- **Five more rules a decision can use:** `https-only`, `tls-minimum`, `customer-managed-key`, `type-allowed` and
  `name-pattern`. `name-pattern` needs a list of patterns, which the upload used to refuse for every parameter; it is now
  accepted for that rule only, up to 10 patterns with at most 8 `*` each, the limits name filters already have.
- **A list of accepted image risks, and a second scan that reads it.** The image scan in `publish-images.yml` only
  ever looked at problems that already have a fix, so the Debian base image's unfixed HIGH and CRITICAL problems were
  never shown anywhere. The scan now runs twice with the same pinned scanner. The first pass is unchanged: a fixable
  HIGH or CRITICAL problem still fails the run. The second pass also looks at the unfixed ones and compares them with a
  new file, `.trivyignore.yaml` (the accepted-risk register: each entry gives the problem's id, a reason someone else
  can check, the owner and a date by which it must be looked at again, at most 180 days ahead). Anything not in the
  file shows up as a warning and as a row in the run's summary. The second pass does not fail the run; if it breaks,
  the report shows a warning (it reuses the scanner and the vulnerability database the first pass just fetched, and a
  report it cannot read, or cannot write to the summary, becomes a warning rather than "nothing to decide"). The file
  starts with the 14 problems the image has today, each reason re-checked against this image rather than copied. The
  first pass does not read the file, so nothing in it can hide a problem that has a fix.
  `tests/security/test_image_scan_register.py` checks the file's rules and both passes;
  `scripts/image_scan_register.py` writes the warnings and the table.
- **A weekly reminder before an accepted image risk runs out.** Each entry in `.trivyignore.yaml` (the accepted-risk
  register for the image scan) has a review date, `expired_at`. On that date the scanner stops hiding the problem and
  the register test fails on every pull request, and nothing used to warn anyone beforehand. The new workflow
  `.github/workflows/register-expiry.yml` reads the register every Monday at 03:41 UTC (and on a manual run). When an
  entry's date is 14 days away or less, or already past, it opens one issue labelled `image-scan-register` that lists
  the entries and says what to do (scan again; delete the entry if a fix exists, otherwise re-check the reason and move
  the date at most 180 days, in a reviewed pull request, which also closes the issue). While that issue is open it never
  opens a second. A register
  it cannot read (missing, empty, or an entry without a proper date) turns the run red instead of passing quietly. It
  uses only the built-in `GITHUB_TOKEN`, with read access to the code and write access to issues; no stored
  credential. The four SQLite entries expire on 2027-01-15, so the first issue is due on Monday 2027-01-04.
  GitHub switches off scheduled workflows in a public repository after 60 days without activity; the register test
  failing on pull requests once a date passes stays as the second safety net.
  `tests/security/test_register_expiry_workflow.py` checks the workflow's settings and runs its script against
  stand-in `gh`, `date` and `yq` programs.
- **The documents the three sibling add-ons already had.** `AGENTS.md` (where a coding agent starts),
  `docs/README.md` (an index of every document), `docs/demo/user-guide.md` (for a visitor: what to upload, how to
  read the four verdicts, how to take the report away and delete the result), `docs/demo/output-bundle.md` (the three
  report files, `NOT-AN-AUDIT.md` among them), `docs/deployment/lab-host.md` (the website's row, the environment,
  update and rollback), `docs/deployment/appliance.md` (a pointer upstream, and why this image refuses to start where
  an Azure identity is on offer) and `docs/security/threat-model.md`. Each statement was checked against this
  repository's code, not copied from a sibling. Two sibling files were left out on purpose: a root `SECURITY.md`,
  because this repository already has `.github/SECURITY.md`, and `repository.manifest.json`, because nothing here
  reads one (the release guard reads `pyproject.toml`, `__version__`, `uv.lock` and `CHANGELOG.md`). Nothing in the
  application, the pane or the image changed.
- **A picture of the tool in the README.** `README.md` now shows the pane after a run on the built-in fictional sample
  (`docs/assets/cloud-crawler-sample-result.png`), with links to the user guide and to the page about the three report
  files. The picture shows counts, claims and the sample file's name; nothing in it is real.

### Fixed

- **The locale check also looks for CP1258 in the language settings.** The image checks in `ci.yml` and
  `publish-images.yml` already refused a compiled CP1258 locale, but the part that reads `LANG`, `LC_ALL` and
  `LC_CTYPE` only looked for yi_US and CP1255. It now names CP1258 too, and
  `tests/security/test_publish_images_release_guard.py` requires it in both workflows.
- **The "not an audit" line no longer speaks of a bundle.** The line at the top of every result read "Not an audit.
  See NOT-AN-AUDIT.md in this bundle for what the verdicts do and do not mean." This tool has no bundle to download:
  a result carries separate report files, `NOT-AN-AUDIT.md` among them, each fetched by
  name, and the pane shows the text of `NOT-AN-AUDIT.md` under **What "not an audit" means**. The line now reads "Not
  an audit. NOT-AN-AUDIT.md, one of the four report files, says what the verdicts do and do not mean." It is one
  constant (`NOT_AN_AUDIT_LINE` in `src/cloud_crawler_lab/analysis.py`), so the same words change in the four places
  that carry it: the pane's banner, the `notice` of the upload answer and `notAnAudit.line` of the full result, the last
  line of `report.md`, and `lab.notAnAudit` in `report.json`. The note is as strong as before and is still in every
  result; no test needed changing, because none held the old phrase. The text of `NOT-AN-AUDIT.md` itself comes from
  the engine and still begins "This bundle is produced by"; that is changed upstream, not here. The live tool
  shows the new line once the website runs the image of this release.
- **`docs/website-integration/integration-guide.md` says which image the website pins today.** "Where it stands" was
  dated 2026-11-05 and said the website's lab-host row pinned `v0.3.0`. Read again on 2026-12-17, the row pins
  `v0.3.4`; the paragraph and the Image row of the Identity table now say so, with the earlier pins and their dates
  kept as history. The paragraph no longer says the website is deployed by hand, and it says plainly that the lab
  host's later playbook runs are not recorded in this repository.
- **`VALIDATION.md`, "Limitations recorded".** The line about Terraform reading still described the `v0.3.0` image and
  the website's restored row as things to come. `v0.3.0` was published on 2026-11-05 and pinned that day; the line is
  now in the past tense.
- **`README.md`, "Getting started".** The test line was `uv run pytest -q --cov=src`; it now carries
  `--cov-fail-under=85`, as `CLAUDE.md` and CI's test job do.

- **`README.md` says which version is live.** The "Status" section still read as if `v0.3.4` were about to be tagged
  and as if the website pinned `v0.3.0`. It now says that the current version is 0.3.4, that the tag `v0.3.4` was
  published on 2026-12-16, and that the website's lab-host row pins that image; the dated history of the earlier
  versions stays, in the past tense.
- **`VALIDATION.md`, "Limitations recorded".** The line about `core-update.yml` said the engine pin was `v0.1.0` and
  that no newer release existed. The pin is `v0.1.1`, the App's latest release, and it was moved by hand (pull request
  51), so the workflow's own bump path has still never opened a real pull request; the line now says so.

### Changed

- **`INTEGRATION.md`'s copy of the website catalogue row now links the documentation site.** Its `docsUrl` was this repository's README; it is now https://docs.hybridcloudworks.com/addons/cloud-crawler/, matching the website's row after website pull request [2261](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/2261). No behaviour changes.

- **The engine is the App's `v0.2.0` release** (`core-update` pull request 138, recorded here after the fact). The
  pin in `pyproject.toml` and the hash in `uv.lock` moved from `v0.1.1`; `UPSTREAM.md` has what the release changed.

- **The README opens with a banner and a visual overview.** A new SVG banner, `.github/assets/banner.svg` (the Cloud
  Crawler amber with a "Lab edition" pill), sits above status badges for the `ci`, `security` and `CodeQL` workflows.
  The README now says why a lab edition exists and how it differs from the App, shows the upload flow as a Mermaid
  diagram, lists the four verdicts, puts the limits on one board (each read from `config.py` and `evidence.py`), and
  keeps the boundary, the local run, the website contract and the existing screenshot. Two lines of the old README
  were corrected on the way: it said the engine was 0.1.1, while `main` pins the App's `v0.2.0` (the published
  `v0.3.4` image carries 0.1.1); and it said the security suite reads an MCP tool list, which this edition does not
  have yet. Nothing in the code changes.

- **This repository's documentation moved to the HCW documentation site.** The owner decided on 2026-12-20 that "the
  wiki does not exist anymore and /docs should not [be] documentation", and on 2026-12-21 approved moving the add-ons'
  own documentation the way the App repositories' moved. Every page of `docs/` (the user guide, the output bundle, the
  HTTP API, the lab-host and appliance pages, the operations runbook, the threat model and the website routes) and the
  decision records 0001 to 0004 with their template are now in the
  [Cloud Crawler AddOn](https://docs.hybridcloudworks.com/addons/cloud-crawler/) section of the site, written in the
  website repository's `docs/addons/cloud-crawler/` folder, and this repository has no `docs/` folder. New decision
  records are written there (next number 0005). The sample-result picture the README shows moved to `.github/assets/`
  (a copy is on the site for the user guide).
  - `docs/whats-new-upstream.md` stayed in the repository, because agents read it before every change and
    `core-update.yml` names it: it is now `UPSTREAM.md` at the root (`git mv`, so its history follows), and every
    reference moved with it (`CLAUDE.md`, `AGENTS.md`, `README.md`, `core-update.yml`, and the App's files that ask
    for an entry here).
  - `docs/website-integration/integration-guide.md` stayed in the repository too, because the weekly `guide-drift.yml`
    check reads its pasted catalogue row: it is now `INTEGRATION.md` at the root (`git mv`), and the workflow names it
    with the reusable check's `guide-path` input (the pinned website commit accepts it). Its three mentions of website
    documents are now links to the site.
  - New `scripts/check-docs-governance.py`, run by `tests/unit/test_docs_governance.py` in the `test` job: it refuses
    a `docs/` or `wiki/` folder and Markdown outside the allowed list, and fails on a relative link to a file that is
    not there. `CLAUDE.md` has a "Documentation model" section; the pull request template asks for the site page to
    be corrected alongside a change that makes it wrong.
  - Links that pointed into `docs/` now point at the site: `README.md`, `NOTICE`, `samples/README.md`, `AGENTS.md`,
    and the comments in `base-update.yml`, `dependabot.yml` and one test. The commented-out wiki link in the issue
    chooser's `config.yml` is replaced by a link to the site. Nothing in the application, the pane or the image
    changes.

- **Links to the App's decision records point at the HCW documentation site.** On 2026-12-20 the App moved its guide
  pages and decision records out of its `docs/` folder to
  [docs.hybridcloudworks.com/apps/cloud-crawler](https://docs.hybridcloudworks.com/apps/cloud-crawler/) (owner
  decision: the App repositories keep no wiki and no `docs/` folder). The four links in `docs/whats-new-upstream.md`
  that pointed at `HCW-CloudCrawler_App/blob/main/docs/adr/...` would have led to deleted files; they now point at
  the site, `CLAUDE.md` says where the App's records are (0001 to 0008 so far), and `docs/whats-new-upstream.md` has
  an entry for the move. Nothing in the engine or this edition changed. This repository's own `docs/` folder is not
  part of that move.

- **The owner's release lines in the runbook now check before they tag.** In `docs/operations/runbook.md` ("Releasing
  a version"), the dry-run line waits until a new manual run on `main` has finished and prints it. The tag line no
  longer has placeholders. It refuses with `STOP` unless the newest manual run of `publish-images.yml` on `main` is
  green on exactly the commit `origin/main` points at, takes the version from the `[project]` line of `pyproject.toml`,
  tags with the owner's no-reply address, and pushes only if the tag was created. The workflow test in
  `tests/security/test_publish_images_release_guard.py` now catches an `if:` at any indent on the guard step; before,
  its check could never match.

### Security

- **The image scanner is pinned to Trivy 0.76.1.** The scan in `publish-images.yml` used whatever Trivy version its
  action installs by default, which is 0.70.0. Trivy releases before 0.72.0 have a path-traversal flaw in plugin
  installation (GHSA-8rc5-4fr6-64pw). The scan now asks for 0.76.1, the version the upstream App scans with; the action
  checks the download against the release's published checksums. The second scan pass reuses the same program.
  `tests/security/test_image_scan_register.py` fails if the version is removed, is not an exact release, or is older
  than 0.72.0.
- **The image checks now refuse the three things that would make the base image's unfixable flaws reachable.** The
  Debian 13 base image carries three HIGH findings that Debian has decided not to fix in Debian 13: CVE-2026-119586 in
  `libsqlite3-0` (the flaw is in the `sqlite3` command-line program), CVE-2026-91094 in `dpkg` (the flaw is in
  `dpkg-source`) and CVE-2026-146838 in glibc (it needs a Yiddish `yi_US` locale or the CP1255 or CP1258 character
  set). The release scan reports only flaws that have a fix, so these never show up there. None of them can be
  reached in this image today, because the image has no `sqlite3` program, no `dpkg-source` and no such locale. The
  `image` job of `ci.yml` (every pull request) and the boundary step of `publish-images.yml` (every release build) now
  fail if any of the three appears, or if `locale -a` cannot run, using the same checks as the upstream App. The test
  in `tests/security/test_publish_images_release_guard.py` fails if any of the six checks is removed. Nothing in the
  application or the image changed.

## [0.3.4] - 2026-12-16

This release exists so that the lab image is published again on the `python:3.15.3-slim-trixie` base image, and the
lab host can move off `v0.3.3`. The published `img-cc-lab-addon:v0.3.3` was built on `python:3.15.2-slim-trixie`, and
the website's weekly Docker Scout check (Docker's image scanner) flags two high-severity vulnerabilities with a fix
available in it, `CVE-2026-136270` and `CVE-2026-84243`, both in `glibc` (the C library every program in the image
uses); Debian fixed them in `2.41-12+deb13u6`
([run 49742442018](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/49742442018)). The application,
the pane (`web/`) and the samples are unchanged since `v0.3.3`; the version moves in `pyproject.toml`, `__version__`
and the `cloud-crawler-lab` entry of `uv.lock`. Publishing the image is the tag `v0.3.4`, which is the owner's call
and is not part of this change.

### Changed

- The image is built on `python:3.15.3-slim-trixie@sha256:b70a7fb3e60c…` (pull request 132, which followed the
  website's current pin in `infrastructure/docker/versions.env` and both `FROM` lines of the Dockerfile), in place of
  `python:3.15.2-slim-trixie`. This is the reason for the release: a new build on this base, with the image's own
  Debian upgrade step, carries the fixed `glibc`. The application still requires Python 3.15.2 or later
  (`requires-python`), which 3.15.3 meets.
- Dependabot's updates since the entry below (pull requests 124 to 131): fastapi 0.165.1 to 0.167.0 and uvicorn 0.55.0
  to 0.56.0 in `pyproject.toml` (both in the set the image installs), and in `uv.lock` idna 3.21 to 3.22, filelock
  4.3.3 to 4.5.0, platformdirs 4.14.9 to 4.14.10 and pip 26.3 to 26.3.1; ruff 0.17.6 to 0.17.7 for development; and
  the action pins `anthropics/claude-code-action` v1.0.296 and `github/codeql-action` v4.39.6.
- Dependencies brought up to date (owner request of 2026-12-05). Nothing in the lab application's own code, the pane or
  the engine changed; the engine stays `cloud-crawler-core` 0.1.1 (the `# CORE_REF` line), and the Cloud Assessor, Cloud
  Crawler and Network Assessment add-ons now lock the same version of every package they share.
  - Python: `pyproject.toml` moves fastapi 0.165.0 to 0.165.1 and uvicorn 0.54.0 to 0.55.0, and `uv lock --upgrade` (uv
    0.13.8, the version `ci.yml` pins) moved every locked package to its newest release the pins allow: coverage 7.17.5
    to 7.18.0, cyclonedx-python-lib 11.13.0 to 11.14.0, fastapi 0.165.0 to 0.165.1, filelock 4.3.1 to 4.3.3, idna 3.20
    to 3.21, opentelemetry-api 1.45.2 to 1.46.1, platformdirs 4.14.8 to 4.14.9 and uvicorn 0.54.0 to 0.55.0. Of these,
    fastapi, idna, opentelemetry-api and uvicorn are in the set the image installs; the rest are test and audit tools.
    `pip-audit` finds no known vulnerability in the new runtime set.
  - GitHub Actions, still pinned by full commit: `anthropics/claude-code-action` v1.0.290 to v1.0.295 (`55f40d5a`) in
    `claude.yml`; and the website's reusable `addon-guide-check.yml` in `guide-drift.yml` from `813fa7ba` to `f6ab9569`
    (the website's `main` today, the pin MigrateOrchestrator already uses), because that file changed on the website
    since the old pin: it now also fetches the two helper scripts the drift check was split into. Every other pin was
    already the newest release; their comments now name the exact version (`# v7.0.1` instead of `# v7`), so a reader no
    longer has to look a commit up to know what it is.

## [0.3.3] - 2026-12-02

This release exists so that the lab image is built again and picks up Debian's fixed `libzstd1` (the Zstandard
compression library, a system package that comes with the base image). The published `img-cc-lab-addon:v0.3.2`
carries one high-severity vulnerability with a fix available, `CVE-2026-124851`, in the package `libzstd1` at
`1.5.7+dfsg-1`; the fixed version is `1.5.7+dfsg-1+deb13u1`. The website's weekly image scan found it on 2026-12-01
([run 46595476556](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/46595476556), tracked in
[HCW-HybridCloudWorks#2009](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/2009)). The image's final stage
runs Debian's upgrade (`apt-get upgrade`) every time it is built, so a fresh build carries the fix; only a `v*` tag
publishes a build, so the fix reaches the lab host through a new version. The engine is unchanged
(`cloud-crawler-core` 0.1.1), and nothing in the lab application changed since `v0.3.2` but the version string
(`pyproject.toml`, `__version__` and the `cloud-crawler-lab` entry of `uv.lock` say `0.3.3`): `src/`, the pane
(`web/`) and the samples are identical. Publishing the image is the tag `v0.3.3`, which is the owner's call and is not
part of this change. The entries below landed on `main` after 0.3.2 and before this release; they change
documentation, tests and CI. Not listed separately: the base image moved twice to the website's current digest of
`python:3.15.2-slim-trixie` (from `sha256:65a65fc7b30b…` to `sha256:63bb298d2b7b…`, then on 2026-12-01 to
`sha256:08a4c22c92b7…`, [#121](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/pull/121)), and Dependabot's
dependency updates, none of which reaches the image (they are development and test tools).

### Changed

- **`docs/whats-new-upstream.md` notes that App releases gain a provenance file**
  ([HCW-CloudCrawler_App#104](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/104)). The App's releases will
  carry `cloud_crawler_core-<version>.intoto.jsonl`, the wheel's build provenance. Nothing here changes: this edition
  fetches the wheel by exact address and `uv.lock` pins its sha256.

### Fixed

- **A Copilot review no longer starts the `@claude` workflow** (the same change as
  [HCW-HybridCloudWorks#1946](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1946)).
  `.github/workflows/claude.yml` also started on a pull request review and on a comment on a line of the diff, so each
  Copilot review started it, and GitHub holds any run that Copilot starts until a person approves it
  ([GitHub changelog, 2025-04-15](https://github.blog/changelog/2025-04-15-upcoming-breaking-changes-and-releases-for-github-actions/)).
  In the website repository every review left held runs and a red "failure" run with no jobs. No review or line
  comment here had asked for `@claude`, so the two triggers are removed. `@claude` still works in an issue and in any
  comment on an issue or on a pull request's conversation tab; to ask about a line, name the file and line in that
  comment. A new test, `tests/security/test_claude_workflow_triggers.py`, fails if either trigger comes back or if
  any way the workflow can start stops checking who wrote the comment or issue.
- **The test that guards who may start the `@claude` workflow no longer has two blind spots**
  ([#119](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/119); the same fix as
  [HCW-HybridCloudWorks#1950](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1950)).
  `tests/security/test_claude_workflow_triggers.py` used to cut the job's `if:` condition into its ways in only where
  a line ended in `||`, so a condition added after `||` in the middle of a line was never checked for the author rule,
  and it read only the `claude` job, so a second job with a weaker condition passed. It now cuts at every `||` outside
  brackets and quotes, requires each piece to name its event and carry the author check, and fails when the workflow
  has any job but `claude`. New test cases feed it edited copies of the workflow text (a bare `contains(...)` after a
  mid-line `||`, a second job) and show both are caught. `.github/workflows/claude.yml` is unchanged; no hole was found
  in it.

## [0.3.2] - 2026-11-23

This release exists so that the lab image is built again and picks up Debian's fixed `glibc` (the GNU C Library, the
basic system library every program in the image uses). The published `img-cc-lab-addon:v0.3.1` carries two
high-severity `glibc` vulnerabilities, [CVE-2026-19499](https://security-tracker.debian.org/tracker/CVE-2026-19499)
(a write past the end of a buffer in `strfmon`) and
[CVE-2026-5435](https://security-tracker.debian.org/tracker/CVE-2026-5435) (a write past the end of a buffer in three
old DNS debugging functions), in the packages `libc6` and `libc-bin` at `2.41-12+deb13u4`. The website's image scan
found them on 2026-11-23 and marks them as fixable
([run 45092780931](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/45092780931), tracked in [HCW-HybridCloudWorks#1779](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1779)). Debian fixed both
in `glibc 2.41-12+deb13u5`, which arrived with Debian 13.8 on 2026-11-21. The base image this repository follows, the
website's pin of `python:3.15.2-slim-trixie` (`sha256:65a65fc7b30b…`), was built on 2026-11-05 and Docker Hub still
serves that same digest for the tag, so there is no newer base to move to yet. The image's final stage runs Debian's
upgrade (`apt-get upgrade`) every time it is built, so a fresh build carries the fix; only a `v*` tag publishes a
build, so the fix reaches the lab host through a new version. The engine is unchanged (`cloud-crawler-core` 0.1.1),
and nothing in the lab application changed since `v0.3.1` but the version string (`pyproject.toml`, `__version__` and
the `cloud-crawler-lab` entry of `uv.lock` say `0.3.2`): `src/`, the pane (`web/`) and the samples are identical.
Publishing the image is the tag `v0.3.2`, which is the owner's call and is not part of this change. The entries below
landed on `main` after 0.3.1 and before this release; they change documentation, tests and CI. Not listed separately:
the base image moved to the website's current digest (from `sha256:e97b88e416c3…` to `sha256:65a65fc7b30b…`), and
Dependabot's dependency updates, of which two reach the image (fastapi 0.162.0 to 0.165.0 and pydantic 2.14.2 to
2.14.3, with the packages they pull in).

### Added

- **An `@claude` mention now starts Claude Code** (owner request 2026-11-14). A new workflow, `.github/workflows/claude.yml`, runs the Claude Code action when the owner, a member or a collaborator writes `@claude` in an issue, a pull request comment or a review; before this, such a comment did nothing. It signs in with the `CLAUDE_CODE_OAUTH_TOKEN` repository secret (the owner's Claude subscription, not an API key) and needs the [Claude GitHub App](https://github.com/apps/claude) installed on the repository. It follows the [official example](https://github.com/anthropics/claude-code-action/blob/main/examples/claude.yml), with both actions pinned to a commit, the `ubuntu-26.04` runner, a 60-minute limit, a read-only job token (the action writes with the app's own token) and a check on who wrote the comment, because the repository is public. It works only once the file is on `main`, the secret is saved and the app is installed.

- **A `NOTICE` file at the root of the repository** (the owner's request of 2026-11-14). A NOTICE is the short
  plain-text file that sits beside `LICENSE` and says what the licence covers and where outside material comes from; the
  sibling lab editions already have one. It says: the repository is MIT (see `LICENSE`); the engine,
  `cloud-crawler-core`, is written in HCW-CloudCrawler_App and installed here as that repository's release wheel,
  pinned by URL on the `# CORE_REF` line of `pyproject.toml` and by sha256 in `uv.lock`, MIT like this repository, with
  no engine source kept here; the published lab image installs that wheel and carries the `MIT` licence label; this
  edition neither includes nor runs Azure MCP Server; the pane's theme tokens in `web/theme.css` are copied from the
  website repository; the samples are fictional; Microsoft, Azure and Entra are Microsoft's trademarks and the project
  is not affiliated with Microsoft; and the lab is not production, has no cloud connectivity by design and every bundle
  carries `NOT-AN-AUDIT.md`. The README's licence line now links it.

### Changed

- **`CLAUDE.md` now says where a new credential is registered** (owner instruction 2026-11-22). A token, key or certificate added here, or a workflow that reads one, gets a row in the website repository's credential register in the same piece of work, which is what puts it on the admin portal's Credentials tab and gives it a renewal reminder ([HCW-HybridCloudWorks#1760](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1760)). The `@claude` sign-in token, `CLAUDE_CODE_OAUTH_TOKEN`, was set up without one and is registered there now. No code changes.

- **`@claude` mentions now run on Opus** (owner decision 2026-11-19). `.github/workflows/claude.yml` passes `--model claude-opus-5-5` to Claude Code through the action's `claude_args` input (the action has no `model` input of its own). Before this, runs used the Claude Code default model for the owner's plan. Opus gives stronger answers on hard tasks and uses the subscription's limits faster; removing the line goes back to the default.

- **The workflow runtime check is brought up to round five, the last planned round: a step whose `shell:` is written but empty now uses the job's or the workflow's default shell** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) now matches round five of the check, taken unchanged from the canonical Python copy in HCW-NetworkEyes_App ([HCW-NetworkEyes_App#405](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/405)), which works the same way as the website's own check ([HCW-HybridCloudWorks#1726](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1726)); only this repository's lists are its own. In plain terms: A step can carry a `shell:` line with nothing useful in it: `shell:` alone, `~`, `null` (or `Null`, `NULL`), only a comment, `''` or `""`. GitHub's runner then uses the job's `defaults.run.shell`, else the workflow's, exactly as if the line were not there (actions/runner, `ScriptHandler.cs`). The check read such a step as using the runner's plain default shell instead, so a default such as `sudo python3 {0}` (which runs the step with the runner's own Python, through sudo) went unreported. It is now reported, and pipx is read under that default too. Also, a job whose own `defaults.run.shell` is null (`shell:`, `~`, `null` or only a comment, YAML's "no value") now uses the workflow's default, as the website's copy reads it; a quoted `''` or `""` still counts as the job's own empty shell. The owner decided on 2026-11-14 that round five is the last planned round. After it, this check changes only when (1) a real HCW workflow trips it or would get past it, or (2) a reviewer shows a way past it that a workflow could plausibly be written with. Any other edge case a reviewer raises is added to the known-limits list in the test file's header, not to a new round. No workflow here uses these forms, so nothing new is found; the test file grows from 1129 to 1134 cases.
- **`docs/whats-new-upstream.md` records that the App's Python 3.15.2 and round-four pull request merged** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). Its two 2026-11-14 entries said that pull request was not open yet; [HCW-CloudCrawler_App#91](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/91) merged on 2026-11-14 with both changes, and [HCW-NetworkEyes_App#403](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/403), described there as open, merged the same day. Documentation only; nothing in the code, tests or workflows changes.
- **The workflow runtime check is brought up to round four: it reads `coproc` and a `shell:` as the runner passes it on, and holds Python to 3.15.2** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) now matches round four of the check, taken unchanged from the canonical Python copy in HCW-NetworkEyes_App ([HCW-NetworkEyes_App#403](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/403)), which works the same way as the website's own check ([HCW-HybridCloudWorks#1725](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1725)); only this repository's lists are its own. Its `PYTHON_FLOOR` (the lowest Python a set-up step may ask for) moves from 3.15.0 to 3.15.2, the newest 3.15 release and the same minimum this repository's own Python asks for since the owner's decision of 2026-11-14: a set-up step that asks for 3.15.0 or 3.15.1, or a command named `python3.15.1`, is now below the floor, while a line-only `3.15` still means the newest release and passes. It also reads `coproc` (bash's way to start a command in the background, `coproc node x.js`; a name written first, `coproc NAME node x`, is itself the command unless a compound command such as `{ …; }` or `while` follows it), and reads a step's `shell:` the way the runner really passes it on: without a shell, so in `shell: sudo env PATH="$PATH:/usr/bin" bash -e {0}` env gets the literal text `$PATH:/usr/bin` and the step's `python3` is quietly the runner's own from `/usr/bin` (the plain `PATH="$PATH"` form is reported too, to be safe, though env then finds no `bash` and the step stops with exit code 127) ([ScriptHandlerHelpers.cs](https://raw.githubusercontent.com/actions/runner/main/src/Runner.Worker/Handlers/ScriptHandlerHelpers.cs), `ParseShellOptionString`; [ProcessUtils.Unix.cs](https://raw.githubusercontent.com/dotnet/runtime/main/src/libraries/System.Diagnostics.Process/src/System/Diagnostics/ProcessUtils.Unix.cs), `GetNextArgument`). A `shell:` that holds a GitHub expression (a `${{ … }}` value GitHub fills in before the step runs), which only a job's `defaults.run.shell` may do, is read as each value of the job's matrix when it is a `${{ matrix.X }}` and the matrix has no `include`; any other expression cannot be read, so the step is always reported for both Node.js and Python, whatever was set up before it, and a step that runs pipx under such a `shell:` is reported too. None of these forms is used in this repository's workflows, so the check reports exactly what it did before and its lists stay as they were. The test file grows from 1049 to 1129 cases. Test only.
- **Python 3.15.2 is now the minimum** (owner decision 2026-11-14). The owner decided that every Hybrid Cloud Works Python repository requires the latest stable release of Python 3.15, which is 3.15.2 (released 2026-10-25). `requires-python` in `pyproject.toml` moves from `>=3.15.1,<3.16` to `>=3.15.2,<3.16`, and `uv.lock` is re-locked with uv 0.13.8, the version CI uses: only the lock's own Python range changed, and no package version moved. The image already runs `python:3.15.2-slim-trixie` (`infrastructure/docker/versions.env`), so it does not change. The engine wheel pinned today (`v0.1.1`, `Requires-Python: <3.16,>=3.14.6`) still accepts every Python the project allows, and so will the App's next wheel (`>=3.15.2,<3.16`); `docs/whats-new-upstream.md` records the App's matching change. `make setup` now runs `uv python pin --no-project 3.15`: `.python-version` still names the line only, `3.15` (the workflows read it), but uv refuses to pin that line against the new range because the line also covers 3.15.0 and 3.15.1, so `make setup` stopped with "The requested Python version `3.15` is incompatible". `--no-project` skips only that check; `uv sync` still picks an interpreter inside the range.
- **The workflow runtime check is brought up to round three** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) now matches the third round of the check, taken unchanged from the canonical Python copy in HCW-NetworkEyes_App ([HCW-NetworkEyes_App#399](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/399)), which works the same way as the website's own check ([HCW-HybridCloudWorks#1722](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1722)); only this repository's lists are its own. In plain terms, it catches more of the ways a step can quietly use the runner's own Node.js or Python. A command written in quotes (`'node' x.js`), with a backslash in it, or run by `eval` or `builtin` now counts. A command run through `sudo` counts as using the runner's own version, because sudo looks programs up on its own fixed list of folders (`sudo env "PATH=$PATH" ...` hands it the job's own list instead). A step whose `shell:` is `python` or `node {0}`, set on the step or in `defaults.run.shell`, runs that runtime. `unset`, `export -n` and `declare +x` (which take a setting away from the programs a script starts) are read, and the last of them in a shell wins. For the Python that `pipx` (a tool that runs Python programs in their own folder) is given, a bare `python3`, a path under `/usr/local/bin`, a path that climbs out of setup-python's folder with `..`, and a pattern the shell would still expand (`python*`, `~/...`) no longer count, and `${{ env.X }}` is worked out one level at a time, as GitHub does. The test's small YAML reader (the code that reads the workflow files) reads values the way YAML does (escapes in double quotes, a comment after a value or a matrix entry, `3.10` read as `3.1`, as GitHub hands it to an action) and now stops with an error on a shape it cannot read (for example `strategy:` written on one line, a YAML anchor or alias, or a matrix item continued on the next line) instead of quietly skipping it. Its lists stay empty. Nothing new is found in this repository's workflows, and it has no composite action, so no workflow changes. The test grows from 699 to 901 cases. Copilot's review of this pull request and of its sister pull requests then found six more ways past the check, and a review of those fixes one more, all closed first in the two canonical copies (the website's JavaScript and HCW-NetworkEyes_App's Python) and copied here unchanged: a `sudo` inside a script that `sudo` already runs (there `$PATH` is already sudo's own list of folders, so `sudo bash -c 'sudo env PATH=$PATH node x'` still gets the runner's Node.js); a PATH replaced or removed for one command (`env PATH=/usr/bin python3 x`, `env -u PATH node x`, `command -p python3 x`, which fall back to the system's default folders); the runner's interpreter named by its folder or by an older version (`/usr/bin/python3`, `/usr/local/bin/node`, `python3.14`); one-line `case` clauses (`case "$k" in a) node x ;; esac`); a `${{ matrix.* }}` in the workflow-level `env:`, which GitHub does not fill in there; pipx under a step's `shell:` that clears or changes `PIPX_DEFAULT_PYTHON` (`shell: env -u PIPX_DEFAULT_PYTHON bash -e {0}`); and free-threaded Python names (`python3.14t`), which were not read as Python at all and now are, against the same floor. Copilot's second round on these pull requests found six more, closed first in both canonical copies the same way: a bare `python3t`, which is whatever free-threaded Python PATH finds; `env -i` (`--ignore-environment`, `env -`), which clears PATH so the runner's own runtime is found; the last `PATH=` given to env wins, so `env -i PATH=$PATH node x` keeps the set-up one; a step listed in `INDIRECT_RUNTIME` whose `shell:` runs through sudo or replaces PATH; pipx given a bare name other than `python3.15` itself (`--python python3.15t`); and a `defaults:` written as a one-line mapping, nested ones included (`defaults: {run: {shell: "python {0}"}}`), which the workflow reader now reads whole, stopping only on one YAML refuses (a plain value holding a brace, or braces and quotes that do not balance or do not match). None of these forms is used in this repository's workflows, so the check reports exactly what it did before, and the test file grows to 1049 cases.
- **CI, the security workflow, the engine-update workflow and the image build use uv 0.13.8** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). uv is the tool that installs this project's Python packages and keeps `uv.lock` (the file that records the exact versions installed). 0.13.8 is a small bug-fix release after 0.13.7 ([its release notes](https://github.com/astral-sh/uv/blob/0.13.8/CHANGELOG.md)) and does not change how the lock file is written. As last time, `UV_VERSION` in `ci.yml`, the `uv==` lines in `security.yml` and `core-update.yml` and the uv image in `infrastructure/docker/Dockerfile` (now `ghcr.io/astral-sh/uv:0.13.8@sha256:5cc1805e…ac85`, the digest the registry gives for that tag) move together, as the check in `ci.yml` requires, and the hash-checked install in the pull-request job of `core-update.yml` moves to the sha256 of uv 0.13.8's Linux x86_64 wheel on PyPI (`e18a57b8…8984`). `uv.lock` did not change, the image's package list exported by 0.13.8 is byte-identical to 0.13.7's, and the engine's `[[tool.uv.dependency-metadata]]` entry still keeps uv from contacting the engine's address. The runbook's uv commands name 0.13.8, and its table of uv versions gains a 0.13.8 row.
- **The workflows read the uv version as a shell variable** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). In the two `uv` install steps of `ci.yml`, `python -m pip install "uv==${{ env.UV_VERSION }}"` becomes `python -m pip install "uv==${UV_VERSION}"`. `UV_VERSION` is set once in the workflow's own `env:` block, so the version installed is the same; the difference is that GitHub no longer pastes the value into the script text before the shell runs it (a `${{ }}` expression is filled in first, which zizmor, the workflow security checker, reports as a possible template injection at its strictest setting). The other steps of the same file already wrote it this way. No job name changes.
- **The workflow runtime check is refreshed to round two** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) is brought up to the second round of the check, taken unchanged from the canonical Python copy in HCW-NetworkEyes_App ([HCW-NetworkEyes_App#395](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/395)), which works the same way as the website's own check ([HCW-HybridCloudWorks#1719](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1719)); only this repository's lists are its own. It now reads a script the way the shell runs it in more places: the script a shell is fed through a heredoc (`bash <<'EOF'`, a block of text handed to a command), the commands a heredoc's text runs with `$(...)`, and `$'...'` strings, while the rest of a heredoc's text and a `$` the shell passes on as text stay plain text. A step that runs `pipx` must hand pipx the Python a set-up step installed: the runner's own (`/usr/bin/python3`, or the Azure CLI's `/opt/az/bin/python3`) and a value the test cannot work out (`"$(command -v python3)"`) no longer count, `${{ steps.<id>.outputs.python-path }}` counts only from an earlier `actions/setup-python` step that is sure to have run, a shell variable set earlier in the script counts only in the same shell, and `sudo` passes the setting on only with `-E` or `--preserve-env`. Composite actions (`.github/actions/<name>/action.yml`, a list of steps that workflows reuse) are checked like a job of their own. A version file is read only when it is a `.python-version`, `.nvmrc` or `.node-version` file inside the checkout, `3.15.x` reads as the 3.15 line, YAML's folded `>` scripts and empty values are read as YAML reads them, and a workflow written in a shape the reader cannot follow (a step list on one line) now fails the test instead of being skipped. Its lists stay empty. Nothing new is found in this repository's workflows, and it has no composite action, so no workflow changes. It also carries the fourth review round's fixes (Copilot on [HCW-NetworkEyes_AddOn#109](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/109), [HCW-MigrateOrchestrator_AddOn#75](https://github.com/saulpatinojr/HCW-MigrateOrchestrator_AddOn/pull/75) and [HCW-MigrateOrchestrator_App#118](https://github.com/saulpatinojr/HCW-MigrateOrchestrator_App/pull/118)): a comment after a block value in `env:` or `with:` (a value written over several lines after `|`) ends the value instead of being read into it; a GitHub expression given to pipx chooses its Python only when it is setup-python's `python-path` output, `env.pythonLocation`, or an `env.X` or `matrix.X` whose value does, and `$pythonLocation` counts only after a set-up step; a runner path written with `.` or `..` (`/usr/bin/../bin/python3`) is still the runner's; and a set-up step under `(a || b) && c` now covers a later step under `a && c`. The test grows from 354 to 699 cases.
- **The workflow check reads every command the website's check reads** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` (the test that fails a workflow step which runs Python or Node.js before its job has chosen the version) is brought up to the finished copy in HCW-NetworkEyes_App ([HCW-NetworkEyes_App#394](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/394)), which works the same way as the website's own check. It now also counts `yarn` and `pnpm` (Node.js programs) and `pytest` and `pipx` (Python programs); a script handed to a shell on the runner (`bash -c '...'`); more words that run the next one (`nohup`, `stdbuf`, `timeout`, `command -p`, `env -S`); and it fails a step that runs `pipx` without telling it which Python to use (`--python`, or `PIPX_DEFAULT_PYTHON`), because pipx otherwise builds its tools on the runner's own Python even after a set-up step. A set-up step with its own `if:` is matched more strictly: only values that stay the same for the whole job are compared by their text (not `env.*`, which an earlier step can change). The test also gains the three lists the other copies have, each empty here and each needing a written reason for any entry: steps whose called script starts a runtime, `pipx` steps kept as they are on purpose, and set-up steps kept below the floor on purpose. No workflow needed a change: the check finds nothing new in this repository's workflows, and the scripts they call start no other runtime. The test grows from 121 to 354 cases.
- **The two jobs of `base-update.yml` now choose their Python instead of using the runner's** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). The GitHub-hosted runner (the machine GitHub lends each job) comes with its own Python 3.14, older than the program's floor of Python 3.15, and the `plan` and `open-pr` jobs ran `scripts/follow_website_base.py` on it. Both now install the Python that `.python-version` names with `actions/setup-python` (the pin the other workflows already use) before the script runs, with no cache (files saved from earlier runs), because both jobs hold a token. `tests/security/test_base_update_workflow.py` checks the new steps. No other job here ran Python or Node.js on the runner's own version.
- **A test fails any workflow step that runs Node.js or Python before its job has chosen the version** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). `tests/security/test_workflow_runtime_setup.py` reads every file in `.github/workflows` and flags a step that calls `node`, `npm`, `npx`, `python`, `python3` or `pip` as a command before the job has used `actions/setup-node` or `actions/setup-python`, so the runner's own versions cannot come back unnoticed. It is a port of the website's check. Deliberate exceptions would be listed in the test, each with its reason; there are none here, and the test also fails when a listed exception no longer exists. A set-up step with its own `if:` now covers only later steps under the same condition (or one of its top-level `||` terms), a command in backticks counts like one in `$(...)`, an allow-list entry needs a reason, and every set-up step must ask for Python 3.15 or Node.js 26 or newer. A step's condition now counts GitHub's unwritten `success()`, so a set-up step with no `if:` no longer covers a later `always()`, `failure()` or `!cancelled()` step; a quoted `NAME="a b"` prefix, `uv` and `uvx` count; astral-sh/setup-uv counts as setting Python up only with a `python-version`; and an exact version must meet the full floor (Node.js 26.11.0). The `lint` job's setup-python step now runs after an earlier failure too (`if: ${{ !cancelled() }}`), like the lint-tools install that uses it. A path in front of the interpreter (`/usr/bin/python3`) now counts, as do `python3.15.2`, a wrapper's options (`sudo -u nobody`), a command after a `case` pattern, and a heredoc, a comment or a script quoted across lines for a container no longer do; `&&` and `||` of status functions are followed; and a version with trailing text (`26.11.0-rc.1`, `26.11.0.0`) is reported as unreadable.
- **CI, the security workflow, the engine-update workflow and the image build use uv 0.13.7** ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). uv is the tool that installs this project's Python packages and keeps `uv.lock` (the file that records the exact versions installed). It moves from 0.11.32, which cannot download a stable Python 3.15, to 0.13.7, the version `saulpatinojr/HCW-NetworkEyes_App` uses and the other HCW repositories move to in the same set of pull requests. `UV_VERSION` in `ci.yml`, the `uv==` lines in `security.yml` and `core-update.yml` and the uv image in `infrastructure/docker/Dockerfile` (now `ghcr.io/astral-sh/uv:0.13.7@sha256:96f40d39…b490`, the digest the registry gives for that tag) all move together, as the check in `ci.yml` requires. The hash-checked install in the pull-request job of `core-update.yml` moves to the sha256 of uv 0.13.7's Linux x86_64 wheel on PyPI (`2c9bdc4a…5e25`). `uv.lock` did not change: uv 0.13.7 reads it as current, and thanks to the engine's `[[tool.uv.dependency-metadata]]` entry it does not contact the engine's address at all. The runbook's uv commands and its table of uv versions now name 0.13.7.
- **qlty's ruff follows `uv.lock` again.** `.qlty/qlty.toml` pinned ruff 0.17.3 while `uv.lock` had moved to 0.17.4; the pin now says 0.17.4, as its comment asks.

## [0.3.1] - 2026-11-09

This release exists so that the lab image is built again and picks up Debian's fixed `zlib` (the compression library
in the image's operating system). The published `img-cc-lab-addon:v0.3.0` carries two high-severity `zlib`
vulnerabilities, **CVE-2026-76844** and **CVE-2026-85091**, which the website's image scan found and marks as fixable
([HCW-HybridCloudWorks#1600](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1600)). The image's final
stage runs Debian's security upgrade (`apt-get upgrade`) every time it is built, so a fresh build carries the fix; only
a `v*` tag publishes a build, so the fix reaches the lab host through a new version. The engine is unchanged
(`cloud-crawler-core` 0.1.1), and this release changes nothing in the lab application but the version string
(`pyproject.toml`, `__version__` and the `cloud-crawler-lab` entry of `uv.lock` say `0.3.1`). The image is also built on
the newer base digest of the same `python:3.15.2-slim-trixie` image (pull request 60, below). Publishing the image is
the tag `v0.3.1`, which is the owner's call and is not part of this change. The entries below landed on `main` after
0.3.0 and before this release; apart from the base digest they change documentation and CI only.

### Fixed

- **The notes say where the HCW Main Admin App is installed today.** `VALIDATION.md` and the comments in `.github/workflows/core-update.yml` said the App "is being added" to HCW-CloudCrawler_App and HCW-CloudAssessor_App, or would be there "once the owner adds it"; it has been installed there since 2026-11-05. The proof run is tracked on [HCW-CloudCrawler_App#70](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/70). Wording only.

### Changed

- **The base image follows the website's current digest** ([pull request 60](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/pull/60)): `python:3.15.2-slim-trixie` moves to `sha256:e97b88e416c3…`, the digest the website's lab image moved to on 2026-11-07 ([HCW-HybridCloudWorks#1585](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1585)), a newer build of the same Debian 13 "trixie" image. Opened by `base-update.yml`, which changes the image reference in `infrastructure/docker/versions.env` and the two `FROM` lines of `infrastructure/docker/Dockerfile`; this changelog entry was added to its pull request by hand.
- **CI lints the workflows and the Dockerfile on every pull request** ([HCW-HybridCloudWorks#1575](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1575)). The required `lint` job now ends with actionlint 1.7.12, zizmor 1.31.1 (offline) and hadolint 2.14.0 (failing at warning), the same pinned releases and SHA-256 digests as the website's CI; CodeRabbit ran these until it was removed on 2026-11-06. `.github/actionlint.yaml` declares the `ubuntu-26.04` runner label, which actionlint 1.7.12 predates.
- **The lint step's downloads retry, and its Dockerfile list cannot hide a git failure** ([HCW-HybridCloudWorks#1575](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1575)), matching the website's job ([HCW-HybridCloudWorks#1580](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1580)). The two `curl` downloads take `--retry 3 --retry-all-errors`, so a passing network error no longer fails the required job; every file is still checked against its SHA-256. The zizmor install keeps pip's own default of five retries (the website's `--retries 3` lowered it and is removed there too). hadolint's file list is written to a file before it is read, so a failing `git ls-files` stops the step instead of reading as "no Dockerfile tracked", and the pathspecs now match `Dockerfile`, `Dockerfile.*` and `*.Dockerfile` only, not any name that merely contains the word. `codeql.yml` and `dependency-review.yml` now run on `ubuntu-26.04` like every other job here; they were the only two on `ubuntu-latest`, against the convention in `ci.yml`'s header.
- CodeRabbit, the review bot, is removed until further notice (the owner's instruction of 2026-11-06): its settings
  file `.coderabbit.yaml` is deleted, the README no longer lists it among the repository's configuration, and the
  release runbook's merge step no longer asks for a CodeRabbit review. Earlier `VALIDATION.md` rows that name
  CodeRabbit record what was true then and stay. Repository process only; nothing in the image or the API changes.

- The integration guide's copy of the website's catalogue row says "or your Terraform" and carries the `terraform`
  technology entry again, as the website's row does since its lab-host row moved to the `v0.3.0` image (index digest
  `sha256:7660672a10b2196630f2a97edc804f8013ab1c70e0d7b8091f9430ae3ef01f4c`, published by
  [run 42070419839](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/42070419839) on 2026-11-05);
  the guide's "where it stands" and image rows, and the README's status, say the pin is `v0.3.0` and that the host runs
  it after the owner's next playbook run ([issue 29](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/29)).
  Documentation only; nothing in the image or the API changes.

## [0.3.0] - 2026-11-05

Terraform reading: the lab now reads a Terraform state or plan the visitor uploads, not just records it, because the
engine it runs is `cloud-crawler-core` 0.1.1 ([issue 29](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/29);
the adaptation and the pin move merged in [pull request 51](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/pull/51)).
The version moves to `0.3.0` (a new minor version: a new kind of input is read and the image moves to Python 3.15;
nothing was removed or renamed, and the API, the limits and the pane contract are unchanged). `pyproject.toml`,
`uv.lock`, `__version__` and `/api/health` all say `0.3.0`; publishing the image is the tag `v0.3.0`, which is the
owner's call and is not part of this change. The MCP server and the trusted-caller session API for the website's chat
path are still later releases.

### Added
- **The dry run now refuses everything the tag would refuse.** `scripts/check_release_version.py` is the release guard:
  it checks that `pyproject.toml`, `__version__` and the `cloud-crawler-lab` entry of `uv.lock` name the same plain
  `X.Y.Z`; with `--tag` (what `publish-images.yml` runs on a `v*` tag) it also checks that the tag is `v` + that version,
  that `CHANGELOG.md` has a dated, non-empty section for it and nothing left under `[Unreleased]`, and, with
  `--ancestor-of origin/main`, that the commit is on `main`; with `--rehearse` (what a manual run of the workflow, the
  dry run before a tag, now runs) it takes the tag to be `v` + the package version and runs every one of those checks,
  and also fails when that tag already exists. Until now a manual run only built, checked the boundary and scanned,
  so a green dry run said nothing about the changelog: on 2026-11-04 a sister repository's tag was refused for entries
  under `[Unreleased]` after a green dry run, and a tag cannot be taken back
  ([HCW-CloudAssessor_App pull request 88](https://github.com/saulpatinojr/HCW-CloudAssessor_App/pull/88), whose
  guard this one mirrors). The `lint` job of `ci.yml` and `make lint` run the no-tag mode on every pull request, so the
  three version places cannot drift between releases. The workflow's checkout now fetches the full history
  (`fetch-depth: 0`, needed to ask whether the commit is on `main`) and keeps no credentials in the checkout.
  Tests: `tests/unit/test_release_guard.py` (every mode of the script, against throwaway trees and git repositories,
  and that the dry run and the tag run print the same errors for the same state) and
  `tests/security/test_publish_images_release_guard.py` (the step exists once, runs before the build, uses `--tag` on a
  tag and `--rehearse` otherwise, and `ci.yml` and the Makefile run the plain mode). How to release, and what each
  refusal means, is a new section of `docs/operations/runbook.md`.
- **A Terraform upload is held to the same limits, human check and content-free logs as an Azure export**, per kind
  (`tests/unit/test_terraform_parity.py`, issue 29's second box). The route never looked at the evidence kind before
  rate-limiting, checking the declared length, verifying the visitor and streaming the body in, so this already held by
  construction; the tests hold it per kind so a future per-kind path cannot quietly skip one: a `tf-state` or `tf-plan`
  upload answers 503 with nothing read when human verification is not configured, 403 on a bad token and 201 on a
  good one (with `readByDetectors: true`), is refused with 413 for a declared length over the limit before the
  visitor's verification is spent, counts against the same row limit (`too_many_rows`), and leaves a `session_opened`
  log line of counts only, with no name, type, path or kind from the document.

### Changed
- The project's Python floor is `3.15.1` (`requires-python = ">=3.15.1,<3.16"`) and `.python-version` names the minor
  line only, `3.15` (the Makefile's `uv python pin` likewise), not an exact patch: `actions/setup-python` with `3.15`
  hands out whichever 3.15.x its image carries (3.15.1 on one run, 3.15.2 on the next), the pinned uv 0.11.32 cannot
  download the other patch, and an exact `.python-version` made `uv sync --frozen` fail in CI with `No interpreter found
  for Python 3.15.x` on every other run. The image still runs the website's `python:3.15.2-slim-trixie` digest.

### Added
- CI now checks that the base image really carries the Python version that `infrastructure/docker/versions.env` names.
  Until now the `lint` job proved that every `FROM` line uses the pinned digest (`BASE_IMAGE@BASE_DIGEST`), but a digest is
  only a checksum, so nothing proved that the image behind it runs the Python that `BASE_PYTHON_VERSION` says. The `image`
  job in `.github/workflows/ci.yml` has a new step, "The image runs the Python that versions.env names
  (BASE_PYTHON_VERSION)", which runs `python --version` in the image it has just built and fails with a message naming both
  versions when they differ (it also fails when `BASE_PYTHON_VERSION` is missing, appears twice or is not
  major.minor.patch). `tests/security/test_ci_image_python_version.py` fails if the step is removed, moved before the build
  or made conditional, and runs the step's own script against a stand-in for `docker` to test both outcomes. No action,
  permission or pin changed. Found on the way in
  [saulpatinojr/HCW-HybridCloudWorks#1386](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1386).
- The base image now follows the website's pin by itself, so nobody has to remember to move it (issue
  [27](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/27)). `.github/workflows/base-update.yml` runs once a day (and on demand),
  compares `infrastructure/docker/versions.env` with the website's `lab-image/versions.env` and, when they differ, opens one
  pull request that moves `versions.env` and every external `FROM` line together. A person still reviews and merges that pull
  request; nothing is merged automatically. How it works: the run reads the website's file at one recorded commit;
  `scripts/follow_website_base.py` (tests: `tests/unit/test_follow_website_base.py`) checks each value against a strict
  pattern, refuses a key that appears twice, and edits only those two files; before the pull request is opened, the run asks
  the registry whether the new digest is an index (one entry that lists every platform) with every platform the old digest
  had, and the pull request says whether that comparison could be made (it cannot when the registry no longer shows the old
  digest; then only `linux/amd64` is checked). While a pull request from the run is open and its branch already holds the
  website's pin, the daily run leaves it alone, so a fix a person pushed to it is not overwritten; when the website moves
  again the branch is rebuilt, and when the pin is no longer needed the run closes the pull request by deleting its branch.
  The script stops, and the run goes red with nothing opened, for a different image repository, a different Python minor
  line (3.14 to 3.15) or a Dockerfile it cannot move completely, because those need a person's decision;
  `docs/operations/runbook.md` says what to do for each. The pull request is opened by the HCW Main Admin GitHub App exactly
  as `core-update.yml` does it (repository variable `HCW_MAIN_ADMIN_CLIENT_ID`, repository secret
  `HCW_MAIN_ADMIN_PRIVATE_KEY`, no environment), so this repository's required checks run on it, and its commit is credited
  to the App's bot user. `tests/security/test_base_update_workflow.py` pins that credential handling down and runs the two
  decision scripts against stand-ins for `docker` and `gh`; these are checks made before the first real run, which is the
  live proof (runbook, "Keeping the base image on the website's pin", and `VALIDATION.md`).
  `tests/unit/test_base_image_pin.py` fails if `versions.env` and a `FROM` line ever disagree, in the regular `pytest` run as
  well as in the `lint` job of `ci.yml`. `versions.env` no longer names a Python version in its header comment, because an
  automatic move would leave that sentence out of date. Background: the website bumped its pin on 2026-10-21 and this
  repository's `base-follows-website` check then sat red on `main` until a person fixed it by hand
  ([saulpatinojr/HCW-HybridCloudWorks#1386](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1386), here
  [pull request 19](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/pull/19)); that job stays as the second line of defence.

### Changed
- **Notes on the HCW Main Admin App now say it is also going on two App repositories.** On 2026-11-04 the owner
  chose to reuse the App for the lockfile workflow of `HCW-CloudCrawler_App` and `HCW-CloudAssessor_App`
  (HCW-CloudCrawler_App issue #70), so once it is installed there it covers six repositories, not four. The
  `core-update.yml` comment and `VALIDATION.md` (key rotation, where the App is installed and the accepted-risk note)
  now say so. Those two repositories use their own private key, so rotating this repository's key is unchanged.
  Comments and documentation only.
- **The engine-update workflow now keeps the GitHub App key away from the engine's code.** `.github/workflows/core-update.yml`
  checks for a newer engine release (`cloud-crawler-core`, from the App's GitHub Releases), moves the pin, tests this
  edition against it and opens a pull request. Until now all of that ran in one job, so the new engine's code (run by the
  tests) shared a runner with the step that later held the HCW Main Admin App token, and a compromised release could have
  changed the files or taken the token. It is now two jobs, the same split the Cloud Assessor and Network Eyes add-ons
  merged on 2026-10-31:
  - `bump` has no secret and a read-only `GITHUB_TOKEN` (given only to the step that reads the releases list, before any
    project code runs). It moves the pin, re-locks, runs lint and tests, and uploads `pyproject.toml`, `uv.lock` and the
    test outcome as an artifact (a file handed from one job to the next).
  - `pull-request` starts on a fresh runner and runs no project or engine code. It works out both tags again itself,
    regenerates the two files from its own clean checkout with `scripts/bump_core_pin.py` and `uv lock --no-build` (uv
    installed by version and sha256), checks that the new lock changes nothing but the engine, and refuses the artifact
    unless its two files are byte-identical to the ones it made and the outcome is exactly `success` or `failure`. A
    refusal resets the checkout and stops. Only then does it mint the App token (this repository only, Contents and Pull
    requests write) and open the pull request. The outcome chooses the label, the title, the body text and the
    not-compatible warning; auto-merge needs the repository variable `CORE_AUTOMERGE` to be `true` and waits for
    GitHub's required checks on the pull request (since the main-only entry under Fixed, it no longer reads the outcome
    at all).
  - The pin and the `CORE_METADATA` version line are now moved by `scripts/bump_core_pin.py`, an exact string replacement,
    instead of `sed`; both tags, and the pinned `CORE_REF`, must be `vMAJOR.MINOR.PATCH`. A manual probe run
    (`probe=true`) now runs no project code at all.
  - Tests: `tests/security/test_core_update_app_token.py` checks the two-job layout (it used to require exactly one job)
    and keeps every earlier guarantee; `tests/security/test_core_update_tag_shape.py` covers both jobs' tag checks;
    `tests/unit/test_bump_core_pin.py` runs the pull-request job's real apply step against good and tampered artifacts.
    The new layout has not run on GitHub yet (no newer engine release exists).
- Documentation only: the website integration guide now says the website's row is `available` (website pull request
  [1413](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1413), for website issue 1357) and gives the `v0.2.0` digest, the loopback port 18084 and the
  settings the lab host sets. The catalogue-row copy in the guide equals the website's new row field by field: the summary no
  longer says "or your Terraform" and the technology list no longer has `terraform`, because the engine this image runs does
  not read Terraform yet (restore both here and on the website when it does, [issue 29](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/29)); `capabilities` is `downloads` and
  `clipboard-write`, because the pane saves files and copies its report and never sends a `navigate` message. The
  environment table now shows the real `CC_FRAME_ANCESTORS` (it includes `'self'`) and `CC_MAX_STORE_MB`. `README.md` and
  `docs/website-integration/routes.md` no longer describe the row as waiting. Nothing in the application changes.
- The base image, and every file that names the Python line, moved from Python 3.14 to Python 3.15, the line the
  website moved to on 2026-10-31
  ([saulpatinojr/HCW-HybridCloudWorks#1386](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1386),
  [#1468](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1468)). The daily `base-update.yml` run refuses a
  move to another Python minor line on purpose (a person must decide), so since that day it has been red and the weekly
  `base-follows-website` job in `security.yml` has been red on `main`. This pull request is that person's decision, made
  by hand in one change: `BASE_IMAGE`, `BASE_DIGEST` and `BASE_PYTHON_VERSION` in `infrastructure/docker/versions.env`
  now read `python:3.15.2-slim-trixie`, its index digest and `3.15.2`; both `FROM` lines and every `python3.14`
  paths in `infrastructure/docker/Dockerfile` follow; `requires-python` in `pyproject.toml` is `>=3.15.2,<3.16` and
  `uv.lock` was rebuilt for it with uv 0.11.32 (the version `ci.yml` names), which replaced every `cp314` wheel with its
  `cp315` one and moved no package version; `.python-version`, the `uv python pin` in the `Makefile`, `PYTHON_VERSION`
  in `ci.yml`, the three `python-version: "3.14"` lines in `core-update.yml` and `security.yml`, `target-version` in
  `ruff.toml`, and the sentences in `CLAUDE.md`, `README.md`, `infrastructure/README.md`, `docs/operations/runbook.md`
  and `docs/whats-new-upstream.md` that named the line all say 3.15. Known limit, recorded in `VALIDATION.md`: the
  engine release this edition pins, `cloud-crawler-core` 0.1.0, declares `Requires-Python: <3.15,>=3.14.6`, so the
  image's `pip install --require-hashes` step refuses it on Python 3.15 and
  `test_wheel_accepts_every_python_the_project_allows` fails; both go green only once the App publishes an engine release
  whose range covers 3.15 and `core-update.yml` adopts it. No other check was weakened to get past that.
- **Terraform state and plan files are now read, not just recorded, once the engine is `cloud-crawler-core` 0.1.1**
  ([issue 29](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/29); engine work in App pull request
  [60](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/60)). Until now the lab accepted a `tf-state` or
  `tf-plan` upload, kept a fingerprint and told the visitor "this version does not read Terraform yet", so every claim
  about it stayed `unknown`. Engine 0.1.1 reads both through a provider-type table (hashicorp/azurerm resource types
  only): a type it knows becomes the same kind of resource a Resource Graph export gives, anything else is counted
  and never read, a value Terraform marks sensitive is withheld before anything reads it, and a property the document
  cannot answer (a tag only known after apply) is left out so the verdict is `unknown` with the reason named, never a
  guess. A plan is read as what Terraform would build, not what exists; the engine never lets a plan row replace a
  row of another kind. What changed here: the upload response marks a Terraform file `readByDetectors: true`, gives
  a note per kind and the engine's content-free `terraform` summary (counts and unmapped type names, no value from
  the document); `docs/api.md`, `README.md`, `samples/README.md` and the pane (`web/index.html`, `web/app.js`) say the
  engine reads Terraform; the four tests that assumed it did not are rewritten against small fictional Terraform
  documents (`tests/terraform_documents.py`), and a Terraform row now counts against the claims-times-resources cap
  like any other row. **The engine pin moved in the same pull request:** the App tagged `v0.1.1` on 2026-11-04, and
  `pyproject.toml` and `uv.lock` now name its release wheel (sha256 `45a5def5…`), so the suite runs against the
  released 0.1.1, not a local build (`VALIDATION.md`, `docs/whats-new-upstream.md`). The website row's `terraform` tag and "or your Terraform" summary come
  back with the next add-on release, in a pair of pull requests with the copy in
  `docs/website-integration/integration-guide.md`, as that guide says.
- **The lab no longer refuses a string with more than 16 `eyJ` in it** (`MAX_TOKEN_STARTS` in `inputs.py` is gone;
  App ticket [53](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/53), fixed in engine 0.1.1 by App pull
  requests [59](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/59) and
  [61](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/61)). The guard existed because the engine 0.1.0's
  secret-shape pattern took quadratic time on a long run of `eyJ`; the 0.1.1 pattern is linear, so the guard would
  only refuse honest uploads. `tests/security/test_upload_abuse.py` keeps the same hostile upload (40 rows of a 64 KB
  `eyJ` run) and now proves it is accepted in under three seconds with no thread stalled for half a second, instead
  of proving the refusal. The `too_complex` reason `token_shapes` no longer exists; the limits table in `docs/api.md`
  is updated. Needs engine 0.1.1 like the entry above.

### Fixed
- `core-update.yml`'s compatibility step ran `ruff && pytest` as one list under `set -e`, and bash does not exit on
  a failure inside such a list (only the last member counts), so any line added after it would run even when the
  lint had failed and the step would report whatever that line said. That is how the NetworkEyes add-on's first real
  bump was opened as `compatible` with a refused catalog (found and fixed there first,
  [its pull request 75](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/75)). Here the list was the
  step's last statement, so its status still failed the step and no bump was mislabelled; the shape is removed
  before that stops being true. Each check is now its own line, and
  `tests/security/test_core_update_app_token.py` runs the step with a stubbed `uv` that fails one check at a time
  and requires the step to fail. Refs saulpatinojr/HCW-MigrateOrchestrator_AddOn#50.
- `core-update.yml`'s two `setup-python` steps read `.python-version` (`python-version-file`) instead of carrying a
  literal copy of it. The `pull-request` job locks with `UV_PYTHON_DOWNLOADS=never`, so the interpreter installed must
  satisfy `.python-version` exactly; a literal copy drifted from the file (`3.14` against `3.14.6`) and the scheduled
  run failed with `No interpreter found` (run 41944145931). `tests/security/test_core_update_app_token.py` pins the
  file-read and keeps `BASE_PYTHON_VERSION` on the line `.python-version` names, inside `requires-python`.
- **The qlty check now runs the same ruff as the repository (0.17.3).** qlty (the code-quality service that posts
  the `qlty check` status on pull requests) ran its own default ruff, 0.14.6, because `.qlty/qlty.toml` named no
  version. That ruff cannot read a `ruff.toml` whose `target-version` is `py315`, so the move to Python 3.15
  (pull request #51) made every qlty run end with "Build errored". `.qlty/qlty.toml` now pins ruff to the version in
  `uv.lock`; move the two together when ruff is updated.
- `core-update.yml` now runs from `main` only, and auto-merge no longer listens to the `bump` job's report. These are
  two High findings from a review of the same two-job workflow in the MigrateOrchestrator add-on
  ([its pull request 57](https://github.com/saulpatinojr/HCW-MigrateOrchestrator_AddOn/pull/57#discussion_r4430793870));
  pull request 43 here merged before they were fixed.
  - Main only. A person with write access could start the workflow by hand on another branch
    (a manual run of `core-update.yml` with `--ref` set to any branch other
    than `main`), and the `pull-request` job would then run that branch's
    `scripts/bump_core_pin.py` before minting the App token. Now the first step of each job stops the run with an error
    that names the branch unless it was started on `refs/heads/main`, the `pull-request` job's `if:` also requires
    `main`, and both checkouts take the exact commit the run was started for (`github.sha`). `create-pull-request` is
    told `base: main`, which it needs when the checkout is a commit. The `bump` job has no job-level `if:` on purpose, so
    a refused run shows as failed rather than skipped.
  - Auto-merge. The outcome file comes from the job that ran upstream code, so a compromised release could rewrite it to
    `success`. Auto-merge now needs the repository variable `CORE_AUTOMERGE` to be `true`, a run that is not a probe,
    and the `pull-request` job's own byte-for-byte check; it never reads the outcome. GitHub merges only after the
    "Protect main" ruleset's required checks (`lint`, `test`, `image`, `pip-audit`, `secret-scan`,
    `dependency-review`) pass on the bump pull request itself. The outcome still picks the label, the title, the body
    text and the not-compatible warning, so when `CORE_AUTOMERGE` is `true` a `needs-adaptation` bump also has
    auto-merge turned on and merges once its checks pass (normally after someone fixes it on its branch); select
    **Disable auto-merge** on the pull request to hold one.
  - `tests/security/test_core_update_app_token.py` checks both guards. `VALIDATION.md` and the workflow's own comments
    now say the same: only a bump whose required checks pass merges, and the outcome picks only the label, the title,
    the body text and the not-compatible warning. Not run on GitHub yet; see `VALIDATION.md`.

- `core-update.yml` now refuses an upstream release tag that is not a plain version (`vMAJOR.MINOR.PATCH`, the only form the upstream release workflow publishes) or that spans more than one line. The tag is pasted into a `sed` command and into the step outputs, and GNU `sed` runs a shell command for a crafted tag such as `v9|;e…`, in the job that later holds the App token. A test now runs the guard's own lines against good and hostile tags. Found by an independent review of the same workflow in the Cloud Assessor add-on.

- Dependabot's Python (`uv`) update job should work again (issue [33](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/33);
  not yet proved live, see the end of this entry). Since the engine was pinned by the address of its release file
  ([pull request 15](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/pull/15)), every run of that job failed with
  `private_source_authentication_failure` and opened no pull request ([run of 2026-10-27](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/40499840932)).
  The cause, read from that run's log: to update a package, Dependabot asks uv to rebuild `uv.lock` (the file that records
  the exact version and checksum of every package); uv asks the engine's address for the engine's metadata, starting with a
  HEAD request (a request that only asks for a file's headers); GitHub redirects that address to a signed download link, and
  in Dependabot's run the signed link answered the HEAD with 401 (HTTP's "not authorised"); Dependabot's uv code turns an
  authentication-type uv error (401, 403, "unauthorized", "forbidden") into "private source" without checking. The
  repository the engine comes from is public, so nothing is private. `pyproject.toml` now carries the engine's dependency
  list itself (`[[tool.uv.dependency-metadata]]`, copied from the wheel, the Python package file), so uv 0.13.5 and later,
  which is what Dependabot ran, does not ask that address while rebuilding the lock. Older uv versions (0.12.0, and 0.11.32
  which CI pins) still download the wheel; they never sent the HEAD, so this does not matter to them. `uv.lock` records the
  entry in a new `[manifest]` block and nothing else in the lock changes; the image build's `uv export` output is
  byte-identical. `core-update.yml` moves the entry's version together with the pin. `tests/security/test_engine_adoption.py`
  fails if a package pinned by address has no such entry, if the lock does not record it, if the entry sets
  `requires-python` (Dependabot rewrites every `requires-python` in the lock to the project's), if the bump step stops
  moving the version before it locks, if the entry's version, dependency list or extras differ from the engine wheel that is
  installed (extras and URLs count: `pydantic[email]` is not `pydantic`, because the image installs the lock without
  resolving anything; a release that gains an extra passes once the entry lists it under `provides-extra`), if the engine's
  `Requires-Python` refuses a Python version that the project's `requires-python` allows, or if the engine depends on
  anything but a plain `pydantic` (that test now parses the requirements instead of splitting the text). So an upstream
  release that changes the engine's dependencies or Python range fails the bump pull request's compatibility check, and the
  runbook tells the maintainer to review any new dependency against the edition's rules first. Proof so
  far: locking from an empty cache with uv 0.13.5 and 0.13.6 sent a HEAD and a GET to the address before the change and
  nothing after it. Not proved: a Dependabot run on `main`; the next scheduled one is Monday 2026-11-02 06:00 UTC, or use
  "Check for updates" on the repository's Dependabot page (runbook, "Keeping Dependabot's Python updates working").

## [0.2.0] - 2026-10-26

The upload route: the lab can now read what a visitor uploads and check it with the engine (issue
[16](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/16)). This is the first release that carries it:
`0.1.0` was the lab skeleton with the engine adopted and had no upload route, so its pane's file picker was still
disabled. The version moves to `0.2.0` (a new minor version: routes and capabilities were added, nothing was removed or
renamed). `pyproject.toml`, `uv.lock`, `__version__` and `/api/health` all say `0.2.0`; publishing the image is the tag
`v0.2.0` (tracking issue [17](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/17)), which is the owner's call
and is not part of this change. The MCP server and the trusted-caller session API for the website's chat path are still
later releases.

### Added
- `POST /api/uploads`: a visitor sends one JSON request that holds the **evidence** (what is built: up to five Resource
  Graph exports, Terraform states or plans) and a **decision** (what they decided: claims about what should be true, in the
  App's `adr_create` shape). The lab runs the engine's own `ingest` and drift code and answers with the findings, review
  notes (the engine's review proposals), the decision kept as a draft decision record, and a report bundle that always
  includes `NOT-AN-AUDIT.md`. Reads and deletes use the owner token the answer shows once: `GET /api/uploads/{id}`,
  `GET /api/uploads/{id}/files/{report.md|report.json|NOT-AN-AUDIT.md}` and `DELETE /api/uploads/{id}`.
  `GET /api/samples/{name}` serves four fictional samples. The whole contract is in `docs/api.md` and ADR 0004.
- The order of checks keeps the existing promises: the client's rate limit, the content type and declared size, then
  **human verification before a byte of the body is read**, then the body under the 5 MB limit and a 30 second deadline,
  then parsing. With no secret the route answers `503` (fail closed); the local-only `CC_ALLOW_NO_TURNSTILE=1` still works
  only when no secret is set. Verification runs off the event loop, and so does the engine work, so `/api/health` keeps
  answering during a big upload. The rate limit's client is the peer address, or behind the lab host's proxy the first
  `X-Forwarded-For` entry when it is an IP address (an IPv6 client counts as its /64).
- Parser safety: strict UTF-8 JSON only (NaN, Infinity and lone surrogates refused); a bracket count before parsing and a
  walk without recursion afterwards bound depth (64), objects and arrays (100,000), values (1 million) and one string
  (65,536 characters, and no more than 16 `eyJ` in it, because the engine's secret-shape pattern is quadratic on a string
  of nothing else; the engine should fix its pattern upstream, [App issue 53](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/53)); the decision part of the request gets a size budget before
  pydantic validates it (pydantic writes an error per bad entry: 250,000 measured 1.3 GB); a row may carry at most 100 tags
  and 100 zones; archives,
  YAML and every non-JSON content type are refused and never opened; the source has no way to write a file, run a program
  or load code (a test reads it to prove that).
- Limits: 5,000 rows across all files (the engine counts Resource Graph rows, the lab counts Terraform entries), 20 claims,
  and **claims times resources at most 25,000**, because the engine holds every answer while it works. Results are held in
  memory only: 200 at most, 64 MB in all (`CC_MAX_STORE_MB`, oldest first; one client may hold a tenth of the results and a
  quarter of the bytes and loses its own oldest first), 120 minutes each, swept every minute and emptied at shutdown. No
  temporary directory, because nothing is written to disk. At most four uploads are held in memory at once (counted before
  the body is read), and the evaluations run in threads of their own, whose slot is given back only when the thread ends.
- Owner-token isolation for results: random ids, a random owner token kept only as a SHA-256, constant-time comparison, and
  the same `404` for a wrong id, a wrong token and an expired result.
- Results stay small: a result lists at most 1,000 findings (contradicted first, then unknown, then supported), counts the
  not-applicable ones, says what it left out, and shortens echoed values, so a 5 MB upload cannot become tens of megabytes
  held for two hours.
- The Markdown report is safe to open elsewhere. `report.md` carries text its readers did not write: a resource name,
  a tag value, a location, a claim's statement, the decision's title. Each of those is now written with the characters
  Markdown and HTML read replaced by entities (`|`, `<`, `>`, a backtick, square brackets, a backslash) and every
  control character, newlines included, replaced by a space, so a value cannot start a heading, draw an image whose
  address is a tracking beacon, add a `<script>` or split a table row. The JSON report keeps the original text,
  quoted. It is a translation table, not a pattern: nothing in the lab runs a regular expression over what a visitor
  sent. Found by a second independent security review (`tests/security/test_report_markdown.py`).
- Content-free logs and errors: log lines carry counts and fixed words only (a refusal by code and status, an unexpected
  failure by its exception class and never its message), and error bodies name field paths and positions, never a value the
  visitor sent. New log words (`upload_rejected`, `upload_failed`, `too_complex`, `too_many_findings`, `invalid_decision`,
  `result_too_large`, `request_timeout`, `deleted`, `expired`, `evicted`) are added to the lab's own list.
- `infrastructure/docker/smoke.py`, run inside the built image by `ci.yml` and `publish-images.yml` (in a read-only
  container with the lab host's memory and process limits): the pane, the four samples and an upload from start to finish.
  The image copies only `samples/*.json`, root-owned, to `/app/samples`.
- The pane: the file picker is enabled (several files at once, a drop zone), a decision chooser (starter, two samples or the
  visitor's own file), a "Use the sample export" button, the human-verification widget, and the result: summary cards, the
  per-claim table, findings with a filter, review notes, the draft decision record, the `NOT-AN-AUDIT` note, download and
  copy buttons and a "Delete my result now" button. The old text that said uploads open with the App's first release is gone.
- `edition.py` `CAPABILITIES` gains `upload-evidence`, `drift-findings`, `draft-decision-record`, `review-proposals`,
  `report-markdown`, `report-json`, `not-an-audit`, `sample-data` and `delete-now` (only added; `health` and `pane` stay
  first).
- Samples: `samples/` now holds the App's fictional export and two decisions (copied unchanged) and a new generic
  `decision-starter.json`; `samples/README.md` explains them and the decision file format. The image copies `samples/` to
  `/app/samples` (`CC_SAMPLES_DIR`), only the four `*.json` files, root-owned.
- Tests: the upload API, the bounded reader, the decision and evidence checks, the store, the pane's static contract, the
  hardening suite (content-free logs, no disk writes, hostile documents, memory bounds) and an acceptance test that holds the
  lab to the App's golden verdicts on the sample estate.
- Gate-order tests found by mutation checks (`tests/security/test_upload_gate_order.py`): an upload that declares it
  is too large does not spend the visitor's one-use verification; every refusal the application can raise is a word
  the log knows; an owner token longer than the header allows is never looked up.
- ADR 0004 (`docs/adr/0004-the-upload-route.md`) and `docs/api.md`.

### Changed
- `docs/website-integration/` (guide and routes) and `README.md` say the upload route exists and what is still later;
  `docs/whats-new-upstream.md` marks item 5 of the first adoption as done; `VALIDATION.md` records the run.
- `tests/security/test_edition_boundary.py` asserts the new route list and that the one outbound call (human verification) is
  imported by the upload route only.
- `security/limits.py`: `read_body` takes a deadline, answers a client that disconnects with a handled refusal, and the
  declared-length check can run before verification. `security/turnstile.py` treats a null `error-codes` as an empty list.
- `docker-compose.yml`: `memswap_limit: 512m` and a sized, `noexec` `/tmp` (the lab writes nothing there).
- The pane's delete button asks twice on the button itself (a framed page may not be allowed to open a dialog) and reports
  "deleted" only when the lab says it was.

- The lab image states its open-source licence in the form registries and scanners read.
  `infrastructure/docker/Dockerfile` sets `org.opencontainers.image.licenses="MIT"` on the final stage (the SPDX id
  of `LICENSE`, the MIT License). The `image` job in `ci.yml` fails when the built image lacks the label or `LICENSE`
  stops being MIT, and the pre-publish check in `publish-images.yml` fails when the image about to be pushed lacks it.
  The `labels:` input of `publish-images.yml` must not set this label: it would override the Dockerfile's. The image
  tags on Docker Hub on 2026-10-26 (`v0.1.0` and `v0.1.0-rc.1`) were built without the
  label and are not changed; the label reaches Docker Hub with the next tagged release.
- `core-update.yml` opens its bump pull request with a short-lived GitHub App token (`actions/create-github-app-token`, pinned to v3.3.0; the HCW Main Admin App, installed on this repository: its client ID is the repository variable `HCW_MAIN_ADMIN_CLIENT_ID`, which is not a secret, and its private key is the repository secret `HCW_MAIN_ADMIN_PRIVATE_KEY`, which is never printed; the job no longer runs in an environment) instead of `GITHUB_TOKEN`. The token step names this repository (`repositories: ${{ github.repository }}`) and sets no `owner`, so even an empty value could only fall back to this repository, never to every repository the App is installed on. Why: a pull request opened with `GITHUB_TOKEN` starts no workflow, so the required checks of the `Protect main` ruleset would never run on it and it could not merge. The token is minted for this repository only, with Contents and Pull requests write, after the compatibility check and just before the pull request is opened; `GITHUB_TOKEN` is now `contents: read` only. Because the App's pull request starts this edition's own CI, the "do not trigger other workflows" comment is gone; the compatibility check in the run still decides the label (since the main-only entry under Fixed, it no longer decides whether auto-merge is requested). Turning on auto-merge no longer fails the run when the repository setting "Allow auto-merge" is off (it was off here on 2026-10-26 and is on now); it warns and leaves the pull request to merge by hand. A manual run with `probe=true` mints the token, makes a read-only call and lists the repositories the token covers (the run fails unless that is this repository only), and opens no pull request and asks for no auto-merge even when a newer release exists, to prove the credential while the pin is already at the latest release and no pull request would open. `tests/security/test_core_update_app_token.py` pins all of it (no `GITHUB_TOKEN` passed to `create-pull-request`, the token step first, the HCW Main Admin variable and secret, the token limited to this repository, exactly the two permissions, SHA pins, and none of the old credential names left). To rotate the key, generate a new private key on the settings page of the App (https://github.com/settings/apps), replace the repository secret `HCW_MAIN_ADMIN_PRIVATE_KEY` in every repository that holds the key (this one: https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/settings/secrets/actions; the App is installed on the four add-on repositories, so check the other three), then delete the old key on the settings page of the App. The settings page can hold several keys, so a separate key per repository lets you revoke one without touching the others.

### Not in this change
- Reading Terraform. The engine (0.1.0) records a Terraform state or plan and its claims stay `unknown`; the response and
  the pane say so. Reading it belongs upstream, in the engine ([App issue 54](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/54)).
- The MCP server surface, the trusted-caller session API, CSV uploads, and any change to the website's catalogue row.

## [0.1.0] - 2026-10-26

The first release that is not a release candidate. It is the lab application skeleton with the engine
(`cloud-crawler-core` 0.1.0) adopted from the App; it has no upload route yet (issue
[16](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/16)), so the pane's file picker is still disabled.
The version stays `0.1.0` on purpose: `0.1.0-rc.1` sorts before `0.1.0` in Semantic Versioning, nothing was ever
released as `0.1.0`, and the tag, `pyproject.toml`, `__version__` and `/api/health` already agree on that number. A
higher number would claim features that are not here, and a pushed `v*` tag can never be moved or deleted. Publishing
the image is the tag `v0.1.0` (tracking issue [17](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/17)).

- `publish-images.yml` only pushes when it runs on a `v*` tag. A manual run (`workflow_dispatch`) used to reach the push
  step as soon as `DOCKERHUB_ENABLED` was `true`, and then fail at the registry login, because the Docker connection
  trusts tags only. A manual run now builds the image, proves the edition boundary inside it and scans it, then skips
  the push with a notice. That makes a manual run a real dry run.
- The base image digest follows the website's current pin again (`python:3.14.8-slim-trixie@sha256:fbecd461...`, same tag, newer build; `versions.env` and both `FROM` lines). The website rebuilt on it on 2026-10-21; `security.yml`'s `base-follows-website` job, which runs on `main` only, had been red on `main` since at least 2026-10-25 because of it. The first real image is built on the current base.
- The engine is adopted: `cloud-crawler-core` 0.1.0, the wheel attached to the App's release `v0.1.0` (2026-10-26), is now a dependency. `pyproject.toml` pins it by release-asset URL on the one `# CORE_REF v0.1.0` line that `core-update.yml` rewrites, and `uv.lock` records the wheel's sha256 (`25a7abfcec50b0f85cb427145a1fd7fb57898bd09cfc3483edad8a042e5e7be3`, the hash of a fresh download, equal to GitHub's digest for the asset; the wheel's build provenance verifies with `gh attestation verify`). The image build's `pip install --require-hashes` verifies it like every other file. `core-update.yml` is no longer inert: it now compares that line with the App's latest release.
- `[tool.hatch.metadata] allow-direct-references = true` in `pyproject.toml`. The build tool refuses a dependency written as a URL without it, which the plan for the first adoption did not mention. It affects only this project's own wheel, which is never published.
- `security/redaction.py` is no longer a copy of the engine's module. The copy had drifted (the engine's list of words allowed in logs does not contain ten words only the lab logs). It now re-exports the engine's `scrub`, `VisitorDataError` and log guard and adds those ten words (`LAB_ONLY_WORDS`); the guard still runs the engine's own check on everything else. The engine also redacts more than the copy did (shared access keys and private-key headers).
- `security.yml`: the `pip-audit` job leaves the engine out of the list it audits (`uv export --no-emit-package cloud-crawler-core`). The engine is first-party and not on PyPI, so `pip-audit --strict` failed with "Dependency not found on PyPI" on the first adoption pull request. Everything else in the image's runtime set is still audited with `--strict`, and the engine is still installed from the App release with its hash checked.
- `tests/security/test_engine_adoption.py` (new): the pin line has the shape the update workflow rewrites, the installed engine is the pinned version, the lock holds the wheel URL and a sha256, the engine's installed source imports no cloud SDK and nothing that opens a connection, it depends on pydantic only, and the lab's extra log words never overlap the engine's list.
- `docs/whats-new-upstream.md`, `README.md`, `VALIDATION.md`, ADR 0001 and `samples/README.md` say the engine is adopted and what is still not built (the upload route, the MCP server and the trusted-caller session API). `CAPABILITIES` is unchanged (`health`, `pane`): it lists only what exists.
- The lab image repository on Docker Hub is renamed from `hybridcloudworks/hcw-addon-cloud-crawler` to `hybridcloudworks/img-cc-lab-addon` (owner naming convention `img-<short name>-<job>-<type>`, 2026-10-25), and its tag is now the full release tag (`v0.1.0`, not `0.1.0`). `publish-images.yml` (`IMAGE`, the tag, the image title label), the local `:dev` build tag, the README and the deployment and integration documents follow. The container name on the lab host (`hcw-addon-cloud-crawler`) is **not** changed: the website's host role owns it. Nothing is published by this change; the next `v*` tag pushes to the new name once the Docker OIDC connection allows it (the header comment of `.github/workflows/publish-images.yml` lists the two repository variables).
- Hardening: the last step of `publish-images.yml` printed the release version straight into a shell command (`echo "image_tag: ${{ steps.version.outputs.version }}"`). The version comes from the pushed tag's name, so a crafted tag name could inject a command. It now reaches the shell through the environment variable `IMAGE_TAG` and is printed as `"${IMAGE_TAG}"`. This was already present before the rename; only people with write access can push tags.

### Added
- `.github/workflows/guide-drift.yml` switches on the website's check that this repository's integration guide still says what the website says (website issue saulpatinojr/HCW-HybridCloudWorks#1356). It calls a reusable workflow (a workflow that another repository can call, like a function) from the website repository, pinned to a full commit, and compares the catalogue row pasted into `docs/website-integration/integration-guide.md` with the website's row for `cloud-crawler`, field by field. It runs on pull requests that touch the guide or this workflow, every Monday at 06:35 UTC and on demand. It holds no secret and has `contents: read` only. To switch it off, delete the file. How to read a failure: https://github.com/saulpatinojr/HCW-HybridCloudWorks/blob/main/docs/runbooks/addon-guide-drift.md
- `docs/whats-new-upstream.md`: two new entries (App pull requests 33 and 34) and a refreshed "Current upstream state". Neither reaches this repository's code: the App's Microsoft Entra sign-in is in its own host, and its engine is unchanged since commit `4ba5add`. Written because the App's `CLAUDE.md` asks that a tool-schema change (`actorId` now optional in three App tools) is recorded here in the same change set.

- `docs/website-integration/` (`integration-guide.md`, `routes.md`): how the website shows this AddOn, written from this
  repository's README, ADR 0003 and `.env.example` and from the website's real catalogue row. The other three AddOns have
  such a guide; this one did not, and the website had no row for it at all until website pull request #1351 (merge commit
  `e4e53807`, 2026-10-24) introduced Cloud Crawler as a `coming` row. The guide says what exists on each side today (the row,
  the registry entry, the route and the explainer page; no `group_vars` row, no port, no setting, no frame-src entry, no
  image), what flipping the row takes, and which questions are open (the pane's capabilities, website issue #1354; whether
  the site passes its theme, #1353). The row in it is a copy of the website's, injected by a script that then compared
  every one of its 14 fields with the website's file: 0 differ. It names its source commit because pasted rows in the
  other AddOns' guides had drifted.

- `.github/dependabot.yml` groups `pydantic` and `pydantic-core` so they arrive in one pull request. pydantic requires one exact `pydantic-core`, so a `pydantic-core` bump on its own cannot resolve; the same failure closed the App repository's Dependabot pull requests.

- `docs/whats-new-upstream.md`: the memory file about the upstream App (`HCW-CloudCrawler_App`): its current state (no tag and no release yet), what
  changed there and whether it reaches this repository, the steps of the first engine adoption (the first `CORE_REF` line is added by hand), the App's
  decisions, and the open App tickets that matter here. `CLAUDE.md` points to it.
- `CLAUDE.md`: the owner-communication section (plain language, numbered steps, answerable questions, exact values with descriptions, no secrets in chat,
  links, honest status) that the App and its sibling repositories carry.

### Changed

- README: the engine move is ADR 0002 in the App (it said ADR 0001), and it says that the App has not released yet.
- `VALIDATION.md` records that `core-update.yml` stays inert until the first `CORE_REF` line is added by hand.
- `CLAUDE.md`: the App has now published its own ADRs (0001 to 0003), so the ADR rule says they are cited from `docs/whats-new-upstream.md`.

- Repository created from the template and initialised for the Python stack
  (CodeOwners, Dependabot for GitHub Actions and uv, CodeQL for Python and
  Actions, Qlty with ruff and bandit); MIT license; `SECURITY.md` support
  policy and private reporting channel filled in.
- The lab application skeleton `src/cloud_crawler_lab` (0.1.0): settings
  with the `CC_` prefix and bounded numeric values; the edition boundary
  (`edition.py`: refusal under identity and credential variables, refusal of
  an importable cloud SDK, an import guard; `python -m cloud_crawler_lab`
  exits 3 with one scrubbed line); the error envelope; exact-origin CORS;
  security headers with configurable `frame-ancestors`; the body cap, the
  token bucket and the concurrency bound; the human-verification client
  (action `cloud-crawler-upload`); the content-free log writer with its
  redaction guard (a copy of the engine's module until the engine is
  adopted); a flat `GET /api/health` with `id`, `version`, `edition`,
  `capabilities`, `asOf`, `siteOrigins`, `turnstile`, `azureConnectivity` and
  `limits`; a catch-all `/api/*` answering 404 or 405 in the envelope; the
  pane served from `web/` with path containment.
- The pane shell (`web/`): posts `{type:'hcw-addon', id:'cloud-crawler',
  state}` to the published site origins only, honours `?theme=dark|light`,
  carries the "Not production" and "no cloud connectivity by design" labels,
  and explains that uploads open with the App's first release; the file
  picker is present and disabled.
- Tests: unit (config, edition, API, security modules), security (edition
  boundary including a fresh-process refusal and an AST walk for outbound
  imports; no secrets and no non-placeholder GUIDs; content-free logs; no
  vendor names in visitor-facing text) and contract (health shape, version,
  pane protocol); 85 percent coverage gate.
- The hardened lab image (`infrastructure/docker/Dockerfile`: two stages on
  the website's base digest, `uv export --frozen` into `pip
  --require-hashes`, no pip at runtime, uid 10001, `HEALTHCHECK`), its
  `versions.env`, a hardened local `docker-compose.yml`, and the workflows
  `ci.yml` (lint, lock and digest checks, image build with the boundary
  proved inside it, tests), `security.yml` (gitleaks, pip-audit, weekly
  base-pin check), `publish-images.yml` (tag-driven, Trivy, provenance, SBOM,
  attestation, gated on `DOCKERHUB_ENABLED`) and `core-update.yml` (adopts
  `cloud-crawler-core` releases from `HCW-CloudCrawler_App`; inert until the
  first one).
- `CLAUDE.md`, ADRs 0001 (the lab edition never calls Azure; the engine is
  adopted from the App), 0002 (one skeleton shared with the Cloud Assessor
  AddOn) and 0003 (runs on the lab host by digest), `VALIDATION.md`,
  `.env.example`, `samples/README.md`, `infrastructure/README.md`.

### Changed

### Fixed

### Security
