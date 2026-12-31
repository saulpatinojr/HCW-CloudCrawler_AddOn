# Validation

What was executed for this edition and what was not, per run. "Here" is the authoring container (no Docker daemon;
PyPI reachable through a proxy). Dates are the run date.

## Run 2026-10-21 (0.1.0 skeleton, initial)

Toolchain: Python 3.14.6 (`uv python install 3.14`; `.python-version` 3.14.6), uv 0.11.32. Resolved pins: fastapi
0.143.0, uvicorn 0.54.0, pydantic 2.14.1 (pydantic-core 2.50.1, starlette 1.9.0, anyio 4.15.1, h11 0.16.0, click
8.5.0, idna 3.20, annotated-types 0.8.0, annotated-doc 0.0.5, opentelemetry-api 1.45.1, typing-extensions 4.16.0,
typing-inspection 0.4.4); dev pytest 9.1.1, pytest-cov 7.1.0, ruff 0.17.0, httpx 0.28.1, pip-audit 2.10.1; build
hatchling 1.32.4. `uv.lock` is committed; 14 third-party runtime packages, none Azure. There is no engine yet: the
`cloud-crawler-core` wheel is adopted from `HCW-CloudCrawler_App` at its first release (ADR 0001).

| Check | Executed here | Result |
|---|---|---|
| `uv sync --all-packages` | yes | 51 packages resolved and installed |
| `uv run ruff check . && uv run ruff format --check .` | yes | clean (44 files) |
| `uv run pytest -q --cov=src --cov-report=term-missing --cov-fail-under=85` | yes | 62 tests passed; coverage 95% (481 statements, 23 missed; gate 85). `__main__.py` is covered only by its subprocess tests, which coverage does not trace |
| `uv run pytest tests/security tests/contract -q` | yes | 20 passed (edition boundary incl. fresh-process refusal and the no-outbound-import walk, no secrets and no real identifiers, content-free logs, health shape and pane protocol) |
| Live server: `CC_ALLOW_NO_TURNSTILE=1 PORT=8099 CC_SITE_ORIGINS=https://hybridcloudworks.com uv run python -m cloud_crawler_lab`, then `GET /api/health`, `GET /`, `GET /api/nothing`, `POST /api/health` | yes | health 200 `ok:true id:cloud-crawler version:0.1.0 edition:lab capabilities:[health,pane] azureConnectivity:disabled-by-design`, headers `X-Addon-Id`, `X-Addon-Version`, CSP with `frame-ancestors 'none'`, `X-Frame-Options: DENY`, `Cache-Control: no-store`; index 200 `text/html`; 404 and 405 in the error envelope. Log lines: `startup`, `turnstile_disabled` (warning), `shutdown`; counts, flags and event names only |
| `IDENTITY_ENDPOINT=http://169.254.169.254 uv run python -c "import cloud_crawler_lab.app"` | yes | exit 1 with `EditionBoundaryError: refusing to start: identity environment present (IDENTITY_ENDPOINT)`; `python -m cloud_crawler_lab` under `MSI_ENDPOINT` exits 3 with one scrubbed `startup_refused` line |
| `uv export --frozen … \| uv run pip-audit -r … --strict` | yes | no known vulnerabilities (14 packages) |
| `uv lock --check` | yes | lock current with `pyproject.toml` |
| `versions.env` vs every `FROM` | locally by the same shell logic as `ci.yml` | both `FROM` lines equal `BASE_IMAGE@BASE_DIGEST` |
| Docker image build (`infrastructure/docker/Dockerfile`) | **no**, CI only | no daemon here; `ci.yml` builds the image on every pull request and proves `import azure` fails, the container exits under `IDENTITY_ENDPOINT` and runs as uid 10001; `publish-images.yml` repeats that, runs the hardened health check, scans with Trivy, and pushes only when `DOCKERHUB_ENABLED` is `true` |
| Trivy scan, SBOM, provenance, attestation | **no**, CI only | as above |
| uv image digest in the Dockerfile vs `UV_VERSION` | **no**, CI only | `ci.yml` resolves the digest from the registry; the Dockerfile carries the digest the Cloud Assessor AddOn verified for 0.11.32 |
| Human verification against the real siteverify endpoint | **no** | mocked in `tests/unit/test_security_modules.py`; no upload route exists yet, so the verifier is not wired to a request |
| Lab-host deployment, reverse-proxy route, website pane, catalogue row | **no** | owner steps and a website pull request once a digest exists; the row does not exist yet |
| CodeQL, gitleaks, dependency review, Qlty, CodeRabbit | **no**, CI only | `codeql.yml`, `dependency-review.yml` (template), `security.yml`; the review apps are connected by the owner (`docs/TEMPLATE.md` step 2 of the template, now removed) |

## Run 2026-10-26 (engine `v0.1.0` adopted)

Toolchain: Python 3.14.6, uv 0.12.0 locally for `uv sync` and `uv run`; `uv lock` was run with uv 0.11.32 (the version CI
pins) and `uv lock --check` passes with it. Windows host, so the container checks used Docker Desktop (context
`desktop-linux`, local).

| Check | Executed here | Result |
|---|---|---|
| Release asset hash | yes | `sha256sum` of a fresh `gh release download` of `cloud_crawler_core-0.1.0-py3-none-any.whl` is `25a7abfcec50b0f85cb427145a1fd7fb57898bd09cfc3483edad8a042e5e7be3`, equal to GitHub's digest for the asset and to the hash in `uv.lock` |
| `gh attestation verify <wheel> --repo saulpatinojr/HCW-CloudCrawler_App` | yes | exit 0; signed by `publish-core.yml` at `refs/tags/v0.1.0` (commit `8142b69`), SLSA provenance v1; the same file is also attested from three runs on `main` (rehearsals); a CycloneDX attestation exists against the wheel |
| `uv lock`, `uv lock --check` (uv 0.11.32) | yes | adds `cloud-crawler-core` 0.1.0 with the sha256 above; current |
| `uv sync --all-packages` | yes | needed `[tool.hatch.metadata] allow-direct-references = true` (hatchling refuses a URL dependency otherwise) |
| `uv run ruff check . && uv run ruff format --check .` | yes | clean (47 files) |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 70 passed; coverage 95% (includes the new `tests/security/test_engine_adoption.py`: the pin shape, the installed version, the sha256 in the lock, the engine's imports, the log-word guard) |
| `docker build` of the lab image, then in disposable containers: `import cloud_crawler_core` works, `import azure` and `import msal` fail, the image refuses to start under `IDENTITY_ENDPOINT`, uid 10001, the read-only/cap-drop run answers `/api/health` 200 (`capabilities: [health, pane]`, `azureConnectivity: disabled-by-design`) | yes, local | all as listed; the task image was removed afterwards |
| `uv export ... --no-emit-package cloud-crawler-core` then `pip-audit --strict` (what `security.yml` now runs) | yes | no known vulnerabilities in the 14 third-party packages; with the engine left in, `pip-audit --strict` fails ("not found on PyPI"), which is how CI showed it on the pull request |
| Trivy scan, SBOM, provenance and attestation of the image, the push | **no**, CI only | `publish-images.yml` on a tag |
| CodeQL, gitleaks, dependency review, CodeRabbit | **no**, CI only | run on the pull request |

## Run 2026-10-26 (release 0.1.0 prepared; publish dry run)

| Check | Executed here | Result |
|---|---|---|
| `gh workflow run publish-images.yml --ref release/v0.1.0` (manual run, [run 40268798058](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/40268798058)) | yes, in CI | success: the image built with the engine in it, the in-image boundary checks passed (`import azure` and `import msal` fail, no pip, uid 10001, refuses an identity endpoint, hardened health check answers), Trivy (HIGH/CRITICAL, fixed only) passed, and the push, provenance, SBOM and attestation steps were **skipped** with a notice that the ref is not a `v*` tag |
| Push, provenance, SBOM and SLSA attestation of the image, and the image digest | **no** | only a `v*` tag can push (the Docker connection trusts tags only); this is the tag `v0.1.0` in issue [17](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/17) |
| `guide-drift.yml` on `main` before this change | yes, in CI | success, 12 fields compared ([run 40267695699](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/40267695699)); this change edits the guide's prose only, not the catalogue-row copy |

## Run 2026-10-26 (the upload route, issue 16)

Toolchain: Python 3.14.6, uv 0.12.0 locally (CI uses uv 0.11.32). Windows host with Docker Desktop (context `desktop-linux`,
local engine). Local container runs used a task-specific tag (`img-cc-lab-addon:task-upload-route`) and disposable containers
(`--rm`, loopback ports only), all removed afterwards. "CI" means a manual run on the branch before the pull request; none of
those runs can push an image.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv run ruff check . && uv run ruff format --check .` | yes | clean (66 files) |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes, and in CI | **284 passed, coverage 97.54%** (gate 85). 71 tests were there before; 209 are in the new or rewritten modules: the upload API, the bounded reader, the decision and evidence checks, the store, the pane's static contract, the hardening and abuse suites and the acceptance test |
| The new tests against the old source (`origin/main` in a scratch checkout, new tests copied in) | yes | the 8 new test modules cannot be imported (the modules do not exist); of the other 91 tests, 26 fail (the route list, the capability list, the pane, the acceptance verdicts, the settings) and 65 pass |
| Acceptance: the App's golden verdicts for the sample estate through the upload route | yes | the same verdict for every resource as the App's own acceptance tests (`tests/acceptance/golden/`, copied unchanged): supported 3, contradicted 2, unknown 0, not applicable 8, score 60.0, coverage 1.0 for the zone-redundancy decision; all six detectors of the wave-one baseline |
| `uv lock --check`; `uv export ... --no-emit-package cloud-crawler-core \| pip-audit --strict` (as `security.yml`) | yes | lock current; no known vulnerabilities |
| hadolint (the image `ghcr.io/hadolint/hadolint` already on this machine, by id) on the Dockerfile | yes | exit 0, before and after the change. No workflow runs hadolint (CodeRabbit does) |
| actionlint (image already on this machine) on `ci.yml` and `publish-images.yml`, shellcheck off | yes | no finding except the repository-wide runner label `ubuntu-26.04` that this older actionlint does not know; `bash -n` on the two edited steps is clean |
| `docker build` of the lab image; in-image boundary checks as in `ci.yml` | yes, local | `import azure` and `import msal` fail, `cloud_crawler_core` 0.1.0 imports, the image refuses to start under `IDENTITY_ENDPOINT`, uid 10001, no pip; `/app/samples` holds the four JSON files, root-owned |
| `infrastructure/docker/smoke.py` run inside a hardened container (`--read-only`, no tmpfs, `--cap-drop ALL`, `no-new-privileges`, `--memory 512m --memory-swap 512m --pids-limit 256 --cpus 1`) | yes, local and in CI | every check `ok` (health with the new capabilities, the pane, the four samples, `README.md` 404, an upload of the sample, the owner reads it, anyone else 404, `NOT-AN-AUDIT.md`, delete, gone); `OOMKilled=false`; the container's log lines are counts and fixed words (zero matches for `hcw-sample`, a GUID, the owner token or a region) |
| Abuse run against that container (script not committed): 5 MB of empty arrays, deep nesting, 5 MB + 1 byte, a zip, a YAML content type, a 4.5 MB / 5,000-row / 5-claim upload (25,000 findings), three of those at once while `/api/health` is polled | yes, local | refused in 0.05 s with `too_complex` (422), 422, 413, 400, 415; the big upload answers 201 in 1.4 s with 1,000 findings listed of 25,000 and exact counts; with three at once one waited and was answered 503 politely, the other two 201; `/api/health` answered 200 in 0.01 to 0.12 s throughout; **peak memory 269 MiB of 512 MiB**; healthy afterwards |
| Memory of one evaluation by shape (`tracemalloc`, in process) | yes | 25,000 findings: 120 MB; the worst accepted shape (one row with 95,000 tiny objects): 55 MB (the first version accepted 385,000 of them and used 229 MB per evaluation, found by the security review); 600 strings of 8 KB: 15 MB |
| Real browser (Playwright with its Chromium, from the website repository's `node_modules`, headless; script not committed) against a local lab | yes, local | **34 of 34 checks pass**: the sample flow end to end (summary cards, the not-an-audit line and its full text, findings with a filter, review notes, the draft decision record, the report), Markdown and JSON downloads, two-click delete, own files and a decision file, a Terraform plan listed with the not-read note, bad files refused in the browser, a lab refusal explained by claim position, no horizontal scroll at 390 px, and the pane inside a sandboxed frame (`allow-scripts allow-same-origin allow-forms`, no `allow-modals`) posting `loading, ready, working, ready` to the site origin only, with delete working there and no console errors |
| The human-verification widget with the vendor's public test keys, local lab | yes, local | the verification script loads under the lab's CSP, the widget delivers a token and the pane enables the button, and the lab calls the verification endpoint with the test secret and enforces the result (`403`, code `action-mismatch`: the test keys do not echo the action `cloud-crawler-upload`, so a successful verification is **not** shown) |
| `gh workflow run ci.yml`, `publish-images.yml`, `guide-drift.yml` on the branch | yes, in CI | all three succeed: [ci](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/40276688270) (lint, test with 284 passed and 97.54%, image with the round trip), [publish-images dry run](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/40276690648) (build, boundary checks, the round trip, Trivy HIGH/CRITICAL fixed-only, push skipped because the ref is not a `v*` tag), [guide drift](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/40276693238) (12 fields compared, in step) |
| Independent security review (`python-security-reviewer`, read-only) and container review (`container-security-reviewer`, read-only) | yes | first pass: 1 blocker, 3 high, 3 medium, 5 low findings and a list of suggestions, all addressed or recorded below; second pass after the fixes is recorded in the pull request |
| Real human verification (a site key and secret of the lab host), the lab host and its proxy, the website's frame, a real estate's export | **no** | owner steps and the website's pull request; nothing here proves them |

What the security review found and what was done (full detail in the pull request): a validation-error amplification
(250,000 bad entries in a 4 MB decision built 1.3 GB of pydantic errors: fixed with a size budget before validation and by
dropping the input from the errors), a quadratic pattern in the engine's secret redaction (1 to 3 s per 64 KB string of
`eyJ` repeats: mitigated by refusing more than 16 `eyJ` in a string, engine fix is [App issue 53](https://github.com/saulpatinojr/HCW-CloudCrawler_App/issues/53)), memory (documents of
hundreds of thousands of tiny objects: bounds lowered, uploads in memory capped at four before the body is read,
evaluations on their own threads), one client evicting everyone's results (per-client share), a pane delete that needed a
dialog a sandboxed frame may not open (two-click button), a null claim parameter that became a 500, a client disconnect
that was an unhandled error, a cancelled request that released its evaluation slot early, and the rate-limit key
(X-Forwarded-For is now used only when it is an IP address; the lab host's Caddy ignores an incoming value by default).

## Run 2026-10-26 (the upload route: an independent second check)

A second implementation of the same issue, written in parallel and never pushed, was reviewed by an independent read-only
security reviewer. Its findings were turned into hostile inputs and sent to this route, which was then mutation-checked.
Same toolchain as the run above; the in-process runs used the repository's own environment, so no second one was built.

| Check | Executed here | Result |
| --- | --- | --- |
| The review's hostile inputs sent to `POST /api/uploads` in process: 81 KB and 2 MB of `eyJ` in a tag, a 4 MB tag value read by 10 claims, an 8,500-entry scope list, 5,000 rows with 5 claims, 600,000 empty rows, NaN, nesting 3,000 deep | yes, local | the first seven are refused in under 0.1 s with `too_complex` (422) or `invalid_request` (400) and at most 16 MB; the 5,000-row upload is accepted in 2.5 s with a peak of 83 MB. The first draft of the parallel implementation took 2.1 s, 485 MB and 45 s on three of them |
| Text from the export in `report.md` (a newline then `# heading`, an image link, `<script>`, `<img>`, a pipe, a backtick, in a location, an id, a decision title and a claim statement) | yes | **found a gap**: all five markers were present raw in `report.md`. Fixed (`markdown_text`); `tests/security/test_report_markdown.py` holds it and `report.json` still keeps the text |
| Mutation checks: 26 deliberate breaks of the source (verification skipped, fail-closed removed, owner token not compared, expiry never applied, declared size not refused before verification, media type unchecked, rate limit off, row budget lifted, `eyJ` cap removed, NaN accepted, claims times resources uncapped, echoed values not shortened, findings uncapped, markdown not escaped, log code unmapped, exception text logged, evaluation slot never released, decisions stored as accepted, oversize result stored, no eviction at the item limit, non-ASCII digits accepted, an outbound import, an over-long owner token, any file name accepted, `NOT-AN-AUDIT.md` left out, read deadline removed), each followed by the whole suite | yes | 23 caught at first; **3 survived** (declared size before verification, the log-word mapping, the owner-token length cap); `tests/security/test_upload_gate_order.py` closes them and all 26 are now caught. Each file was restored after its run |
| `uv run pytest` (the repository's tests plus the two new modules) with the 85 percent gate | yes | 302 passed, coverage 97.59% |
| Real browser (headless Chromium over the DevTools protocol, no package installed, script not committed) against a local lab, with the local override and without it | yes, local | 22 of 22 checks with the override (the real file picker with a real file, the sample baseline decision, the claims table, 39 findings, review notes, the not-an-audit line, the filter, the draft record, the report, a two-click delete, a refused decision explained, no storage, no console error or policy violation) and 5 of 5 on the closed lab (the pane says uploads are not available until human verification is configured and keeps the button off) |

## Run 2026-10-26 (release 0.2.0 prepared; publish dry run)

Toolchain as in the runs above (Python 3.14.6, uv 0.12.0 locally, CI uses uv 0.11.32). This run prepares the version bump
only; the upload route itself was validated in the run before this one.

| Check | Executed here | Result |
| --- | --- | --- |
| The version in every place that says it: `pyproject.toml`, `uv.lock` (the `cloud-crawler-lab` entry), `__version__` | yes | all `0.2.0`; `uv lock --check` passes; `/api/health` and the `X-Addon-Version` header read `__version__`, and `tests/contract/test_health_shape.py` holds `pyproject.toml` and `__version__` together |
| `uv run ruff check . && uv run ruff format --check .` and `uv run pytest -q --cov=src --cov-fail-under=85` | yes | clean (69 files); 302 passed, coverage 97.59% |
| `gh workflow run publish-images.yml --ref release/v0.2.0` ([run 40311390536](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/40311390536), commit `c4efbfb`) | yes, in CI | success: the image built, the in-image boundary checks and the round trip inside the hardened container passed (`upload round trip ok`), Trivy (HIGH/CRITICAL, fixed only) passed, and login, push, provenance, SBOM and attestation were **skipped** with the notice that the ref is not a `v*` tag |
| Push, provenance, SBOM and SLSA attestation of the image, and its digest | **no** | only a `v*` tag can push (the Docker connection trusts tags only); `v0.2.0` is the owner's explicit call on issue [17](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/17). The same dry run on `main`, at the merge commit of this change, is linked from that issue |
| The website's catalogue row is unchanged here | yes | the guide's row copy is untouched; the guide-drift check on this branch compares the same 12 fields |

## Run 2026-10-27 (Dependabot's uv job; issue 33)

Windows host. uv 0.12.0 locally for `uv run`. To reproduce, three more uv versions were installed with `pip` into throwaway
virtual environments outside the repository: 0.13.5 (the version the failed Dependabot job reports using), 0.13.6 (the
newest) and 0.11.32 (the version CI pins; `uvx uv@0.11.32` was also used). Nothing was installed globally. An independent
read-only review of the first version of this change (`infrastructure-pr-reviewer`, which had not seen the author's
conclusions) repeated most of the measurements below and found the problems fixed in the second commit: the metadata entry
no longer sets `requires-python`, the workflow test is scoped to the bump step, the PowerShell commands work in Windows
PowerShell 5.1, the claims about uv versions are qualified, and the wording is plainer. CodeRabbit's review of the pull
request ([pull request 35](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/pull/35)) then raised four more points,
all checked against the code and fixed in the third commit: requirement extras and URLs were not compared (and
`test_engine_requires_only_pydantic` split the text, so `pydantic [email]` passed), the engine's `Requires-Python` was
not compared with the project's range, any extra was rejected even after the entry listed it, and the runbook did not
say to review a new dependency first.

| Check | Executed here | Result |
| --- | --- | --- |
| The failed Dependabot job's log ([run 40499840932](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/40499840932), read with `gh run view --log`) | yes | for `ruff`, `fastapi`, `certifi` and `coverage` (the four errors the job reports) the updater ran `uv lock --upgrade-package <package>`; each time the proxy log shows `HEAD` of the engine's release address, `302`, then `HEAD` of a signed `objects.githubusercontent.com` link answered `401`; each ends `private_source_authentication_failure` naming the release address. The engine is not the package being updated in any of them. The job log names uv 0.13.5 |
| The release address from this machine (`curl`) | yes | `HEAD` gives 302 to `release-assets.githubusercontent.com`, which answers `HEAD` and `GET` with 200; `GET` through the redirect downloads 37,822 bytes. **The 401 was not reproduced**; why the signed link refused the `HEAD` is an inference |
| Dependabot's error mapping, read in `dependabot-core` (`uv/lib/dependabot/uv/file_updater/lock_file_error_handler.rb`, on 2026-10-27) | yes | a uv error matching `authentication`, `unauthorized`, `forbidden` or `HTTP status code: 401/403` becomes `PrivateSourceAuthenticationFailure`; the source is never checked for privacy. uv's own error text is not printed in the job log, so that it matched is inferred |
| Cold-cache `uv lock --upgrade-package ruff==0.17.2` on the original `pyproject.toml` and `uv.lock`, four uv versions | yes | 0.13.5 and 0.13.6: one `HEAD` and one `GET` of the engine's address. 0.12.0 and 0.11.32: one `GET`, no `HEAD`. Every run exits 0 from this network, where the `HEAD` answers 200 |
| The same on the files of this change (entry in `pyproject.toml` and in `uv.lock`) | yes | 0.13.5 and 0.13.6: no request to the engine's address. 0.12.0 and 0.11.32: one `GET`. The engine's `source` and sha256 in the lock are unchanged after a re-lock by 0.13.5 |
| `uv lock` and `uv lock --check` with uv 0.11.32 | yes | the lock gains only the `[manifest]` block (7 lines); `--check` passes. A lock written by uv 0.13.5 (`revision = 5`) also passes `--check` under 0.11.32 (the reviewer's run; the sibling add-ons merge such locks) |
| `uv export` with the Dockerfile's flags (`--frozen --format requirements-txt --no-dev --no-emit-project --no-header`) on the old and the new files, uv 0.11.32 | yes | byte-identical (sha256 `e14b95f7e45b3190eb46...` for both; 100 lines, 59 hashes) |
| The wheel's metadata against the entry | yes | the wheel from the release (sha256 equals the one in the lock) says `Requires-Dist: pydantic<3,>=2.14`; the entry says the same. The wheel also says `Requires-Python: <3.15,>=3.14.6`; the entry leaves it out on purpose (Dependabot rewrites every `requires-python` in the lock to the first one, read in `lock_file_updater.rb`) |
| The bump lines of `core-update.yml` (extracted from the file) run on a scratch copy of `pyproject.toml` with a pretend `v0.2.0` | yes | only three things move: the address, the `CORE_REF` marker and the entry's `version`. The reviewer also ran them against a fake `v0.2.0` wheel with an extra dependency served from localhost: `uv lock` recorded the new sha256 and the installed-wheel test went red, as designed. The real bump (a real `v0.2.0` release) was **not** run: none exists |
| The new tests on the original `pyproject.toml` and `uv.lock` | yes | the file now holds 46 cases (8 before this change). On the original files the 6 tests that read the entry fail (`test_engine_has_static_metadata_for_the_pinned_wheel`, `..._carries_the_marker_core_update_moves`, `test_lock_manifest_records_the_same_static_metadata`, `test_static_metadata_does_not_set_requires_python`, `test_every_direct_url_package_in_the_lock_has_static_metadata`, `test_static_metadata_matches_the_installed_wheel`); the other 40 pass: the workflow test, which reads only the workflow, and the unit tests of the comparison helpers |
| The tests of the third commit against the second (f57919f), under three mutations of the real files: the entry's requirement spelled `pydantic [email]>=2.14,<3`; the entry given `provides-extra = ["email"]` that the wheel lacks; the installed wheel's `METADATA` changed to `Requires-Python: >=3.14.8` (an edit inside the worktree's ignored `.venv`, backed up and restored) | yes | the second commit's tests pass all three (15 passed each time: the bugs); the new tests fail each one (`test_static_metadata_matches_the_installed_wheel` and `test_lock_manifest_records_the_same_static_metadata` for the first two, `test_wheel_accepts_every_python_the_project_allows` for the third). Unit cases show a correctly adapted bump that gains an extra passing, and a missing, extra or mismatched extra, version or requirement failing |
| The workflow test on three versions of `core-update.yml` | yes | passes as written; fails when the `sed` and `grep` lines are deleted; fails when they are moved after `uv lock` (the first version of this test passed in all three) |
| The PowerShell commands in the runbook, in Windows PowerShell 5.1.26100 | yes | the run-list command prints empty values without the outer brackets and the right values with them; the wheel-metadata commands work twice in a row (each run has its own folder). An attempt to run a script file with `-ExecutionPolicy Bypass` was refused by the session's safety check and was not repeated; the commands were run inline instead |
| `uvx uv@0.11.32 lock --check` | yes | prints `Resolved 52 packages`, exit 0 (the runbook gives `uvx uv@0.11.32 lock` for the real run) |
| `uv run --frozen ruff check .` and `ruff format --check .` | yes | clean (73 files) |
| `uv run --frozen pytest -q --cov=src --cov-report=term --cov-fail-under=85` | yes | 515 passed, coverage 97.59% |
| `git diff --check`; line endings (`git ls-files --eol`) | yes | clean; every changed file is `i/lf w/lf`, no carriage returns |
| **A Dependabot run on `main` after the change** | **no** | Dependabot version updates run only from the default branch and there is no API to start one from a branch. The next scheduled run is Monday 2026-11-02 06:00 UTC; after the merge, **Check for updates** on the repository's Dependabot page starts one (runbook). Issue 33's last box (a green run, a dependency pull request opened) stays open until that run is seen |
| A `GET` of the signed link from inside Dependabot's network | **no** | not testable here. With the entry, uv 0.13.5 and later asks for nothing at the address while updating an ordinary package; `core-update.yml` (which does download the wheel, from an Actions runner as it did for the first adoption) is unchanged in that respect |
| The Dependabot page's layout ("Check for updates") | **no** | the page needs a sign-in; the steps come from GitHub's documentation |
| Whether Dependabot's image carries the `dependabot-core` code on `main` that was read | **no** | the error mapping and the `requires-python` rewrite were read on `main` on 2026-10-27 |
| CI on the pull request, CodeQL, CodeRabbit | **no** | run on the pull request |

## Run 2026-10-31 (the image's Python matches `BASE_PYTHON_VERSION`)

Linux cloud session, Docker available, uv from `uv sync --all-packages`. The change adds one step to the `image` job of
`ci.yml` ("The image runs the Python that versions.env names (BASE_PYTHON_VERSION)") and a test file for it
(`tests/security/test_ci_image_python_version.py`). Background: the `lint` job proves the `FROM` lines use the pinned
digest, but not which Python that digest carries
([saulpatinojr/HCW-HybridCloudWorks#1386](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1386)).

| Check | Executed here | Result |
| --- | --- | --- |
| `uv run ruff check .` and `uv run ruff format --check .` | yes | clean (74 files) |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 527 passed, coverage 97.59%; 12 of them are the new file's |
| `uv lock --check` | yes | `Resolved 52 packages`, exit 0 |
| actionlint 1.7.7 on `ci.yml` | yes | the only findings are `runs-on: ubuntu-26.04` being an unknown label to that actionlint version, the same findings as on `main`. shellcheck was not installed, so actionlint did not lint the shell inside the steps |
| The step's script, taken from `ci.yml` by the test's own parser, run with bash against a real image tagged `addon:ci` | yes | prints `the built image runs Python 3.14.8, the version BASE_PYTHON_VERSION names`, exit 0. With a copy of `versions.env` that says `3.14.7` it prints `::error file=infrastructure/docker/versions.env::the built image runs Python 3.14.8, but BASE_PYTHON_VERSION in versions.env is 3.14.7; ...`, exit 1. `docker run --entrypoint python` on the pinned base digest itself also prints `Python 3.14.8` |
| The full lab image build (`docker build -f infrastructure/docker/Dockerfile --build-arg EDITION=lab -t addon:ci .`) | **no** | this session's outbound proxy is not trusted inside a build container, and it refuses plain-HTTP requests, which the runtime stage's `apt-get update` uses (405 from the proxy). The `addon:ci` image above is the Dockerfile's `build` stage (`--target build`), built from a scratch copy of the Dockerfile that only adds the proxy's certificate to that stage. Both stages start from the same pinned digest and Python lives in `/usr/local` from that base, not from apt, so the version it reports is the one the full image runs; the full build and the step itself are proved by CI on the pull request |
| CI on the pull request, CodeQL, CodeRabbit | **no** | run on the pull request |

## Run 2026-10-31 (`core-update.yml` split into a bump job and a pull-request job)

Linux cloud session, uv 0.11.32, Python 3.14.6 from `uv sync --all-packages`. The change splits `core-update.yml` so the
engine's code never runs in the job that holds the HCW Main Admin App key, adds `scripts/bump_core_pin.py` (moves the pin
and the `CORE_METADATA` line; checks the regenerated lock) and `tests/unit/test_bump_core_pin.py`, and rewrites
`tests/security/test_core_update_app_token.py` and `tests/security/test_core_update_tag_shape.py` for two jobs. It is a
port of the split merged in the Cloud Assessor add-on
([pull request 67](https://github.com/saulpatinojr/HCW-CloudAssessor_AddOn/pull/67)) and the Network Eyes add-on
([pull request 66](https://github.com/saulpatinojr/HCW-NetworkEyes_AddOn/pull/66)), adapted to what this repository bumps
(two lines of `pyproject.toml` and `uv.lock`; nothing here is generated from the engine, so no file is taken from the
artifact at all).

| Check | Executed here | Result |
| --- | --- | --- |
| `uv sync --all-packages`, `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check` | yes | clean (77 files); lock current |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 646 passed (541 on `main` before the change), coverage 97.59% |
| The pull-request job's apply step, taken from the workflow and run with bash against artifacts the bump job's own steps produced (stand-in `uv`, no network) | yes, in the tests | a matching artifact is taken (`outcome=success`, only `pyproject.toml` and `uv.lock` modified); 17 tampered artifacts are refused with the checkout unchanged and nothing written to `GITHUB_OUTPUT` (an extra line or another dependency in `pyproject.toml`, a changed `uv.lock` or wheel hash, a missing file, an extra file, a generated docs file, an empty folder, a link, seven bad outcome files, no artifact); a lock that moves another package, loses the wheel's sha256 or gains a dependency is refused by `check-lock` even when both jobs wrote the same lock; malformed tags, a bump from another pin and an artifact for another release are refused |
| The whole flow with the real uv 0.11.32 and the real `v0.1.0` wheel downloaded from GitHub | yes, in a scratch copy | a scratch "main" pinned to a pretend `v0.0.9`; the bump job's refs, bump, compatibility and collect steps and the pull-request job's expect and apply steps, as written, with a stand-in `gh` answering `v0.1.0`. The apply step regenerated both files, `check-lock` printed `only cloud-crawler-core moved ... with sha256:25a7abfc...7be3` (the hash recorded for `v0.1.0` in "Current upstream state"), the artifact matched byte for byte and the step exited 0. (The compatibility step reported two ruff findings in the new script at that moment; they were fixed before commit.) |
| Mutation check: 21 deliberate breakages of the workflow, one at a time | yes | every one makes the tests fail, for example `uv run pytest` added to the pull-request job, `uv lock` without `--no-build` in either job, either `cmp` removed, `check-lock` removed, no reset on a refusal, any outcome accepted, the file-set or link check removed, `uv.lock` copied from the artifact, the token not gated on the apply step, auto-merge without `CORE_AUTOMERGE` or on the untrusted outcome alone, a token or the App key given to a bump-job step, the tags taken from the bump job, the `CORE_REF` shape check removed, an unhashed uv install, the compatibility step running on a probe, `sed` back in the bump step. The 11 that touch the apply step's behaviour are also caught by the apply-step tests on their own |
| The uv hash in the pull-request job | yes | `pip download --require-hashes --no-deps` of `uv==0.11.32` on this Linux x86_64 machine picks `uv-0.11.32-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`, whose sha256 is the pinned `3da76cd4...a6c4`, as PyPI's JSON also lists |
| The workflow parses as YAML, and every `run:` block passes `bash -n` | yes | both jobs present, `pull-request` needs `bump` |
| actionlint and zizmor | **no** | running actionlint was refused by this session's safety check, so it was not run; zizmor was not tried for the same reason. shellcheck is not installed |
| A real run on GitHub (a bump pull request opened by the two-job layout) | **no** | no engine release newer than `v0.1.0` exists, so the scheduled run reports "already at v0.1.0" and stops. The artifact upload and download between jobs, the hashed uv install on the runner and the App token in the second job have not run on GitHub. A probe run (`gh workflow run core-update.yml -R saulpatinojr/HCW-CloudCrawler_AddOn --ref main -f probe=true`) proves the token step after merge |
| CI on the pull request, CodeQL, CodeRabbit | **no** | run on the pull request |

## Run 2026-10-31 (`core-update.yml` runs from `main` only; auto-merge ignores the bump job's report)

The first step of both jobs refuses a run whose `github.ref` is not `refs/heads/main`, the `pull-request` job's `if:`
also requires it, both checkouts take `github.sha`, and `create-pull-request` gets `base: main`. The auto-merge step's
condition is now the apply step's success, `CORE_AUTOMERGE == 'true'`, a pull request number and not a probe; it no
longer reads the untrusted outcome.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv sync --all-packages`, `uv run ruff check .`, `uv run ruff format --check .` | yes | clean |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 648 passed, coverage 97.59% |
| `tests/security/test_core_update_app_token.py` | yes | 27 passed, with three new or rewritten tests: the refusal is the first step of each job, has no `if:`, reads the ref through `env` and names it in an `::error::`; the `bump` job has no job-level `if:` and the `pull-request` job's requires `main`; both checkouts use `github.sha` and the pull request step names `base: main`; the auto-merge condition holds the variable, the apply step and `!inputs.probe` and nothing that reads the outcome, and only the pull request step and a token-free warning read it |
| Mutation check: six breakages, one at a time | yes | each made at least one test fail: either job's refusal step removed, the `main` condition removed from the job's `if:`, the refusal's `exit 1` replaced with `true`, `ref: github.sha` removed from a checkout, `steps.apply.outputs.outcome == 'success'` added back to the auto-merge condition; the workflow was restored byte for byte |
| `actionlint` 1.7.12 on `core-update.yml` (shellcheck off, not installed) | yes | no findings apart from `ubuntu-26.04` being unknown to this actionlint version (both jobs, already so on `main`) |
| Required checks on `main`, read-only (`gh api repos/saulpatinojr/HCW-CloudCrawler_AddOn/rules/branches/main`) | yes | the active "Protect main" ruleset (id 25825151) requires `lint`, `test`, `image`, `pip-audit`, `secret-scan`, `dependency-review`, which covers the bump job's compatibility check (lint and tests) |
| The workflow on GitHub, including a refused run from a branch | no | not run; the value of `CORE_AUTOMERGE` could not be read from this session |

Known limitation: a manual run takes the workflow file itself from the branch it was started on, so a branch that also
edits `core-update.yml` can delete these guards. Closing that needs the App key moved to an environment whose
deployment branches are `main` only (a settings change, not made here).

## Run 2026-11-03 (the base, and every file naming the Python line, moved to Python 3.15)

Toolchain: Windows host with Docker Desktop (context `desktop-linux`, engine 29.9.2 linux/amd64, Buildx 0.38.1), uv
0.12.0 locally for `uv sync` and `uv run`; `uv lock` was run with uv 0.11.32 (the version CI names) through
`uvx uv@0.11.32 lock`. Python 3.15.2 (uv-managed) for the suite. The change follows the website's lab base to
`python:3.15.2-slim-trixie@sha256:8c13a3f3...` (the pin on the website's `main` that day) and moves every file that
names the Python line ([saulpatinojr/HCW-HybridCloudWorks#1386](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1386)).

| What | Executed | Result |
|---|---|---|
| `uvx uv@0.11.32 lock` | yes | `Resolved 52 packages`, exit 0; `requires-python = ">=3.15.2, <3.16"`; 137 `cp315` wheel entries, no `cp314` left, no package version moved |
| `uv sync --all-packages`, `uv run python --version` | yes | exit 0, `Python 3.15.2` |
| `uv run ruff check .` and `uv run ruff format --check .` (`target-version = "py315"`) | yes | `All checks passed!`, `77 files already formatted`, both exit 0 |
| `python -I scripts/follow_website_base.py --website-env <website's lab-image/versions.env> --root . --check` and `--compare-env infrastructure/docker/versions.env` | yes | `changed=false` and `branch_current=true`, both exit 0: the pin now equals the website's, so the weekly `base-follows-website` job and the daily `base-update` run have nothing to move |
| `docker build -f infrastructure/docker/Dockerfile --build-arg EDITION=lab -t hcw-cc-py315-check .` | yes | **exit 1** at the build stage's `pip install --require-hashes --no-deps`: `ERROR: Package 'cloud-crawler-core' requires a different Python: 3.15.2 not in '<3.15,>=3.14.6'`. Every earlier step (both `FROM` lines on the new digest, `uv export --frozen`) passed. No image was produced, so nothing to remove |
| `pip install --no-deps --no-index` of the release wheel `cloud_crawler_core-0.1.0-py3-none-any.whl` (sha256 `25a7abfc...`, equal to the lock's) inside `python:3.15.2-slim-trixie` by digest | yes | the same refusal, exit 1; the wheel's `METADATA` says `Requires-Python: <3.15,>=3.14.6` |
| `uv run pytest -q --cov=src --cov-report=term-missing --cov-fail-under=85` | yes | `94 failed, 554 passed`. One failure is the change: `test_wheel_accepts_every_python_the_project_allows` (`requires-python >=3.15.2,<3.16 allows Python 3.15.2..3.15.99, which the engine refuses`), the engine limit above. The other 93 (`tests/unit/test_bump_core_pin.py`, `tests/security/test_core_update_tag_shape.py`) are this host's: those tests start `bash -c ...` from Python, and on Windows that reaches `C:\Windows\System32\bash.exe` (the Windows Subsystem for Linux launcher, which answers `The RPC call contains a handle that differs from the declared handle type`) before any other `bash` on the PATH. A control run of the same three files on `main` (Python 3.14.6) in a second worktree on the same host failed exactly those 93 and passed the engine test; the two failure sets differ by that one test only |
| The `image` job's Python check (`python --version` against `BASE_PYTHON_VERSION`) | no | it runs after the build, which did not complete here. The base digest itself answers `Python 3.15.2` (`docker run --rm --entrypoint python <digest> --version`), which is what `BASE_PYTHON_VERSION` says |
| CI (`lint`, `test`, `image`, `pip-audit`, `secret-scan`, `dependency-review`) | no | not run here; `image` and `test` are expected red until the engine release above exists |

Limitation lifted on 2026-11-04: the App released `v0.1.1`, whose `requires-python` covers 3.15, and this branch pins
its wheel (the entry of 2026-11-04, 21:30 UTC in `docs/whats-new-upstream.md`); the image build and the suite are the
pull request's own `image` and `test` jobs.

## Run 2026-11-04 (engine 0.1.1 adaptation: Terraform is read; the `eyJ` guard is gone; issue 29)

Toolchain: Windows host, uv 0.11.32 (`uvx uv@0.11.32`), uv-managed CPython 3.15.2, Docker Desktop stopped (no image
build in this run). The engine under test was a wheel built locally from the App's `main` at commit `b8a238f`
(`cloud_crawler_core-0.1.1-py3-none-any.whl`, sha256 `14e0fa05cb6e451c4323f773b017820f38e6282576584e2225ed5ee46ce6eb3c`,
see `docs/whats-new-upstream.md`), installed into the virtual environment by hand with `uv pip install`; the pin in
`pyproject.toml` and `uv.lock` stayed at `v0.1.0` because the App's tag `v0.1.1` did not exist yet. The pin moves when
`core-update.yml` opens the bump pull request for the real release.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv run ruff check .` and `uv run ruff format --check .` | yes | clean, exit 0 (78 files) |
| `uv run pytest -q --cov=src --cov-fail-under=85` with the local 0.1.1 wheel installed | yes | `95 failed, 556 passed`, coverage 97.59 percent (gate 85). The four tests issue 29 named are rewritten and pass, with the three tests that replaced them and the inverted `eyJ` tests. The 95 failures are two groups, neither about this change: 93 in `tests/unit/test_bump_core_pin.py` and `tests/security/test_core_update_tag_shape.py` start `bash -c` from Python and on this host reach `C:\Windows\System32\bash.exe` (the Windows Subsystem for Linux launcher), the same host artefact recorded in the run of 2026-11-03; and 2 in `tests/security/test_engine_adoption.py` (`test_installed_engine_is_the_pinned_release`, `test_static_metadata_matches_the_installed_wheel`) say `0.1.1 != 0.1.0`, which is exactly the local-wheel-against-old-pin setup and disappears with the real pin |
| The same suite with the pinned 0.1.0 wheel | no | 0.1.0 refuses Python 3.15 (run of 2026-11-03); superseded: the pin is the released 0.1.1 wheel since 2026-11-04 |
| `docker build` and the `image` job | no | Docker Desktop was stopped; the image with a 0.1.1 wheel was built on 2026-11-04 (entry in `docs/whats-new-upstream.md`) before this adaptation, and the pin moved to the released 0.1.1 wheel on 2026-11-04; the pull request's `image` job is the proof |
| CI on the branch | yes | the pull request's own checks, with the pin on `v0.1.1` (2026-11-04) |

## Run 2026-11-05 (release 0.3.0 prepared; the release guard; Terraform parity; issue 29)

Toolchain: Windows host, uv 0.12.0 for `uv sync` and `uv run`; `uv lock` and `uv lock --check` with `uvx uv@0.11.32`
(the version `ci.yml` pins); uv-managed CPython 3.15.2; Docker Desktop 29.9.2 (context `desktop-linux`, local engine,
`DOCKER_HOST` unset), Buildx 0.38.1. The engine is the pinned release wheel `cloud-crawler-core` 0.1.1.

| Check | Executed here | Result |
| --- | --- | --- |
| The version in every place that says it: `pyproject.toml`, `uv.lock` (the `cloud-crawler-lab` entry), `__version__` | yes | all `0.3.0`; `uvx uv@0.11.32 lock` moved only that entry (`Updated cloud-crawler-lab v0.2.0 -> v0.3.0`); `uvx uv@0.11.32 lock --check` exit 0; `/api/health` and `X-Addon-Version` read `__version__` (`tests/contract/test_health_shape.py`, `tests/unit/test_release_guard.py`) |
| `uv run python scripts/check_release_version.py` (the no-tag mode `ci.yml`'s `lint` job and `make lint` run) | yes | `release version consistent: 0.3.0`, exit 0 |
| `uv run python scripts/check_release_version.py --rehearse` (what the dry run of `publish-images.yml` runs; the changelog has a dated `[0.3.0]` section and nothing under `[Unreleased]`) | yes | `release version consistent: 0.3.0, tag v0.3.0`, exit 0. With `--ancestor-of origin/main` the same, because the branch was still at `main`'s commit; on the pull request's own commits that check is red by design until the merge, and the real rehearsal is the dry run on `main` |
| Release asset hash and provenance of the pinned engine | yes | `sha256sum` of a fresh `gh release download v0.1.1 --pattern "*.whl"` is `45a5def595b2de85f0d07693bc4e8fcdd4c6afd65a052d4a5fa3288a66012edc`, equal to the hash in `uv.lock`; `gh attestation verify <wheel> --repo saulpatinojr/HCW-CloudCrawler_App` exit 0 |
| `uv run ruff check .` and `uv run ruff format --check .` | yes | `All checks passed!`, `82 files already formatted` (exit 0, exit 0) |
| `uv run pytest -q --cov=src --cov-report=term-missing --cov-fail-under=85` | yes | `93 failed, 608 passed`; coverage 97.59 percent (gate 85). The 93 failures are the host artefact recorded on 2026-11-03 and 2026-11-04 and nothing else: 53 in `tests/unit/test_bump_core_pin.py` and 40 in `tests/security/test_core_update_tag_shape.py`, which start `bash -c` from Python and on this host reach `C:\Windows\System32\bash.exe` (the Windows Subsystem for Linux launcher). With those two files deselected: `594 passed`, same coverage. The pull request's `test` job on Linux is the evidence for them |
| The new tests on their own: `tests/unit/test_release_guard.py` (26), `tests/security/test_publish_images_release_guard.py` (5), `tests/unit/test_terraform_parity.py` (10), `tests/contract` | yes | 54 passed (after one assertion was corrected: a missing token is refused before the verifier is asked, so the verifier sees the bad and the good token only) |
| `docker build -f infrastructure/docker/Dockerfile --build-arg EDITION=lab` (task tag, removed afterwards), then every check of `ci.yml`'s `image` job by hand | yes, local | build exit 0 (204 MB); `import azure` and `import msal` fail; no `pip`; `import fastapi, pydantic, uvicorn, cloud_crawler_lab, cloud_crawler_core` works and `__version__` is `0.3.0`; the container refuses `IDENTITY_ENDPOINT`; uid 10001; `python --version` is `3.15.2`, equal to `BASE_PYTHON_VERSION`; licence label `MIT`; the hardened run (`--read-only --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 256 --cpus 1`) answers `/api/health` 200 with `version: 0.3.0` after 2 s and `smoke.py` prints `upload round trip ok` |
| Terraform through the hardened container (issue 29, second box): the two fixture documents of `tests/terraform_documents.py` posted to `/api/uploads` inside the image, then the same bodies with a declared length of 6 MB | yes, local | `tf-state`: 201, `readByDetectors: true`, 2 resources of 4 entries, the engine's summary (`mapped: 2`, `unmapped: {azurerm_resource_group: 1}`, `sensitiveMarked: 1`); `tf-plan`: 201, 3 resources, `planActions: {create: 1, delete: 1, update: 2}`, `notCarried: {tags: 2}`, one `unknown`; both 6 MB declarations answer `413 too_large`. The container's log holds `session_opened` lines of counts only and `upload_rejected` lines with `code` and `status` only; a search of the whole log for a name, a Terraform type, the file name or a resource path finds 0 lines |
| The three properties in the code (read, with file and line) | yes, static | Human check: `src/cloud_crawler_lab/routes/uploads.py` line 121 (`await _verify_human(request, client)`) runs before the body is read at line 164 and never looks at the evidence kind; lines 72 to 89 fail closed (503) without a secret. Limits: line 119 (declared length) and line 164 (`read_body` under `max_upload_bytes`), `max_rows` at line 168; `src/cloud_crawler_lab/evidence.py` lines 86 to 97 check the Terraform shape and count its entries, lines 100 to 135 charge every kind against the one row budget (`too_many_rows`). Content-free logs: `uploads.py` line 97 (a refusal is logged by code and status), lines 139 to 150 (`session_opened` carries counts and a duration only), line 181 (a failure is logged by exception class), and `evidence.py` lines 153 to 155 hand the visitor the engine's summary of counts and type names, never a value |
| Trivy scan of the image, SBOM, provenance, attestation, the push | **no** | Trivy is not installed on this host; `publish-images.yml` runs it on the dry run and on the tag. Pushing needs the tag `v0.3.0`, the owner's call ([issue 29](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/29)) |
| The dry run on `main` (`gh workflow run publish-images.yml --ref main`) with the guard in it | **no**, after the merge | recorded on issue 29 and in this file by the session that runs it |

## Run 2026-11-07 (lint-step hardening; two workflows pinned to `ubuntu-26.04`; HCW-HybridCloudWorks#1575)

Toolchain: Linux cloud session; uv-managed CPython 3.15.0b4 only, which `requires-python` (3.15.1 or later) refuses, so
the full suite could not run here; the test files that read the workflows ran under CPython 3.13 with pytest and PyYAML.

| Check | Executed here | Result |
| --- | --- | --- |
| Test files that read `.github/workflows/*` (`--noconftest`, CPython 3.13) | yes | 185 passed; 4 files could not be collected because they import the application or need Python 3.15 (`test_core_update_app_token.py`, `test_core_update_tag_shape.py`, `test_engine_adoption.py`, `test_bump_core_pin.py`), none of them touched by this change |
| Every workflow parses as YAML; `bash -n` on the edited install and hadolint steps | yes | all parse; both steps syntax-clean |
| The new hadolint pathspecs on this tree (`git ls-files -z -- ':(glob)**/Dockerfile' ':(glob)**/Dockerfile.*' ':(glob)**/*.Dockerfile'`) | yes | `infrastructure/docker/Dockerfile`, the same single file the old `'*Dockerfile*'` found |
| `ubuntu-latest` left anywhere in `.github/workflows` | yes | none; `codeql.yml` and `dependency-review.yml` were the only two |
| actionlint, zizmor, hadolint themselves; `uv run pytest -q --cov=src` in full; the first `codeql` and `dependency-review` runs on `ubuntu-26.04` | **no** | the linters are not installed in this session and Python 3.15.1 is not available; the pull request's `lint` job and its other checks are the evidence |

## Run 2026-11-09 (release 0.3.1 prepared: the image rebuilt for Debian's `zlib` fix; HCW-HybridCloudWorks#1600)

This run prepares the version bump only and publishes nothing. The release exists so that the lab image is built again
and its Debian security upgrade picks up the fixed `zlib` for CVE-2026-76844 and CVE-2026-85091, the two high findings
the website's image scan reported on `img-cc-lab-addon:v0.3.0`
([HCW-HybridCloudWorks#1600](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1600)). Toolchain: Linux cloud
session, a scratch environment on uv-managed CPython **3.15.0b4** (which `requires-python`, 3.15.1 or later, refuses
for `uv sync`), filled from `uv export --frozen` plus the `v0.1.1` engine wheel, whose sha256 `45a5def5…2edc` equals the
one in `uv.lock`; tests run with `PYTHONPATH=src`.

| Check | Executed here | Result |
| --- | --- | --- |
| The version in every place that says it: `pyproject.toml`, `uv.lock` (the `cloud-crawler-lab` entry), `__version__` | yes | all `0.3.1`. `uv lock` could not run here (no 3.15.1 interpreter), so the lock's one project-version line was changed by hand, the same single line 0.3.0's re-lock changed; `ci.yml`'s `uv lock --check` verifies it |
| `python scripts/check_release_version.py` and `--rehearse` | yes | `release version consistent: 0.3.1` and `release version consistent: 0.3.1, tag v0.3.1`, both exit 0 (the changelog has a dated `[0.3.1]` section and nothing under `[Unreleased]`) |
| `ruff check .`, `ruff format --check .` | yes | `All checks passed!`, `82 files already formatted` |
| `pytest -q --cov=src --cov-fail-under=85` | yes | 706 passed; coverage 97.59 percent |
| The image's final stage applies Debian's security updates at build time | yes, static | `infrastructure/docker/Dockerfile` lines 49 and 50 (`apt-get update` then `apt-get upgrade -y`) in the `lab` stage; `publish-images.yml` builds with no `cache-from`, so the layer is rebuilt on every run rather than reused |
| Docker build, Trivy scan, the publish dry run on the merged commit | **no**, after the merge | no Docker daemon here; the manual run of `publish-images.yml` on the merge commit builds, checks the boundary and scans (its header says a manual run never pushes), and its Trivy step is the first check that `zlib` is fixed |
| Push, provenance, SBOM, attestation, digest | **no**, CI on a `v*` tag only | the `v0.3.1` tag is the owner's call |

## Run 2026-11-12 (the `base-update.yml` jobs choose their Python; HCW-HybridCloudWorks#1707)

The `plan` and `open-pr` jobs of `base-update.yml` ran `python3 -I scripts/follow_website_base.py` on the runner's own
Python (3.14 on the `ubuntu-26.04` image), below the program's floor of 3.15
([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). Each job now installs
the line `.python-version` names (3.15) with `actions/setup-python` before the script, with no cache. A new test,
`tests/security/test_workflow_runtime_setup.py`, fails any workflow step that runs `node`, `npm`, `npx`, `python`,
`python3` or `pip` before its job has set the version up; it lists no exception here. Toolchain: Linux cloud session,
uv-managed CPython 3.15.2.

| Check | Executed here | Result |
| --- | --- | --- |
| Every job in `.github/workflows` that calls `node`, `npm`, `npx`, `python`, `python3` or `pip` as a command, and whether a setup step chose the version first | yes, by a script over the parsed YAML | before this change, only the three `follow_website_base.py` calls in `base-update.yml` used the runner's own version. On this branch all three run after their job's setup-python step (`plan` has two calls, `open-pr` one), and no call on the runner's own version remains; every other call already followed a setup-python step |
| `ruff check .`, `ruff format --check .`, `uv lock --check` | yes | `All checks passed!`, `83 files already formatted`, lock current |
| `python scripts/check_release_version.py` | yes | `release version consistent: 0.3.1`, exit 0 |
| `tests/security/test_workflow_runtime_setup.py`, the new check over every workflow | yes | 30 passed. Its workflow reader was compared with PyYAML (CPython 3.13, outside the test) on all 367 steps of the four add-ons' workflows: the same jobs, containers and step `name`, `uses` and `run` values |
| The new check fails when a fix is undone | yes, on a scratch worktree | with the `open-pr` job's setup-python step removed from `base-update.yml`, 1 failed and 29 passed, naming `base-update.yml > open-pr > Apply the move (the same website commit the plan read) > python`; the branch itself passes |
| `pytest -q --cov=src --cov-fail-under=85` | yes | 737 passed (one new test: each `base-update` job installs Python before the script; 30 in the new check); coverage 97.59 percent |
| actionlint 1.7.12 (with shellcheck 0.11.0) and zizmor 1.31.1 `--offline`, the versions `ci.yml` pins | yes | actionlint no findings; zizmor `No findings to report` |
| A real `base-update` run on the chosen Python | **no**, after the merge | runs daily at 07:37 UTC or by hand from `main` (`gh workflow run base-update.yml --ref main`); the script uses Python's standard library only |

## Run 2026-11-13 (uv 0.13.7; HCW-HybridCloudWorks#1707)

uv (the tool that installs the Python packages and keeps `uv.lock`) moves from 0.11.32 to 0.13.7 in `ci.yml`, `security.yml`, `core-update.yml` and the Dockerfile's uv image ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). Toolchain: Linux cloud session, CPython 3.15.2, uv 0.13.7 installed with `pip` into a throwaway virtual environment outside the repository, and the session's own uv 0.11.32.

| Check | Executed here | Result |
| --- | --- | --- |
| The uv image digest: an anonymous `HEAD` of `https://ghcr.io/v2/astral-sh/uv/manifests/0.13.7` asking for an image index | yes | `Docker-Content-Digest: sha256:96f40d3904aad8d0bd010539001d36c8e2188b981e1334471a90c4a1d93bb490`, content type `application/vnd.oci.image.index.v1+json` (the multi-platform index, which is what `docker buildx imagetools inspect` prints in `ci.yml`); the same digest `HCW-NetworkEyes_App` pins for 0.13.7. The old pin `df4cae8f…504c` is still what the registry gives for 0.11.32 |
| `ci.yml`'s uv check replayed (the `grep -Fq` lines, with the digest above in place of `docker buildx`) | yes | the Dockerfile line and the `"uv==0.13.7"` lines in `security.yml` and `core-update.yml` all match |
| The uv wheel hash in `core-update.yml`'s pull-request job | yes | `pip download --no-deps --only-binary=:all: --platform manylinux_2_17_x86_64 uv==0.13.7` gives `uv-0.13.7-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl` with sha256 `2c9bdc4a872b60a93c5f26c0791089ea11585a4f9d3b3c017d78eb8487505e25`, the value PyPI's JSON lists |
| `uv lock --check` with uv 0.13.7 | yes | `Resolved 52 packages`, exit 0, and `uv.lock` is unchanged. With `-v`, no request to the engine's address: the `[[tool.uv.dependency-metadata]]` entry answers for it |
| The same on a scratch copy with that entry taken out | yes | uv 0.13.7 sends a `HEAD` to the engine's address; GitHub redirects it to `objects.githubusercontent.com`, which answers `401`, and the lock fails. This is the first time the `401` that Dependabot met was seen outside Dependabot; the runbook's table now says so |
| The image's `uv export` (the Dockerfile's flags) and `security.yml`'s export, under uv 0.11.32 and 0.13.7 | yes | byte-identical in both cases |
| `uv sync --all-packages` (uv 0.13.7), `ruff check .`, `ruff format --check .` | yes | `Checked 51 packages`; `All checks passed!`; 83 files already formatted |
| `pytest -q --cov=src --cov-fail-under=85` (uv 0.13.7) | yes | 828 passed; coverage 97.59%. `tests/security/test_workflow_runtime_setup.py`, `test_core_update_app_token.py` and `tests/unit/test_follow_website_base.py` together: 271 passed |
| actionlint 1.7.12, hadolint 2.14.0 and zizmor 1.31.1 `--offline`, the versions `ci.yml` pins (binaries checked against its sha256 values) | yes, actionlint without shellcheck | no findings from any of them. shellcheck is not installed here, so actionlint ran with `-shellcheck=`; the shell lines changed only in a version number and a hash |
| Docker image build, and CI itself on uv 0.13.7 | **no** | no Docker daemon here, and nothing was pushed. The first pull request run is the real test of the `uv lock --check` step |
| `make e2e` | **no** | no Playwright browser is installed here, and this change touches neither the pane nor the API |

## Run 2026-11-13, third part (the finished workflow runtime check; HCW-HybridCloudWorks#1707)

`tests/security/test_workflow_runtime_setup.py` is replaced by the finished Python copy from HCW-NetworkEyes_App (commit `3810402`, [HCW-NetworkEyes_App#394](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/394)), which is kept the same as the website's `scripts/workflow-runtime-setup.test.mjs` ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). Only this repository's own lists differ, and the wording of three comment lines that ran past this repository's 120 columns. Toolchain: Linux cloud session, CPython 3.15.2, uv 0.13.7 installed with `pip` into a throwaway virtual environment outside the repository.

| Check | Executed here | Result |
| --- | --- | --- |
| The port's code against HCW-NetworkEyes_App's copy at `3810402` | yes | the two files' syntax trees are identical once the docstrings and the four lists (`RUNNER_DEFAULT_ALLOWED`, `INDIRECT_RUNTIME`, `PIPX_ALLOWED`, `BELOW_FLOOR_ALLOWED`) are set aside |
| `uv sync --all-packages`, `ruff check .`, `ruff format --check .` | yes | `Checked 51 packages`; `All checks passed!`; 83 files already formatted |
| `pytest -q --cov=src --cov-fail-under=85` | yes | 1061 passed; coverage 97.59%. `tests/security/test_workflow_runtime_setup.py` alone: 354 passed (121 before) |
| The check over this repository's workflows | yes | no step reported: every step that runs Python or Node.js (now counting `pytest`, `bash -c` scripts and the rest) comes after a set-up step that covers it, every set-up step asks for 3.15 or 26, and no workflow runs `pipx` |
| The scripts the workflows call, read one level deep | yes | every Python script a step calls (`scripts/follow_website_base.py`, `check_release_version.py`, `bump_core_pin.py`) is run with `python` or `python3`, which the check reads; `check_release_version.py` starts only `git`, and the others start nothing. `infrastructure/docker/smoke.py` is piped into the image's own Python with `docker exec`, so it does not run on the runner. So `INDIRECT_RUNTIME` stays empty |
| The same answers as HCW-NetworkEyes_App's copy | yes | 21,840 shared cases (command reading with its shell text, the `pipx` check and the condition rules) and the 97 workflow files of the nine HCW repositories cloned here (unset steps, `pipx` problems, floor problems): no disagreement, and none between the three add-ons' copies |
| The new checks catch a real step | yes | a job with `bash -c 'pytest -q'` and `pipx run zizmor .` steps added to the end of `ci.yml` on the working tree: 2 failed, naming both steps; the file was then restored |
| actionlint, zizmor, and CI on GitHub | **no** | no workflow changed, and nothing was pushed; the pull request's CI runs the test on GitHub |
| `make e2e` | **no** | this change touches neither the pane nor the API |

## Run 2026-11-13, fourth part (round two of the workflow runtime check; HCW-HybridCloudWorks#1707)

`tests/security/test_workflow_runtime_setup.py` is replaced by round two of the check, from the canonical Python copy in HCW-NetworkEyes_App (commit `8ac3118`, with the fourth review round's fixes, [HCW-NetworkEyes_App#395](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/395)), which is kept the same as the website's `scripts/workflow-runtime-setup.test.mjs` (merged as `9e2e0dd`, [HCW-HybridCloudWorks#1719](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1719); issue [HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). Only this repository's own lists differ, and the wrapping of the docstring and comment lines that ran past this repository's 120 columns (the one long pattern, `ASSIGNMENT`, is written as two adjacent strings, which Python joins into the same value). Run from `main` at `0947e8a`. Toolchain: Linux cloud session, CPython 3.15.2, uv 0.13.7 from a throwaway virtual environment outside the repository.

| Check | Executed here | Result |
| --- | --- | --- |
| The port's code against HCW-NetworkEyes_App's copy at `8ac3118` | yes | the two files' syntax trees are identical once the docstrings and the four lists (`RUNNER_DEFAULT_ALLOWED`, `INDIRECT_RUNTIME`, `PIPX_ALLOWED`, `BELOW_FLOOR_ALLOWED`) are set aside; the earlier canonical copy, as a control, differs |
| `uv sync --all-packages`, `ruff check .`, `ruff format --check .` | yes | `Checked 51 packages`; `All checks passed!`; 83 files already formatted |
| `pytest -q --cov=src` | yes | 1406 passed; coverage 97.59%. `tests/security/test_workflow_runtime_setup.py` alone: 699 passed (354 before) |
| The check over this repository's workflows | yes | the same findings as the copy on `main`: no step reported that its lists do not name, no `pipx` step, no set-up step below 3.15 or 26, and no composite action to read. Its lists stay empty |
| The same answers as the canonical copy, and the JavaScript copies | yes | 66,627 cases (23,958 command readings, each with its two shell texts; 42,498 `pipx` cases; 171 condition cases), and the 104 files (100 workflows, 4 composite actions) of the nine HCW repositories cloned here plus two folders of made-up workflows for the new rules (jobs read, unset steps, `pipx` problems, floor problems): 0 disagreements with the canonical Python copy at `8ac3118` and between the five Python ports. The website's JavaScript copy (`9e2e0dd`) and the MigrateOrchestrator App's (`78feda5`) do not have the fourth round's fixes yet: they agree with the canonical copy as it was before them (`62ee0cc`) on every case, and differ from it now exactly on the 3,085 cases those fixes change (28 answers; the rest are how a GitHub expression is written in the shell text) and on the made-up workflow for them; the fixes reach them in their own pull requests |
| The new checks catch a real step | yes | in a scratch copy of the CloudCrawler add-on's `.github` (not this working tree), a job added to `ci.yml` with `PIPX_DEFAULT_PYTHON=/usr/bin/python3 pipx run zizmor .` and a literal `run: |` script running `node x.js`: 2 failed, naming both steps; the same `node` in a folded `run: >-` script is one line of text, as GitHub runs it, and is not reported |
| actionlint, zizmor, and CI on GitHub | **no** | no workflow changed, and nothing was pushed; the pull request's CI runs the test on GitHub |
| `make e2e` | **no** | this change touches neither the pane nor the API |

## Run 2026-11-13, fifth part (uv 0.13.8; HCW-HybridCloudWorks#1707)

uv moves from 0.13.7 to 0.13.8 in `ci.yml`, `security.yml`, `core-update.yml` and the Dockerfile's uv image ([HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)); 0.13.8 is a bug-fix release with no change to the lock format ([release notes](https://github.com/astral-sh/uv/blob/0.13.8/CHANGELOG.md)). Run from `main` at `d94022a`. Toolchain: Linux cloud session, CPython 3.15.2 (`UV_PYTHON_DOWNLOADS=never`), uv 0.13.8 installed with `pip` into a throwaway virtual environment outside the repository, and uv 0.13.7 from another for the comparisons.

| Check | Executed here | Result |
| --- | --- | --- |
| The uv image digest: an anonymous `HEAD` of `https://ghcr.io/v2/astral-sh/uv/manifests/0.13.8` asking for an image index | yes | `Docker-Content-Digest: sha256:5cc1805e2426484abca4ad46ea783bab281fdb225fd82d8ce6d66a81254bac85`, content type `application/vnd.oci.image.index.v1+json`. The old pin `96f40d39…b490` is still what the registry gives for 0.13.7 |
| `ci.yml`'s uv check replayed (the `grep -Fq` lines, with the digest above in place of `docker buildx`, and `UV_VERSION` read from `ci.yml`) | yes | the Dockerfile line and the `"uv==0.13.8"` lines in `security.yml` and `core-update.yml` all match |
| The uv wheel hash in `core-update.yml`'s pull-request job | yes | `pip download --no-deps --only-binary=:all: --platform manylinux_2_17_x86_64 uv==0.13.8` gives `uv-0.13.8-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl` with sha256 `e18a57b8b352eb7c8feb317b9f6f533c8f0ad9673fd6cf34bbe3cf1a9f6a8984` |
| `uv lock --check` with uv 0.13.8 | yes | `Resolved 52 packages`, exit 0, `uv.lock` unchanged. With `-v`, no request to the engine's address |
| The dependency-metadata entry, on scratch copies locked from an empty cache with `uv lock -v`, under uv 0.13.7 and 0.13.8 | yes | With the entry: both exit 0, no request to the engine's address, `uv.lock` unchanged. Without it: both send a `HEAD` to the engine's address, GitHub redirects it to `objects.githubusercontent.com`, which answers `401 Unauthorized`, and the lock fails (exit 2). 0.13.8 behaves exactly like 0.13.7; the runbook's table has the new row |
| The image's `uv export` (the Dockerfile's flags) and `security.yml`'s export, under uv 0.13.7 and 0.13.8 | yes | byte-identical in both cases (sha256 `d4752c6c…c6d2` and `cfb7a982…a453`) |
| `uv sync --all-packages` (uv 0.13.8), `ruff check .`, `ruff format --check .`, `scripts/check_release_version.py` | yes | `Checked 51 packages`; `All checks passed!`; 83 files already formatted; `release version consistent: 0.3.1` |
| `pytest -q --cov=src --cov-fail-under=85` (uv 0.13.8) | yes | 1406 passed; coverage 97.59% |
| actionlint 1.7.12 on the three changed workflows (ignoring only its unknown-label message for `ubuntu-26.04`) and zizmor 1.31.1 `--offline .github/workflows` | yes, actionlint without shellcheck | actionlint: no findings (shellcheck is not installed here; the shell lines changed only in a version number and a hash). zizmor: no findings |
| hadolint on the Dockerfile | **no** | hadolint is not installed in this session; the only Dockerfile change is the uv image's tag and digest |
| Docker image build, and CI itself on uv 0.13.8 | **no** | no Docker daemon here. The pull request run is the real test of the image build and of `ci.yml`'s uv check with `docker buildx` |
| `make e2e` | **no** | no Playwright browser is installed here, and this change touches neither the pane nor the API |

## Run 2026-11-14 (a `NOTICE` file; the owner's request of 2026-11-14)

A documentation-only change: a new root `NOTICE`, a link to it from the README's licence line and a `CHANGELOG.md`
entry. No code, workflow, image or dependency changes. Every statement in `NOTICE` was checked against this repository
(`LICENSE`, `pyproject.toml`, `uv.lock`, `infrastructure/docker/Dockerfile`, `.github/workflows/publish-images.yml`,
`web/theme.css`, `samples/README.md`, `docs/adr/0001-lab-edition-never-calls-azure.md`) and, for the engine's licence, the
`license = "MIT"` line of `packages/cloud-crawler-core/pyproject.toml` at the App's `v0.1.1` tag. Toolchain: Linux cloud
session, uv-managed CPython 3.15.2.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv sync --all-packages` | yes | installed |
| `uv run ruff check . && uv run ruff format --check .` | yes | `All checks passed!`, `83 files already formatted` |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 1406 passed on the branch as first written; 1757 passed after `main` (round three of the workflow runtime check, #79, and Python 3.15.2, #80) was merged in; coverage 97.59 percent both times |
| Docker image build | **no** | the change adds no file the image copies |

## Run 2026-11-14 (Python 3.15.2 is the minimum; owner decision 2026-11-14)

`requires-python` moves from `>=3.15.1,<3.16` to `>=3.15.2,<3.16`, the latest stable 3.15 release, and `make setup` pins
the 3.15 line with `--no-project`. Linux cloud session, CPython 3.15.2, uv 0.13.8 (the version CI uses). Branch
`claude/python-3.15.2`, from `main` at `4db5588`.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv lock` (uv 0.13.8) | yes | `Resolved 52 packages`; only the lock's `requires-python` line changed; no package version moved |
| `make setup` | yes | exit 0 with `uv python pin --no-project 3.15`; before that change `uv python pin 3.15` stopped with "The requested Python version `3.15` is incompatible with the project `requires-python` value of `>=3.15.2, <3.16`" |
| `uv sync --all-packages`, `ruff check .`, `ruff format --check .`, `scripts/check_release_version.py`, `uv lock --check` | yes | `Checked 51 packages`; `All checks passed!`; 83 files already formatted; `release version consistent: 0.3.1`; exit 0 |
| `pytest -q --cov=src --cov-fail-under=85` | yes | 1406 passed on the branch as first pushed; 1757 passed after `main` (round three of the workflow runtime check, #79) was merged in; coverage 97.59% both times, including `test_wheel_accepts_every_python_the_project_allows` against the pinned `v0.1.1` wheel |
| The App's next wheel against this range | yes, from the App's branch `claude/python-3.15.2` | a wheel built there says `Requires-Python: <3.16,>=3.15.2`, which covers every Python this range allows |
| Docker image build, `make e2e`, the linters | **no** | no Docker daemon or Playwright browser here; no Dockerfile, workflow, pane or API file changed |

## Run 2026-11-14 (round three of the workflow runtime check; HCW-HybridCloudWorks#1707)

`tests/security/test_workflow_runtime_setup.py` is replaced by round three of the check, from the canonical Python copy in HCW-NetworkEyes_App (merged as `9b96396`, [HCW-NetworkEyes_App#399](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/399)), which is kept the same as the website's `scripts/workflow-runtime-setup.test.mjs` (merged as `4be949f`, [HCW-HybridCloudWorks#1722](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1722); issue [HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). Only this repository's own lists differ, and the wrapping of the docstring and comment lines that ran past this repository's 120 columns; the 17 one-line YAML texts the new tests feed the reader, which ran past 120 columns too, are written as adjacent strings, which Python joins into the same value. Run from `main` at `c3cb7cb`. Toolchain: Linux cloud session, CPython 3.15.2, the session's uv 0.11.32.

| Check | Executed here | Result |
| --- | --- | --- |
| The port's code against HCW-NetworkEyes_App's copy at `9b96396` | yes | the two files' syntax trees are identical once the docstrings and the four lists (`RUNNER_DEFAULT_ALLOWED`, `INDIRECT_RUNTIME`, `PIPX_ALLOWED`, `BELOW_FLOOR_ALLOWED`) are set aside; the four lists are the same as on `main`; the docstrings have the same words, except the module docstring's paragraph saying this file is a copy |
| `uv sync --all-packages`, `ruff check .`, `ruff format --check .` | yes | `Checked 51 packages`; `All checks passed!`; 83 files already formatted |
| `pytest -q --cov=src --cov-fail-under=85` | yes | 1608 passed; coverage 97.59%. `tests/security/test_workflow_runtime_setup.py` alone: 901 passed (699 before), at this pull request's first push; after the fixes below, 1756 passed and 1049 in that file |
| The check over this repository's workflows, old copy (`main`) against new | yes | the same findings as the copy on `main`, file by file (8 workflows, no composite action): no step reported, no `pipx` problem, no set-up step below 3.15 or 26. Its lists stay empty |
| The same answers as the canonical copy | yes | the 12,975 cases of the round-three harness, the 348 inputs of the round-three review, the 66,583 cases of round two and the 199 cases of the round-three case files (command reading with its two shell texts and the `sudo` reading, the `pipx` check, the condition rules, and made-up workflows read for unset steps, `pipx` problems and floor problems): 0 disagreements with HCW-NetworkEyes_App's copy at `9b96396`, and none between the three add-ons' copies |
| The name `UNSET`, which round three gives to a marker for an unset variable and which the end of the file reuses for the list of reported steps | yes | the same as the canonical copy, kept as it is there. Every use of the marker compares by identity, and on the 49,652 `pipx` and workflow cases above the canonical copy gives the same answers with the marker as a fresh object, as an empty list and as the list it ends up as |
| The website's JavaScript copy driven over the same cases | **no** | the canonical copy's own run reports the two agree on these case sets |
| After Copilot's review of the round-3 pull requests, a review of those fixes and Copilot's second round: the fixes from HCW-NetworkEyes_App `ef14b90` (a `sudo` inside a script `sudo` runs), `82b9258` (five more), `2de76af` (`env -u PATH`, `command -p`, free-threaded names), `55e94dd` and `85fe01c` (the second round), against the canonical copy at `85fe01c` | yes | identical syntax trees once the docstrings and the four lists are set aside, as before; the new made-up workflows and refused texts are written as adjacent strings |
| After the reviews: `ruff check .`, `ruff format --check .`, `pytest` as above | yes | `All checks passed!`; 83 files already formatted; 1756 passed; coverage 97.59%. The file alone: 1049 passed (901 before these fixes). The new tests and changed cases, each added to the file as it was before them: 49 of 86 fail for the first six fixes, 25 of 41 for the review's (its longer timing test among them), 19 of 1049 for Copilot's second round |
| After the reviews: the same answers as the canonical copy | yes | the 49,200 generated cases of these changes, the 4,844 nested-sudo cases and the 348 inputs of the round-three review: 0 disagreements with HCW-NetworkEyes_App's copy at `85fe01c`, and none between the three add-ons' copies; of the 348, one answer moved with the pre-PR review's fix and moved back with Copilot's second round (`pipx run --python python3.15t x` is reported again) |
| After the review: the check over the workflows of all nine HCW repositories | yes | the same findings before and after the change, and the same as the canonical copy's, repository by repository |
| gitleaks (the secret scan `security.yml` runs) | **no** | not installed here; `tests/security/test_no_secrets.py` ran in the suite above |
| actionlint, zizmor, and CI on GitHub | **no** | no workflow changed; CI runs when a pull request is opened |
| `make e2e` | **no** | this change touches neither the pane nor the API |

## Run 2026-11-14 (round four of the workflow runtime check; HCW-HybridCloudWorks#1707)

`tests/security/test_workflow_runtime_setup.py` takes round four of the check from the canonical Python copy in HCW-NetworkEyes_App (`0b28c39` on its branch `claude/runtime-round4-1707`, [HCW-NetworkEyes_App#403](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/403)), which is kept the same as the website's copy (merged as `95b2aac5`, [HCW-HybridCloudWorks#1725](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1725); issue [HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). Only this repository's own lists differ, and the wrapping of the lines that ran past this repository's 120 columns: the new made-up workflows are written as adjacent strings, which Python joins into the same value, and one docstring line is wrapped one word earlier. Run from `main` at `5526d09`. Toolchain: Linux cloud session, CPython 3.15.2, uv 0.13.8.

| Check | Executed here | Result |
| --- | --- | --- |
| The port's code against HCW-NetworkEyes_App's copy at `0b28c39` | yes | identical syntax trees once the docstrings and the four lists (`RUNNER_DEFAULT_ALLOWED`, `INDIRECT_RUNTIME`, `PIPX_ALLOWED`, `BELOW_FLOOR_ALLOWED`) are set aside, as on `main` against the canonical copy before round four; the same 109 test functions in the same order; the module docstring has the same words, except the paragraph saying this file is a copy |
| `uv sync --all-packages`, `ruff check .`, `ruff format --check .` | yes | `Checked 51 packages`; `All checks passed!`; 83 files already formatted |
| `pytest -q --cov=src --cov-fail-under=85` | yes | 1837 passed; coverage 97.59%. `tests/security/test_workflow_runtime_setup.py` alone: 1129 passed (1049 before) |
| The same answers as the canonical copy | yes | the 60,632 generated cases of round four and its review rounds (command reading, `sudo` reading, `pipx`, the floor, `shell:` words, and made-up workflows read for unset steps, `pipx` problems and floor problems): 0 disagreements with HCW-NetworkEyes_App's copy at `0b28c39`, and none between the three add-ons' copies |
| The check over the workflows of every HCW clone in this session (23 folders, these round-four copies included) | yes | the same findings as the canonical copy's, folder by folder, and the same as the canonical copy before round four; here, no step reported, no `pipx` problem, no set-up step below the floor |
| gitleaks (the secret scan `security.yml` runs) | **no** | not installed here; `tests/security/test_no_secrets.py` ran in the suite above |
| actionlint, zizmor, and CI on GitHub | **no** | no workflow changed; CI runs when the pull request is opened |
| `make e2e` | **no** | this change touches neither the pane nor the API |

## Run 2026-11-14 (`docs/whats-new-upstream.md` records the App's merge; HCW-HybridCloudWorks#1707)

A documentation-only change: the two 2026-11-14 entries of `docs/whats-new-upstream.md` said the App's Python 3.15.2
pull request was not open and the App's runtime-check copy was not at round four. Both landed in
[HCW-CloudCrawler_App#91](https://github.com/saulpatinojr/HCW-CloudCrawler_App/pull/91), merged on 2026-11-14 (merge
commit `9b32b20`), which the entries now say, and
[HCW-NetworkEyes_App#403](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/403), described as open, is marked
merged. Read through the API on 2026-11-14: both pull requests `merged: true`, and the App's newest release is still
`v0.1.1`. Run from `main` at `7e0d97a`. Toolchain: Linux cloud session, CPython 3.15.2, uv 0.13.8.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv sync --all-packages`, `uv run ruff check .`, `uv run ruff format --check .` | yes | installed; `All checks passed!`; 83 files already formatted |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 1837 passed; coverage 97.59% |
| Docker image build, `make e2e`, hadolint, actionlint, zizmor | **no** | no code, image, workflow, pane or API file changed |
| CI on GitHub | **no** | runs when the pull request is opened |

## Run 2026-11-14 (round five of the workflow runtime check, the last planned round; HCW-HybridCloudWorks#1707)

`tests/security/test_workflow_runtime_setup.py` takes round five of the check from the canonical Python copy in HCW-NetworkEyes_App (merged as `6e7f5c0`, [HCW-NetworkEyes_App#405](https://github.com/saulpatinojr/HCW-NetworkEyes_App/pull/405)), which is kept the same as the website's copy (merged as `5a7e7f4a`, [HCW-HybridCloudWorks#1726](https://github.com/saulpatinojr/HCW-HybridCloudWorks/pull/1726); issue [HCW-HybridCloudWorks#1707](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1707)). Only this repository's own lists differ, and one new test's one-line workflow, written as adjacent strings (which Python joins into the same value) to fit 120 columns. Run from `main` at `a233275`. Toolchain: Linux cloud session, CPython 3.15.2, uv 0.13.8.

| Check | Executed here | Result |
| --- | --- | --- |
| The port's code against HCW-NetworkEyes_App's copy at `6e7f5c0` | yes | identical syntax trees, function by function (208 functions) and as a whole, once the docstrings and the four lists (`RUNNER_DEFAULT_ALLOWED`, `INDIRECT_RUNTIME`, `PIPX_ALLOWED`, `BELOW_FLOOR_ALLOWED`) are set aside; the same 114 test functions in the same order; a word-by-word comparison shows the differences from before round five unchanged, plus line wrapping only |
| `uv sync --all-packages`, `ruff check .`, `ruff format --check .` | yes | `Checked 51 packages`; `All checks passed!`; 83 files already formatted |
| `pytest -q --cov=src --cov-fail-under=85` | yes | 1842 passed; coverage 97.59%. `tests/security/test_workflow_runtime_setup.py` alone: 1134 passed (1129 before) |
| The same answers as the canonical copy | yes | the 94,952 generated cases of round five and the rounds before it (command reading, `sudo` reading, `pipx`, the floor, `shell:` words, and made-up workflows read for unset steps, `pipx` problems and floor problems): 0 disagreements with HCW-NetworkEyes_App's copy at `6e7f5c0`, and none between the five ported Python copies (before this change: 10,084) |
| The check over the workflows of every HCW clone and worktree in this session (386 workflow and composite-action files) | yes | the same findings as the canonical copy's, file by file |
| gitleaks (the secret scan `security.yml` runs) | **no** | not installed here; `tests/security/test_no_secrets.py` ran in the suite above |
| actionlint, zizmor, and CI on GitHub | **no** | no workflow changed; CI runs when the pull request is opened |
| `make e2e` | **no** | this change touches neither the pane nor the API |

## Run 2026-11-23 (release 0.3.2 prepared: the image rebuilt for Debian's `glibc` fix)

This run prepares the version bump only and publishes nothing. The release exists so that the lab image is built again
and its Debian upgrade step picks up the fixed `glibc` (`libc6` and `libc-bin` `2.41-12+deb13u5`) for CVE-2026-19499
and CVE-2026-5435, the two high findings the website's image scan reported on `img-cc-lab-addon:v0.3.1`
([run 45092780931](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/45092780931), job "Scout
cloud-crawler"). Toolchain: Linux cloud session, a scratch environment on uv-managed CPython **3.15.0b4** (which
`requires-python`, 3.15.2 or later, refuses for `uv sync`; uv had no 3.15.2 to download), filled from
`uv export --frozen --no-hashes --all-groups --all-extras --no-emit-project` (uv 0.11.32, the session's; CI uses
0.13.8), engine wheel included; tests run with `PYTHONPATH=src`.

| Check | Executed here | Result |
| --- | --- | --- |
| The version in every place that says it: `pyproject.toml`, `uv.lock` (the `cloud-crawler-lab` entry), `__version__` | yes | all `0.3.2`. `uv lock` could not run here (no 3.15.2 interpreter), so the lock's one project-version line was changed by hand; `ci.yml`'s `uv lock --check` verifies it |
| `python scripts/check_release_version.py`, `--rehearse` and `--tag v0.3.2` | yes | `release version consistent: 0.3.2`, then twice `release version consistent: 0.3.2, tag v0.3.2`, all exit 0 (the changelog has a dated `[0.3.2]` section and nothing under `[Unreleased]`) |
| `ruff check .`, `ruff format --check .` | yes | `All checks passed!`, `83 files already formatted` |
| `pytest -q --cov=src --cov-fail-under=85` | yes | 1842 passed; coverage 97.59 percent |
| Nothing in the application changed since `v0.3.1` | yes | `git diff v0.3.1 origin/main` is empty for `src/`, `web/`, `samples/` and `docs/api/` |
| Debian's fix is in the archive | yes, read-only | the [Debian security tracker](https://security-tracker.debian.org/tracker/CVE-2026-19499) lists both CVEs as fixed for trixie in `glibc 2.41-12+deb13u5`; the main `trixie` `Packages` index on deb.debian.org for amd64 and arm64 carries `libc6` and `libc-bin` at that version, and its `Release` file says Debian 13.8, dated 2026-11-21 |
| The base image has no newer build | yes, read-only | Docker Hub's tag record and mirror.gcr.io both give `sha256:65a65fc7b30b…` for `python:3.15.2-slim-trixie`, the digest pinned here and in the website's `lab-image/versions.env`; its linux/amd64 image was pushed on 2026-11-05, before Debian 13.8. Docker Hub's registry itself answered the anonymous manifest request with HTTP 429 (too many requests), so its `Docker-Content-Digest` header was not read |
| The image's final stage applies Debian's updates at build time | yes, static | `infrastructure/docker/Dockerfile` lines 49 and 50 (`apt-get update` then `apt-get upgrade -y`) in the `lab` stage; `publish-images.yml` builds with no `cache-from`, so the layer is rebuilt on every run rather than reused |
| Docker build, Trivy scan, the publish dry run on the merged commit | **no**, after the merge | no Docker daemon here; CI's `image` job builds the image on the pull request, and the manual run of `publish-images.yml` on the merge commit builds, checks the boundary and scans (its header says a manual run never pushes); its Trivy step is the first check that `glibc` is fixed |
| Push, provenance, SBOM, attestation, digest | **no**, CI on a `v*` tag only | the `v0.3.2` tag is the owner's call |

## Run 2026-12-02 (release 0.3.3 prepared: the image rebuilt for Debian's `libzstd1` fix)

This run prepares the version bump only and publishes nothing. The release exists so that the lab image is built again
and its Debian upgrade step picks up the fixed `libzstd1` (`1.5.7+dfsg-1+deb13u1`) for CVE-2026-124851, the one high
finding with a fix available that the website's weekly image scan reported on `img-cc-lab-addon:v0.3.2`
([run 46595476556](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/46595476556), tracked in
[HCW-HybridCloudWorks#2009](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/2009)). Toolchain: Linux cloud
session, no Docker daemon; its only Python 3.15 is uv-managed CPython **3.15.0b4**, which `requires-python` (3.15.2 or
later) refuses, so `uv sync`, `uv lock --check` (also tried with `--python-preference only-managed`; uv 0.11.32) and
the tests could not run here. CI on the pull request is the evidence for them.

| Check | Executed here | Result |
| --- | --- | --- |
| The version in every place that says it: `pyproject.toml`, `uv.lock` (the `cloud-crawler-lab` entry), `__version__` | yes | all `0.3.3`. `uv lock` could not run here (no 3.15.2 interpreter), so the lock's one project-version line was changed by hand, the same way as for `0.3.2`; `ci.yml`'s `uv lock --check` verifies it |
| `python scripts/check_release_version.py` (on 3.15.0b4), plain, `--rehearse --ancestor-of origin/main` and `--tag v0.3.3` | yes | `release version consistent: 0.3.3`, then twice `release version consistent: 0.3.3, tag v0.3.3`, all exit 0 (the changelog has a dated `[0.3.3]` section and nothing under `[Unreleased]`). The rehearsal ran on the working tree before the commit, while `HEAD` was still `origin/main`; on the branch its "commit is on main" check is expected to fail until the merge |
| `ruff check .`, `ruff format --check .` (ruff 0.17.6) | yes | `All checks passed!`, `84 files already formatted` |
| Nothing in the application changed since `v0.3.2` | yes | `git diff v0.3.2 origin/main` is empty for `src/`, `web/` and `samples/` |
| The image's final stage applies Debian's updates at build time | yes, static | `infrastructure/docker/Dockerfile` lines 49 and 50 (`apt-get update` then `apt-get upgrade -y`) in the `lab` stage; `publish-images.yml` builds with no `cache-from`, so the layer is rebuilt on every run and not reused. The build therefore installs whatever `libzstd1` Debian's archive serves that day |
| The base image is the website's current pin | yes, static | `infrastructure/docker/versions.env` and both `FROM` lines say `python:3.15.2-slim-trixie@sha256:08a4c22c92b7…` (moved on 2026-12-01, #121) |
| Debian's fix is in the archive | **no** | this session's proxy refuses `deb.debian.org` and `security-tracker.debian.org` (HTTP 403). The scan itself lists the fixed version, and the dry run's Trivy step is the check |
| `uv sync --all-packages`, `uv lock --check`, `pytest -q --cov=src --cov-fail-under=85` | **no** | no Python 3.15.2 here; CI runs them on the pull request |
| Docker build, Trivy scan, the publish dry run on the merged commit | **no**, after the merge | no Docker daemon here; CI's `image` job builds the image on the pull request, and the manual run of `publish-images.yml` on the merge commit builds, checks the boundary and scans (its header says a manual run never pushes); its Trivy step is the first check that `libzstd1` is fixed |
| Push, provenance, SBOM, attestation, digest | **no**, CI on a `v*` tag only | the `v0.3.3` tag is the owner's call |

## Run 2026-12-05 (dependencies brought up to date)

The owner asked for every dependency to be brought up to date. This run moves the Python packages (`pyproject.toml`
pins and `uv.lock`) and the GitHub Actions pins; it does not touch the engine pin, the base image or the Dockerfile.
Toolchain: Linux cloud session, no Docker daemon. uv 0.13.8 (the version `ci.yml` pins, installed with pip into a
scratch environment) with uv-managed CPython 3.15.2 (`uv python install 3.15`), so, unlike the previous run, the lock
and the tests ran here.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv lock --upgrade`, then `uv lock --check` | yes | the lock re-resolved (52 packages); the check passes |
| `uv sync --all-packages` | yes | installed from the new lock |
| `uv run ruff check .`, `uv run ruff format --check .` | yes | `All checks passed!`; 84 files already formatted |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 1851 passed, 1 warning; coverage 97.59% (gate 85%) |
| `pip-audit --strict` on the runtime set, exported as `security.yml` does | yes | `No known vulnerabilities found` |
| actionlint 1.7.12 and zizmor 1.31.1 (`--offline`, the repository's config), the versions and digests `ci.yml` pins | yes | actionlint: no findings; zizmor: `No findings to report` |
| Each new action pin is the tag it names | yes | `git ls-remote` on each action's repository: `setup-node` `v7.2.0` is `8fccf151…`, `claude-code-action` `v1.0.295` peels to `55f40d5a…`, `codeql-action` `v4.39.5` peels to `915412ff…` |
| hadolint, an image build, Trivy | **no** | no Docker daemon here and no Dockerfile changed; CI's `lint` and `image` jobs run them on the pull request |

The one test warning is new and harmless: opentelemetry-api 1.46 marks `opentelemetry._logs` as deprecated, and
fastapi 0.165.1 (the newest release) still imports it. It goes away when fastapi moves to the new name.

## Run 2026-12-16 (release 0.3.4 prepared: the image republished on `python:3.15.3-slim-trixie`)

This run prepares the version bump only and publishes nothing. The release exists so that the lab image is published
again on the `python:3.15.3-slim-trixie` base image that `main` already uses (pull request 132). The published
`img-cc-lab-addon:v0.3.3`, which the website's lab host pins, was built on `python:3.15.2-slim-trixie`, and the
website's weekly Docker Scout check fails on it for two high-severity `glibc` vulnerabilities with a fix available,
CVE-2026-136270 and CVE-2026-84243, fixed in Debian's `2.41-12+deb13u6`
([run 49742442018](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/49742442018)). Toolchain: Linux
cloud session, no Docker daemon; uv 0.13.8 (the version `ci.yml` pins, run with `uvx uv@0.13.8`) with uv-managed
CPython 3.15.2.

| Check | Executed here | Result |
| --- | --- | --- |
| The version in every place that says it: `pyproject.toml`, `uv.lock` (the `cloud-crawler-lab` entry), `__version__` | yes | all `0.3.4`; `uvx uv@0.13.8 lock` rewrote the lock's one line (`Updated cloud-crawler-lab v0.3.3 -> v0.3.4`) and `uv lock --check` passes |
| `uv sync --all-packages` | yes | installed from the lock |
| `uv run ruff check .`, `uv run ruff format --check .` | yes | `All checks passed!`; `84 files already formatted` |
| `uv run python scripts/check_release_version.py`, then `--rehearse` | yes | `release version consistent: 0.3.4`, then `release version consistent: 0.3.4, tag v0.3.4`, both exit 0. The rehearsal ran on the working tree before the commit, while `HEAD` was still `origin/main`; on the branch its "commit is on main" check is expected to fail until the merge |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 1851 passed; coverage 97.59 percent |
| Nothing in the application changed since `v0.3.3` | yes | `git diff v0.3.3 origin/main` is empty for `src/`, `web/`, `samples/` and `docs/api/` |
| The base image is the website's current pin | yes, static | `infrastructure/docker/versions.env` and both `FROM` lines of `infrastructure/docker/Dockerfile` say `python:3.15.3-slim-trixie@sha256:b70a7fb3e60c…` |
| Debian's fix is in the new base | **no** | not read here. The NetworkEyes App's Docker Scout gate passed on 2026-12-16 on the same `python:3.15.3-slim-trixie` base, which points to the fixed `glibc`; the dry run's scan on the merge commit is the check for this image |
| Docker build, Trivy scan, the publish dry run on the merged commit | **no**, after the merge | no Docker daemon here; CI's `image` job builds the image on the pull request, and the manual run of `publish-images.yml` on the merge commit builds, checks the boundary and scans (its header says a manual run never pushes) |
| Push, provenance, SBOM, attestation, digest | **no**, CI on a `v*` tag only | the `v0.3.4` tag is the owner's call |

## Run 2026-12-17 (documents: the live version stated, the documents the sibling add-ons have; then a picture, the "not an audit" line and three stale statements)

In the first change of the day, nothing in the application, the pane, the image or a workflow changed. `README.md` now says the current version is
0.3.4 and that the website pins it; the `core-update.yml` line under "Limitations recorded" now says `v0.1.1`; and seven
documents were added (`AGENTS.md`, `docs/README.md`, `docs/demo/`, `docs/deployment/`, `docs/security/`). Toolchain:
Linux cloud session, no Docker daemon; uv with uv-managed CPython 3.15.3.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv sync --all-packages` | yes | installed; the engine wheel `cloud-crawler-core` 0.1.1 came from the App's release |
| `uv run ruff check . && uv run ruff format --check .` | yes | `All checks passed!`, `85 files already formatted` |
| `uv run python scripts/check_release_version.py` | yes | `release version consistent: 0.3.4` |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 1851 passed; coverage 97.59 percent. The run included the new files: `tests/security/test_no_secrets.py` reads every file Git tracks or would track |
| Relative links in the new and changed Markdown files | yes, by a short script | 31 links, none broken |
| `git diff --check` (stray spaces, conflict markers) | yes | clean |
| The website's row pins `v0.3.4` | yes, read | `image_tag: "v0.3.4"` in the `cloud-crawler` entry of the website's `lab-host/ansible/group_vars/all.yml` on its `main` |
| The tag `v0.3.4` exists | yes, read | `git ls-remote --tags origin` lists `refs/tags/v0.3.4` on commit `92c18de` |
| Each statement in the new documents | yes, read | checked against `src/cloud_crawler_lab`, `web/`, the Dockerfile, the workflows, `docs/api.md`, the engine wheel installed here, and the website's `addons` role |
| That the lab host runs `v0.3.4` now | **no** | the playbook run is the owner's, on the host; nothing here can read it |
| The pane's steps in a real browser | **no** | no browser suite in this repository; the user guide was written from `web/index.html` and `web/app.js` |
| Markdown lint | **no** | the linter runs through Qlty, which is not installed here |
| hadolint, an image build, Trivy | **no** | no Docker daemon here, and no Dockerfile or workflow changed |

### Later the same day: a picture in the README, the "not an audit" line, and three stale statements

One line of application text changed: `NOT_AN_AUDIT_LINE` in `src/cloud_crawler_lab/analysis.py` no longer says "in
this bundle", because the lab has no archive: `FILES` in `src/cloud_crawler_lab/routes/uploads.py` names three
separate files (`report.md`, `report.json`, `NOT-AN-AUDIT.md`) and no route serves a zip. The line now reads "Not an
audit. NOT-AN-AUDIT.md, one of the three report files, says what the verdicts do and do not mean." It still opens with
"Not an audit" and is still in the pane, the upload answer, the full result, `report.md` and `report.json`. Nothing
else in the application, the pane's files, the image or a workflow changed, and the version is still 0.3.4: the live
tool keeps the old line until the owner cuts the next version tag. `README.md` shows the pane after a run on the
built-in sample (`docs/assets/cloud-crawler-sample-result.png`). Toolchain as above, plus Chromium driven by
Playwright for the picture.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv sync --all-packages` | yes | 52 packages resolved, nothing to install |
| `uv run ruff check . && uv run ruff format --check .` | yes | `All checks passed!`, `85 files already formatted` |
| `uv run python scripts/check_release_version.py` | yes | `release version consistent: 0.3.4` |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 1851 passed; coverage 97.59 percent. No test was changed: none asserted the words "in this bundle" (`tests/unit/test_upload_api.py` checks that the line contains "Not an audit" and that `report.md` ends with "what the verdicts do and do not mean.", both still true) |
| The new line in a real browser | yes, 1280 x 900, light | The lab was started on `127.0.0.1` with `CC_ALLOW_NO_TURNSTILE=1` (local only), the sample was run, and the banner read the new line; that view is the picture in `README.md` |
| The picture shows only sample data | yes, read | It shows counts, the four claims of the starter decision and the file name `sample-resource-graph.json`; no resource name or id is inside the pictured part. On the whole page the only subscription id is `00000000-0000-0000-0000-000000000001`; the other identifiers are the ids the lab makes up for the run |
| The website's row pins `v0.3.4` | yes, read again | `image_tag: "v0.3.4"` and `image_digest: "sha256:cd691659…"` in the `cloud-crawler` entry of the website's `lab-host/ansible/group_vars/all.yml` (the local checkout's copy is identical to its `origin/main`); the comment above the entry gives the dates of the earlier pins, which `docs/website-integration/integration-guide.md` now repeats |
| The website's catalogue row | yes, read | `status: 'available'`, the summary says "or your Terraform" and `technology` carries `terraform`, as the guide says |
| Which version the lab host answers with today | **no** | the live host was not called; the playbook runs are the owner's |
| A browser suite | **no** | this repository has none (`tests/` holds unit, contract, security and acceptance tests) |
| Docker build, the image scan, the publish dry run | **no** | no Docker daemon here; no Dockerfile or workflow changed |


## Limitations recorded

- The upload route exists (run 2026-10-26, issue 16). There is no MCP server and no trusted-caller session API yet; they
  are later releases (website proposal, section 22).
- Terraform reading needs engine 0.1.1, released by the App on 2026-11-04 and pinned here. This repository is
  adapted to it (issue 29): the response, the pane and the documents say the engine reads Terraform, and the tests hold
  it to that, with the same limits, human check and content-free logs as an export (run of 2026-11-05). The first
  published image with Terraform reading was the tag `v0.3.0`, published on 2026-11-05; the website's lab-host row
  pinned it from that day and its catalogue row says "or your Terraform" and `terraform` again. Every image since
  reads Terraform too, including `v0.3.4`, the one the row pins today (read on 2026-12-17 in the website's
  `lab-host/ansible/group_vars/all.yml`). The lab host's playbook runs are the owner's and are not recorded here.
- The `eyJ` guard (`MAX_TOKEN_STARTS`) is gone: engine 0.1.1's secret-shape pattern is linear (App ticket 53), and
  `tests/security/test_upload_abuse.py` now proves a 2.6 MB upload of `eyJ` runs is accepted in under three seconds
  with no thread stalled.
- `security/redaction.py` is a thin layer over the engine's module (the old copy had drifted; see
  `docs/whats-new-upstream.md`), plus the ten words only the lab logs.
- `core-update.yml` (the workflow that opens a pull request when the App publishes a newer engine) compares the
  `# CORE_REF` line of `pyproject.toml` with the App's latest release. That line says `v0.1.1` today, and `v0.1.1` is
  the App's latest release, so the scheduled run is built to report "already at v0.1.1" and stop. The move from `v0.1.0`
  to `v0.1.1` was made by hand (pull request 51, from the branch `fix/python-315-base`, with
  `scripts/bump_core_pin.py`; see the entry of 2026-11-04, 21:30 UTC in `docs/whats-new-upstream.md`), not by the
  workflow, whose own branches are named `core-update/<tag>`. So the workflow's bump path has still never opened a real
  pull request here. (Statement corrected on 2026-12-17; it used to say `v0.1.0`.)
- When a newer release exists, `core-update.yml` opens the pull request with a GitHub App token (the HCW Main Admin App: its client ID is the repository variable
  `HCW_MAIN_ADMIN_CLIENT_ID`, its private key the repository secret `HCW_MAIN_ADMIN_PRIVATE_KEY`), not `GITHUB_TOKEN`, so the required checks run on the pull request itself. That path is
  covered by `tests/security/test_core_update_app_token.py` (static) and was linted with actionlint and zizmor; it has not
  yet opened a real bump pull request here. Since 2026-10-31 the workflow has two jobs and the key is only in the second,
  which runs no project or engine code (run of 2026-10-31 above); that layout has not run on GitHub yet, and actionlint
  was not run on it. To prove the credential without a release to adopt:
  `gh workflow run core-update.yml -R saulpatinojr/HCW-CloudCrawler_AddOn --ref main -f probe=true`.
  The App key lives only as the repository secret `HCW_MAIN_ADMIN_PRIVATE_KEY` and is never printed. To rotate it,
  generate a new private key on the settings page of the App (https://github.com/settings/apps), replace the secret in every repository that holds the key (this one:
  https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/settings/secrets/actions; the App is installed on the four
  add-on repositories, so check the other three; HCW-CloudCrawler_App and HCW-CloudAssessor_App, where the owner decided on 2026-11-04
  to install it too, hold a separate key as Dependabot secrets and are rotated on their own), then delete the old key on the settings page of the App.
  The settings page can hold several keys, so a separate key per repository lets you revoke one without
  touching the others.
  **Accepted risk, so nobody has to rediscover it.** A repository secret can be read by any workflow that runs from a branch
  someone with write access can push, so `base-update.yml` is a second reader of the key beside `core-update.yml` (both can
  be started by hand with `workflow_dispatch`), and the base-update proof depends on that: it runs the workflow from a
  throwaway branch. As of 2026-10-27, only the owner can push here. The App is installed on the four add-on repositories (and, since 2026-11-05, on HCW-CloudCrawler_App and HCW-CloudAssessor_App, as decided on 2026-11-04; its first run there is the proof tracked on HCW-CloudCrawler_App issue #70), and both
  workflows ask the token action for this repository only (`repositories: ${{ github.repository }}`) with Contents and Pull
  requests write; a token lasts one hour. A modified workflow on another branch could ask for more: the limit is then whatever
  the App was granted when it was installed (that list is on the App's settings page, https://github.com/settings/apps, and is
  not repeated here because a session cannot read it), which is why the key is a risk. The owner decided on 2026-10-26 to leave the key as a repository secret
  ([HCW-HybridCloudWorks#1410](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1410)); the stronger options
  (an environment limited to `main`, or a separate App installation for each repository) can be reopened if the key is ever
  suspected leaked. A separate key for each repository on the same App is not one of them: it helps rotation (one key can be
  revoked without touching the others) but it does not shrink what a stolen key can reach, because every key authenticates the
  same App, and that App is installed on all four add-on repositories and, since 2026-11-05, on HCW-CloudCrawler_App and HCW-CloudAssessor_App too
  (their lockfile workflow pushes with it, HCW-CloudCrawler_App issue #70). A stolen key could then reach those
  two repositories as well, though `main` in both still needs a pull request with an approval of its latest push. An environment limited to `main` would also stop the
  base-update proof, which needs a run from a branch.
  Auto-merge of a
  bump needs the repository setting "Allow auto-merge" and the variable `CORE_AUTOMERGE=true`; on 2026-10-26 (UTC) neither was set here. "Allow auto-merge" has since been turned on,
  but `CORE_AUTOMERGE` is still not set, so a bump waits for a person to merge it. Since pull request 44, auto-merge
  (once the variable is `true`) is turned on for every bump, `compatible` or not, and waits for the required checks.
- Human verification is wired to the upload route and tested with a stand-in verifier; it has not been exercised against a
  real site key and secret (see the 2026-10-26 run).
- The base-image digest is the website's current pin (moved on 2026-10-26; before that, the Cloud Assessor AddOn's pin of
  2026-10-16), and the uv-image digest is the Cloud Assessor AddOn's verified pin of 2026-10-16; CI
  re-resolves the uv digest on every run and the weekly job compares the base with the website's.
- `base-update.yml` (issue [27](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/27)) moves the base image pin to the
  website's pin by opening a pull request, with the same HCW Main Admin App credential as `core-update.yml`. It is a port, not a
  new design: its five files (`.github/workflows/base-update.yml`, `scripts/follow_website_base.py`,
  `tests/unit/test_follow_website_base.py`, `tests/unit/test_base_image_pin.py`, `tests/security/test_base_update_workflow.py`)
  were copied byte for byte from the version that was proved live in the Cloud Assessor AddOn on 2026-10-27
  ([the record](https://github.com/saulpatinojr/HCW-CloudAssessor_AddOn/pull/59)). **Verified here:** the copies are
  identical (each file was written from the git blob of the Cloud Assessor file on `main` and `git hash-object --no-filters`
  prints the same blob id for it; a first copy through the contents API's raw download changed one escape sequence in
  `tests/unit/test_follow_website_base.py`, which the blob id caught), and this repository's lint and tests pass with them
  (`ruff check` and `ruff format --check` clean, `uv lock --check` clean, 477 tests passed with 97.59% coverage, 167 of them
  from the three new test files); `core-update.yml`'s probe runs on 2026-10-26 (for example
  [run 40322381612](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/40322381612)) minted the App token for
  this repository. **Not verified here until this repository's own proof has run** (`docs/operations/runbook.md`, "Keeping the
  base image on the website's pin"): that `base-update` runs at all here (it cannot be started until it is on `main`); the first
  scheduled run (07:37 UTC); that the pull request is pushed and opened with that token here (`core-update.yml` has not opened a
  real pull request in this repository either); what the ruleset option "require extra approval for unattributed changes" does to
  a pull request into `main` (the Cloud Assessor proof's pull requests went into a throwaway branch, so it did not show this);
  and that the runner's own `docker buildx` and `python3` behave here as they did there (same runner label, not looked at
  here; since 2026-11-12 `python3` is the one `actions/setup-python` installs, see that run above). The `ci.yml` `lint` job still checks the pin against every `FROM`, and the weekly `base-follows-website` job still
  compares the image and its digest with the website's. That job does not look at the Python version, so it is not a
  full second check: if the website changes only `BASE_PYTHON_VERSION` to another minor line, `base-update` refuses and
  goes red while the weekly job stays green. Watch for failed `base-update` runs on their own
  (`docs/operations/runbook.md`, "When the run is red").
- The labels in `.github/labels.json` and the repository Discussions were not created (the initializer ran with
  `--skip-github`, having no signed-in `gh` here); the owner runs the template's GitHub step once.

## Run 2026-12-18 (image checks for the three findings Debian will not fix in Debian 13)

Two workflows and one test file changed; nothing in the application, the pane or the Dockerfile changed. The `image`
job of `ci.yml` and the boundary step of `publish-images.yml` now fail when the image has a `sqlite3` program
(CVE-2026-119586), `dpkg-source` (CVE-2026-91094), or a `yi_US`, CP1255 or CP1258 locale (CVE-2026-146838), or when
`locale -a` cannot run. The commands are the ones the upstream App's `ci.yml` and `scripts/image-proofs.sh` already use.
Toolchain: Linux cloud session, no Docker daemon; uv 0.13.17 with uv-managed CPython 3.15.3.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv sync --all-packages` | yes | installed |
| `uv run ruff check . && uv run ruff format --check .` | yes | `All checks passed!`, `85 files already formatted` |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 1853 passed; coverage 97.59 percent |
| The new test fails when a check is removed | yes, by deleting each of the three command lines from each workflow in turn | `tests/security/test_publish_images_release_guard.py` failed in all six cases and passed with the files restored |
| actionlint on `ci.yml` and `publish-images.yml` | yes | exit 0, no findings |
| The locale command on this session's own shell | yes | exit 1 (no such locale), the answer a good image gives |
| `git diff --check` | yes | clean |
| The checks against the built image | **no**, CI only | no Docker daemon here; the `image` job builds the image on this pull request and runs them |

## Run 2026-12-18 (an accepted-risk register for the image scan)

The image scan in `publish-images.yml` now runs twice with the same pinned scanner. The first pass, the gate, is
unchanged: a HIGH or CRITICAL problem that has a fix fails the run, and it reads no list of accepted risks. The second
pass, the register pass, also looks at problems with no fix yet, leaves out the ones listed in the new
`.trivyignore.yaml` (each with a reason, an owner and a date to look again), and turns the rest into warnings and a
table in the run's summary without failing the run. The model is the one the upstream App already uses. Toolchain:
Linux cloud session, no Docker daemon; uv 0.13.17 with uv-managed CPython 3.15.3; Trivy 0.69.3 (the workflow's
pinned action installs its own default, 0.70.0).

| Check | Executed here | Result |
| --- | --- | --- |
| `uv sync --all-packages` | yes | installed |
| `uv run ruff check . && uv run ruff format --check .` | yes | `All checks passed!`, `87 files already formatted` |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 1891 passed; coverage 97.59 percent |
| The new test bites | yes, by breaking one thing at a time and restoring it | `tests/security/test_image_scan_register.py` failed for an expired entry, an entry more than 180 days ahead, a wrong owner, a duplicate id, the gate seeing unfixed problems, the register fed to the gate, the register pass able to fail the run, and the register pass installing its own scanner; it passed with the files restored |
| The 14 reasons hold for this image | yes, against `hybridcloudworks/img-cc-lab-addon:v0.3.4` read from its layers (no Docker), and the code on `main` | infocmp, nsenter and mount present; homectl, systemd-homed, getfacl, setfacl, sqlite3, dpkg-source and any Archive::Tar absent; `/etc/fstab` has no entries; the only compiled locale is `C.utf8`; no Python module links libacl; importing the 44 lab and engine modules (engine 0.2.0) loaded neither sqlite3 nor libsqlite3 nor libacl. All 14 were kept |
| Trivy reads the register as intended | yes, Trivy 0.69.3 on the image's files | with `--ignorefile .trivyignore.yaml` no HIGH/CRITICAL problem is left; without the flag, from a folder holding the file, all 14 still show (Trivy does not pick the file up by itself, so the gate cannot read it); the gate's settings find nothing fixable |
| `scripts/image_scan_register.py` on real reports | yes | "Nothing to decide" with the register; 14 warnings without it |
| actionlint, zizmor (`--offline`), yamllint on `.trivyignore.yaml` | yes | no findings |
| `git diff --check` | yes | clean |
| Both passes on a real runner | **no**, CI only | the next manual run of `publish-images.yml` (a dry run that never pushes) shows them |

## Run 2026-12-18 (review fixes to the image scan register)

Review findings on the register change above, fixed in a second commit. The register pass now sets `cache: "false"`,
`TRIVY_SKIP_DB_UPDATE` and `TRIVY_SKIP_JAVA_DB_UPDATE` (so it reuses the database the gate fetched instead of restoring
or downloading it again) and `continue-on-error: true`; the report step runs with `if: always()`; the gate keeps
neither. The report script exits 0 on every input and is never silent: odd report shapes, a report with neither
`Results` nor `SchemaVersion`, and a step summary that cannot be written each become one warning. The wording "never
fails" became "does not fail the run; if it breaks, the report shows a warning". The locale guard's `case` pattern now
names CP1258 in both workflows. Toolchain: Linux cloud session, no Docker daemon; uv 0.13.17 with uv-managed CPython
3.15.3.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv sync --all-packages` | yes | installed |
| `uv run ruff check . && uv run ruff format --check .` | yes | `All checks passed!`, `87 files already formatted` |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 1916 passed; coverage 97.59 percent |
| The new workflow tests bite | yes, one change at a time, then restored | red when `cache: "false"`, either `TRIVY_SKIP_*` setting or `continue-on-error` was removed from the register pass, when the report step's `if:` was not `always()`, when the gate got `continue-on-error` or an `if:`, when a pass set `cache-dir`, when a `TRIVY_` key was put in the workflow or job `env`, when a root `trivy.yml` existed, and when CP1258 was taken out of either workflow's `case` pattern; green restored |
| The new script tests bite | yes | the previous script fails 14 of them (odd shapes, a report with no `Results` or `SchemaVersion`, an unwritable summary, the table-cell escapes); the new one passes all |
| Setuid and setgid files in the image | yes, `hybridcloudworks/img-cc-lab-addon:v0.3.4` (index `sha256:cd691659a0be...`, amd64 manifest `sha256:ae0312d5aed5...`) read from its ten layers with `tar -tvzf` only, whiteouts applied, no Docker, nothing extracted or run | setuid root `-rwsr-xr-x 0/0`: mount, umount, su, passwd, chfn, chsh, gpasswd, newgrp (all `/usr/bin`); setgid `-rwxr-sr-x 0/42`: chage, expiry, `/usr/sbin/unix_chkpwd`; `/var/mail` `drwxrwsr-x 0/8`; nsenter `-rwxr-xr-x 0/0`, not setuid; `/etc/fstab` 37 bytes |
| `LANG=C.UTF-8` source | yes, the image config's `Env` from the registry | set by the python base image (`ENV LANG=C.UTF-8` in its history), not by the Dockerfile |
| The mount(8) man page | **no** | the page could not be fetched in this session, so no register entry rests on its wording; the util-linux entries rest on `cap_drop: ALL` and `no-new-privileges` where the container is started (`docker-compose.yml` lines 22-25 and the website's lab-host addons role), on uid 10001 and on the empty `/etc/fstab` |
| actionlint, zizmor (`--offline`) | yes | no findings |
| yamllint on `.trivyignore.yaml` | yes | no findings (the workflow's 30 long-line and brace findings are the same before and after this change) |
| Both passes on a real runner | **no**, CI only | the next manual run of `publish-images.yml` (a dry run that never pushes) shows them |

## Run 2026-12-18 (Trivy pinned to 0.76.1; the weekly register-expiry reminder)

Two follow-ups to the image scan register. The gate pass in `publish-images.yml` now sets `version: v0.76.1`, because
the pinned `aquasecurity/trivy-action` (`ed142fd0`, v0.36.0) defaults to Trivy v0.70.0, older than 0.72.0 (the plugin
path-traversal fix, GHSA-69fq-xp46-6x23); 0.76.1 is what the upstream App's `scripts/scan-image.sh` uses. New
`.github/workflows/register-expiry.yml` opens one `image-scan-register` issue when a register entry is due within 14
days. Toolchain: Linux cloud session, no Docker daemon; uv 0.13.17 with uv-managed CPython 3.15.3.

| Check | Executed here | Result |
| --- | --- | --- |
| How the action installs the version | yes, read from the action's `action.yaml` at `ed142fd0`, `aquasecurity/setup-trivy` at `3fb12ec1` (v0.2.6) and the install script at `aquasecurity/trivy@75c4dc0f` | `version` (default `v0.70.0`) goes to setup-trivy, whose script downloads the archive from get.trivy.dev and checks its sha256 against `trivy_<version>_checksums.txt` from the GitHub release; with `skip-setup-trivy: true` the register pass installs nothing and its `entrypoint.sh` runs `trivy` from PATH, the binary the gate added |
| The v0.76.1 release has the files the script fetches | yes | `trivy_0.76.1_checksums.txt` lists `trivy_0.76.1_Linux-64bit.tar.gz` (`c7cbe313...`) |
| `uv sync --all-packages` | yes | installed |
| `uv run ruff check . && uv run ruff format --check .` | yes | `All checks passed!`, `88 files already formatted` |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes, with mikefarah yq v4.55.1 on PATH | 1960 passed; coverage 97.59 percent |
| The version test bites | yes, one change at a time, then restored | red with the `version` removed, with `v0.70.0` and with `latest` |
| The reminder's tests bite | yes, one change at a time, then restored | red when the open-issue check was skipped (a second issue would be opened), when `<=` became `<` (an entry due on the last day was missed), when the empty-register, missing-file, blank-line, `null`, id-shape (only `CVE-` or `GHSA-` ids) or date-format checks were removed, when the "close this issue" line was changed (each with the stand-in `yq` and again with the real mikefarah yq v4.55.1), and for each of 15 broken copies of the workflow text (an extra trigger, another schedule, wider permissions, an unpinned action, kept checkout credentials, an expression in the script, another window or label, no open-issue check, a stored token, another runner, a cancelling concurrency group) |
| The yq expression on real yq | yes, mikefarah yq v4.55.1 (what GitHub's runners ship), downloaded to the session's scratch folder | `"\(.expired_at) \(.id)"` prints the 14 `date id` lines of the real register; an empty or absent list prints one line holding a space (the script drops blank lines) and a missing field prints `null` (refused). The obvious `.expired_at + " " + .id` fails on it ("unable to parse duration": an unquoted date is a timestamp); with that expression put back in the workflow, the real-yq test goes red. The whole script test file also passes with this binary in place of the stand-in (`REGISTER_EXPIRY_YQ`) |
| The script end to end with mikefarah yq | yes, stand-in `gh` and `date` (limit 2027-01-18) | the four SQLite entries (2027-01-15) listed as due, label created, open issues counted, one issue created with the expected body |
| actionlint, zizmor (`--offline`) | yes | no findings |
| Either workflow on a real runner | **no**, CI only | the next manual run of `publish-images.yml` shows Trivy 0.76.1 in its log; `gh workflow run register-expiry.yml --ref main` shows the reminder (nothing is due before Monday 2027-01-04). The job runs on `ubuntu-26.04`, like every other workflow here (yq 4.55.1 and gh 2.107.0 are on that image, as reported by the coordinating session; not read here) |

## Run 2026-12-21 (the documentation moves to the HCW documentation site)

Every page of `docs/` moved to the website repository's `docs/addons/cloud-crawler/` folder (written there, not
committed from here); `docs/whats-new-upstream.md` became `UPSTREAM.md` and
`docs/website-integration/integration-guide.md` became `INTEGRATION.md`; the README's picture moved to `.github/assets/`; new `scripts/check-docs-governance.py` and its test. Toolchain: Linux cloud session,
no Docker daemon; uv 0.13.8 (through `uvx`) with uv-managed CPython 3.15.

| Check | Executed here | Result |
| --- | --- | --- |
| `uv sync --all-packages` | yes | 51 packages, nothing changed |
| `uv run ruff check . && uv run ruff format --check .` | yes | `All checks passed!`, `92 files already formatted` |
| `uv run pytest -q --cov=src --cov-fail-under=85` | yes | 1966 passed, 1 skipped (the real-yq test: no mikefarah yq here); coverage 97.59 percent |
| `uv run python scripts/check-docs-governance.py` | yes | passes on the tree; red with a stray `docs/stray.md` and with a README link to a missing file, green again once removed |
| The website's comparison on `INTEGRATION.md` | yes, `node scripts/addons/check-guide-drift.mjs --catalogue frontend/src/data/addons/catalogue.js --group-vars lab-host/ansible/group_vars/all.yml --guide <this repository>/INTEGRATION.md --id cloud-crawler` in a website checkout at `7950528` (Node 26) | `in step: 13 fields compared` (the twelve row fields and the port) |
| The pinned reusable workflow accepts `guide-path` | yes, read | `addon-guide-check.yml` at `f6ab9569` declares the `guide-path` input |
| `guide-drift.yml` on a real runner | **no**, CI only | the pull request runs it, because it changes the workflow file |
| The site pages build | yes, in the website checkout | `mkdocs build --strict` with the new section added to a scratch copy of `mkdocs.yml`; recorded in the website pull request |

## Run 2026-12-27 (engine `v0.4.0` adopted; the findings as a spreadsheet file)

Pull request 164, opened by `core-update.yml`, adapted on its branch: `findings.csv` is served and has a button, and the
parameter `patterns` of `name-pattern` may be a list. Toolchain: Windows 11, Python 3.15.2, the engine 0.4.0 wheel from
`uv sync --frozen --all-packages` (uv 0.12.0; the lock was not regenerated).

| Check | Executed here | Result |
| --- | --- | --- |
| The engine wheel | yes | sha256 `ab23f8758e20213a93106e30d5420357a3160007c723a5f77ccb8a598ebf0e14` in `uv.lock`, in the downloaded file and in GitHub's digest for the asset; `gh attestation verify` exit 0, signed by `publish-core.yml` at `refs/tags/v0.4.0` |
| `ruff check .`, `ruff format --check .` | yes | `All checks passed!`, `92 files already formatted` |
| `pytest` | yes, but not all of it can pass on Windows | everything this change touches passes. What fails here are tests that start `bash` (Windows finds another `bash` first) or need a file system that tells upper from lower case: `test_bump_core_pin.py`, `test_core_update_tag_shape.py`, `test_docs_governance.py` (2) and `test_register_expiry_workflow.py` (1). The pull request's `test` job on Linux is the check for those |
| `python scripts/check-docs-governance.py` | yes | passes |
| An independent read-only review of the change | yes | it found that a double quote between a semicolon and `=` slipped past the formula guard, and that the test could not see it. Both are fixed; the new test was red on the old code and is green now |
| The pane in Edge, driven by Playwright against a local server with human verification off | yes, sample export and sample decision | the three buttons each save their file; `cloud-crawler-findings.csv` starts with the UTF-8 mark and holds 28 rows, the number the page lists; nothing overflows at 360 pixels wide |
| `findings.csv` opened in Excel itself | **no** | the file is read back with Python's `csv` module only, with a comma and with a semicolon as the separator |
| The image, its scan and its push; the lab host; the website's embedded pane | **no** | the image is built by this pull request's checks; the other parts come with a release |

## Run 2026-12-27 (release 0.4.0 prepared)

This run prepares the version and publishes nothing. Toolchain: Windows 11, Python 3.15.2, uv 0.13.8 through `uvx`.

| Check | Executed here | Result |
| --- | --- | --- |
| The version in `pyproject.toml`, `uv.lock` (the `cloud-crawler-lab` entry) and `__version__` | yes | all `0.4.0`; `uvx uv@0.13.8 lock` changed one line of the lock, and `uv lock --check` passes |
| `python scripts/check_release_version.py`, then `--rehearse` | yes | `release version consistent: 0.4.0`, then `release version consistent: 0.4.0, tag v0.4.0`. The rehearsal ran before the commit, while `HEAD` was still `origin/main` |
| `ruff check .`, `ruff format --check .`, the docs check | yes | all pass |
| `pytest` | yes, with the Windows limits named in the run before this one | everything passes but the same tests that need Linux; the pull request's `test` job runs them |
| Image build, Trivy scan, the publish dry run | yes, in CI, after the merge | [run 52077471385](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/52077471385) on `8cc69229`: success, no fixable HIGH or CRITICAL finding. The register pass warned about CVE-2026-154739 and CVE-2026-154740 (`libsqlite3-0`, no fix yet); neither was reviewed in `.trivyignore.yaml` then; both were on 2026-12-27 |
| Push, provenance, SBOM, attestation, digest | yes, in CI, tag `v0.4.0` (the owner approved it) | [run 52077867268](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/52077867268): index digest `sha256:661fd29491a293822fc10d6abef49ad82b042f1b86eb0d26098330e38351a233`, the same in Docker Hub's tag record; `gh attestation verify` exit 0 |
| The published image, pulled by digest and run read-only without capabilities | yes, Docker Desktop, then removed | health answers `0.4.0`; in Edge the three downloads arrive |
| The website's lab-host row and the lab host | **no** | the row moves to the new digest in a website pull request after the tag, and the host follows with the owner's playbook run |

## Run 2026-12-28 (release 0.5.0 prepared)

This run prepares the version and publishes nothing. "Here" is a Linux cloud session with no Docker daemon, Python 3.15 and uv.

| Check | Executed here | Result |
| --- | --- | --- |
| `make lint` (ruff, the generated page or catalog, the version check) and `uv lock --check` | yes | all pass |
| `uv run python scripts/check_release_version.py --rehearse` | yes | `release version consistent: 0.5.0, tag v0.5.0` |
| `uv run python scripts/check-docs-governance.py` | yes | passes |
| `uv run pytest -q` | yes | 1980 passed, 1 skipped |
| The browser tests, the image build and its scan | **no** | the pull request's own jobs run them |
| Push, provenance, SBOM, attestation, digest | **no**, CI on a `v*` tag only | the tag `v0.5.0` is the owner's call |
| The website's lab-host row and the lab host | **no** | the row moves to the new digest in a website pull request after the tag |

## Run 2026-12-30 (Qlty: `assert` in tests is no longer an issue)

"Here" is a Linux cloud session: Python 3.15.3, uv 0.13.8 for the sync, Qlty CLI 0.683.0 with `--no-cloud-config`.

| Check | Executed here | Result |
| --- | --- | --- |
| The Qlty CLI on pull request 180's changes, with the old settings | yes, one tool at a time | bandit B101 9 times (`tests/security/test_claude_workflow_triggers.py`) and yamllint `line-length` 2 times (`.github/workflows/claude.yml`, lines 90 and 91): the 11 that Qlty reported. ruff, zizmor, checkov, osv-scanner, shellcheck and radarlint-python found nothing; markdownlint gave one formatting note |
| actionlint, trufflehog, gitleaks, trivy and ripgrep through the Qlty CLI | **no** | their downloads are blocked in this session |
| bandit through the Qlty CLI on every file, old settings against new, with a temporary probe file in `src/`, `scripts/` and `tests/` | yes | B101 in `tests/` goes from 1448 to 0; the probes' B101 in `src/` and `scripts/` still reports; the count of every other bandit rule is unchanged, in `tests/` too |
| `ruff check .`, `ruff format --check .`, `python scripts/check-docs-governance.py` | yes | all pass |
| `pytest -q --cov=src --cov-fail-under=85` | yes | 1985 passed, 1 skipped (no mikefarah `yq` here); coverage 97.51% |
| The issue list on qlty.sh | **no** | the site is blocked in this session |

## Run 2026-12-30 (concurrency groups and time limits for the workflows)

No application code, pane, image or version changed: only the workflow files, two test files and these notes.
"Here" is the owner's Windows computer: Python 3.15.2, pytest 9.2.0, ruff 0.17.8, PyYAML 6.0.5, the GitHub CLI for reading run
history. The project's packages are not installed, so pytest ran with `--noconftest` and the test files that import
the application could not be collected.

| Check | Executed here | Result |
| --- | --- | --- |
| Every workflow file parsed as YAML (PyYAML); each has a `concurrency:` block and each job with `runs-on:` a `timeout-minutes:` | yes | all parse; none is missing |
| Job durations of the last 30 runs of each workflow, read from the GitHub API, to choose each time limit | yes | the longest successful run of each job is in the pull request description |
| The rulesets, read from the GitHub API, against the job names | yes | no job key or name changed; the required checks are the same |
| `python -m pytest tests/security tests/unit/test_release_guard.py tests/unit/test_base_image_pin.py tests/unit/test_follow_website_base.py tests/unit/test_docs_governance.py -q --noconftest` | yes, without the project's packages | 1482 passed, 4 failed, 1 skipped, 11 errors. The failures and errors are the same ones, by name, that `origin/main` gives on this computer (the project's packages are not installed here, and it is Windows); the five new tests pass |
| `python -m ruff check` and `python -m ruff format --check` on the two changed test files | yes, ruff 0.17.8, not the version `uv.lock` pins | pass |
| `python scripts/check-docs-governance.py` | yes | passes |
| Every line added to a workflow against the 120 columns of `.yamllint.yaml` | yes, counted | the longest is under 120 |
| `uv sync`, the whole `uv run pytest -q --cov=src`, the browser tests, the image build | **no** | the pull request's own jobs run them |
| `codeql.yml` after review: its group now names the commit on a push, and only a pull request's run is cancelled; the test's list of workflows kept as found is empty | yes, the same pytest command | passes |
| actionlint, zizmor, yamllint | **no**, not installed here | the `lint` job runs actionlint and zizmor |
| A real run of each workflow with its new group and limit | **no** | nothing was pushed; the first pull request run shows it |

## Run 2026-12-30 (the expiry reminder checks the issue count is a number)

No application code, pane, image or version changed: one line of shell in `.github/workflows/register-expiry.yml`,
its test file, the changelog and these notes. Before it opens the weekly reminder issue, the workflow counts the
issues already open with the `image-scan-register` label. Any answer other than `0`, an empty one included, was read
as "an issue is already open", so the run ended green and no reminder was opened. The count must now be a number.

"Here" is the owner's Windows computer: Python 3.15.2, pytest 9.2.0 and ruff 0.17.8 from `uv.lock`
(`uv run --frozen`), bash from Git for Windows. No mikefarah `yq` is installed here.

What ran here:

- `uv run --frozen pytest tests/security/test_register_expiry_workflow.py -q`: 35 passed, 1 skipped, 1 failed.
  - The three new cases pass: the step is run with an empty answer, with `null` and with words in place of the
    count; each time the run fails with exit 1, says it could not count the issues, and opens nothing.
  - The text check now requires the new line, and a copy of the workflow without it is refused.
  - The one skipped test needs the real `yq`.
  - The one failure is `test_nothing_due_exits_0_and_opens_nothing`. It fails the same way on unchanged `main` on
    this computer (31 passed, 1 skipped, 1 failed there, before this change), so it does not come from this change.
    The likely cause, not proven: the test's stand-in `date` does not take effect under Git for Windows, so the
    step uses today's real date and the test's 2027-01-05 entry counts as due. The `test` job on GitHub's Linux
    runner is where this test is known to pass.
- `uv run --frozen ruff check` and `ruff format --check` on the changed test file: both pass.
- Every line added to the workflow counted against the 120 columns of `.yamllint.yaml`: the longest is under 120.
- `python scripts/check-docs-governance.py`: passes. `tests/unit/test_docs_governance.py`: 5 passed, 2 failed. The two
  are the upper-case folder cases (`Docs/`, `Wiki/`), which need a file system that tells upper from lower case;
  Windows does not, as earlier runs here record.

What did not run here:

- The whole `uv run pytest -q --cov=src`, the browser tests and the image build: the pull request's own jobs run
  them.
- actionlint, zizmor and yamllint: not installed here; the `lint` job runs actionlint and zizmor.
- The step with the real `yq`: not installed here; the test that uses it runs where `yq` is on the path.
- A real run of the workflow on GitHub: nothing was pushed from here. After the merge, a manual run
  (Actions, register-expiry, Run workflow, on `main`) is the check. With no entry due it prints the earliest date
  and never reaches the count, so the new line is first exercised for real the week an entry comes due.

## Run 2026-12-30 (a release that is already published is not published again)

No application code, pane, image or version changed: `publish-images.yml`, one new script, the tests and the notes.
"Here" is the owner's Windows computer (Git Bash, curl, jq, the GitHub CLI). Nothing was logged in to, pushed,
tagged or started.

| Check | Executed here | Result |
| --- | --- | --- |
| `IMAGE=docker.io/hybridcloudworks/img-cc-lab-addon bash scripts/refuse-published-tag.sh` against Docker Hub (a read without signing in) for `v0.5.0`, which exists | yes | exit 1, "this version is already published; nothing was changed" |
| The same for `v99.99.99`, which does not exist | yes | exit 0, "is not published yet" |
| `uv run pytest -q tests/unit/test_refuse_published.py` (the script against a stand-in `curl`, and the workflow's steps) | yes | 39 passed |
| `uv run pytest -q` | yes | 1936 passed, 1 skipped, 97 failed; none of the failures is in a test of this change; the rest of the failures are this computer's, not the change's: tests that start `bash` by name reach the Windows `bash.exe` and not Git Bash, one test needs the right to make a symbolic link, and the docs tests need a file system that tells `Docs` from `docs`. The pull request's own jobs run the whole suite on Linux |
| `uv run ruff check .`, `uv run ruff format --check .`, `scripts/check-docs-governance.py`, `scripts/check_release_version.py` | yes | all pass |
| The tags, releases, repository variables, tag ruleset and release runs of this repository, read from the GitHub API | yes | `DOCKERHUB_ENABLED` is `true`; no release holds a file a workflow attached; the release runs still inside GitHub's 30-day re-run window are listed in `CHANGELOG.md` and `README.md` |
| actionlint and zizmor on the changed workflow | **no**, not installed here | the `lint` job runs both; this repository has no `.github/zizmor.yml`, so no ignore entry names a line that moved |
| The image build, the scan, the push by digest, the attestation and the tag step on GitHub | **no** | nothing was started; the next dry run on `main` exercises the steps up to the scan, and the next version tag is the first real run of the push by digest and the tag step |
| "Re-run jobs" on an old release run | **no**, on purpose | it would publish; the older runs use the workflow as it was |

## Run 2026-12-30 (a new engine release is checked for who built it)

No application code, pane, image, pin or version changed: `core-update.yml`, one new script, the tests and the notes.
"Here" is the owner's Windows computer (Git Bash, curl, the GitHub CLI 2.108.0). Nothing was logged in to, tagged or
started.

| Check | Executed here | Result |
| --- | --- | --- |
| `bash scripts/verify-engine-provenance.sh v0.5.0` against the real release this repository pins, with the GitHub CLI signed out | yes | exit 0: built by `publish-core.yml` in the App's repository for `v0.5.0` |
| The same `gh attestation verify` call on that real release with one byte added to the file, with a changed signature, with another tag, and with another workflow | yes | exit 1 each time |
| `uv run pytest -q tests/unit/test_verify_engine_provenance.py` (the script against a stand-in `curl` and `gh`, and where the workflow runs it) | yes | all pass |
| `uv run pytest -q tests/security` | yes | the 42 failures are also there on an unchanged `main` on this computer |
| `uv run ruff check .`, `uv run ruff format --check .`, `scripts/check-docs-governance.py` | yes | all pass |
| actionlint and zizmor on the changed workflow | **no**, not installed here | CI's lint steps run both; this repository has no `.github/zizmor.yml`, so no ignore entry had to move |
| `core-update.yml` on GitHub with the new step | **no** | it only does this work when the App publishes a newer release; that run is the first real one |

## Run 2026-12-31 (the scan register accepts the newest SQLite finding)

No application code, pane, image, pin or version changed: `.trivyignore.yaml`, the test that counts its entries and the notes. "Here" is the owner's
Windows computer, with no Docker running and no Trivy installed. Nothing was logged in to, pushed, tagged or started.

| Check | Executed here | Result |
| --- | --- | --- |
| The scan of the `v0.5.1` release ([run 52893513572](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/52893513572)), read from its log | yes | the findings with no fix that the register did not accept are exactly CVE-2026-159452 |
| Debian's security tracker for it | yes | Debian 13's SQLite is vulnerable, marked no-dsa (minor issue), with no fixed version |
| The published image `v0.5.1` (`sha256:bcc8beb7cf1c...`), its layers downloaded and read, not run | yes | no file of the application or its Python packages names `sqlite`, `dbm` or `shelve`; no `sqlite3` program |
| Every application and engine module but the start file, imported from the image's own files (Windows Python 3.15.2, with the Windows build of pydantic-core) | yes | 45 modules, none fails, none loads SQLite |
| `uv run pytest -q` | yes | 1973 passed, 1 skipped, 97 failed; the same tests fail on an unchanged `main` on this computer |
| `uv run ruff check .`, `uv run ruff format --check .`, `scripts/check-docs-governance.py` | yes | all pass |
| Trivy itself with the new register | **no**, not installed here | the next dry run of `publish-images.yml` on `main` is the first; its summary should say that every finding is accepted |
