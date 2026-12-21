# HCW Cloud Crawler, AddOn (lab edition)

[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

The lab edition of Cloud Crawler, Hybrid Cloud Works' Azure architecture
appliance. It is the only Cloud Crawler edition that hybridcloudworks.com
integrates with: the site frames it as a sandboxed pane at
`/tools/cloud-crawler` and, in the lab chat path, hands it evidence through
the site's own API. It exists for demonstrations, labs, training and
evaluation scenarios.

The AddOn **collects evidence but never fetches it**. A visitor uploads an
Azure Resource Graph export or a Terraform state or plan (the engine reads all
three; a plan is read as what Terraform would build), or the site hands in results it obtained from
Azure MCP Server on the visitor's behalf; the AddOn validates, hashes, redacts and normalises what it is given,
runs deterministic drift detectors against the decision records in the
session, and answers with evidence, drift findings, draft ADRs and review
proposals. Everything lives in memory and expires after two hours.

![The Cloud Crawler pane after a run on the built-in sample: a note that the result is not an audit; six summary tiles (6 contradicted, 19 supported, 3 unknown, 24 not applicable, score 67.4, coverage 89%); a table of the four claims of the starter decision with the detector, severity and verdict counts of each; and a line saying the sample file was read into 13 resources.](.github/assets/cloud-crawler-sample-result.png)

*What a run looks like.* The picture shows the built-in fictional sample ("Use the sample export" in the pane) checked
against the starter decision, not a real estate: the sample's resources are named `hcw-sample-*` (`hcwsamplest*` for the two
storage accounts, whose names take no hyphen) and its one subscription is the placeholder
`00000000-0000-0000-0000-000000000001`. How to use the pane and read the four verdicts
is in the [user guide](https://docs.hybridcloudworks.com/addons/cloud-crawler/user-guide/); the three report files a run gives back are described in
[the output bundle](https://docs.hybridcloudworks.com/addons/cloud-crawler/output-bundle/). All of this repository's documentation is on the HCW documentation site,
in the [Cloud Crawler AddOn](https://docs.hybridcloudworks.com/addons/cloud-crawler/) section.

The engine is not written here. It is
[`cloud-crawler-core`](https://github.com/saulpatinojr/HCW-CloudCrawler_App),
seeded and versioned in the upstream App repository and adopted here
**unchanged** when the App releases (ADR 0002 in the App and ADR 0001 here; the update
workflow in `.github/workflows/core-update.yml` opens the bump pull request).
The engine is adopted at the App's release `v0.1.1` (the wheel's URL is pinned in
`pyproject.toml` and its sha256 is recorded in `uv.lock`); what has changed upstream, and what the
first adoption involved, is in
[`UPSTREAM.md`](UPSTREAM.md).
This repository owns only the lab application, its edition boundary, its
pane, its limits and its deployment on the website's lab host.

## No cloud connectivity by design

This edition is technically unable to reach Azure. It is not a configuration
choice; it is enforced and tested:

- no cloud SDK is installed, and the application refuses to start if `azure`,
  `msal` or `boto3` can be imported;
- it refuses to start under `IDENTITY_ENDPOINT`, `MSI_ENDPOINT`,
  `AZURE_CLIENT_SECRET`, `AZURE_FEDERATED_TOKEN_FILE`, `AZURE_CLIENT_ID` or
  `AZURE_TENANT_ID`;
- no code and no pane references `management.azure.com`,
  `login.microsoftonline.com` or `graph.microsoft.com`;
- the pane has no sign-in and no password field; its only input is a file
  picker;
- its MCP tool list contains no tool that calls Azure, and the security suite
  reads the list over the protocol to prove it;
- `/api/health` reports `azureConnectivity: "disabled-by-design"`.

The user's delegated Azure access, when there is one, stays in the website:
the site forwards the visitor's token to Azure MCP Server per request and
hands the **result** to this AddOn as evidence. No Azure credential, access
token or refresh token is ever held here (website proposal section 11).

## Status

Version 0.3.4 is 0.3.3 published again on the `python:3.15.3-slim-trixie` base image, so the image carries Debian's
fixed `glibc` (CVE-2026-136270 and CVE-2026-84243, which the website's weekly Docker Scout check found in `v0.3.3`,
[run 49742442018](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/49742442018)); the application is
unchanged apart from Dependabot's package updates. Version 0.3.3 is 0.3.2 rebuilt so the image carries Debian's
fixed `libzstd1` (CVE-2026-124851, which the website's
weekly image scan found in `v0.3.2`,
[HCW-HybridCloudWorks#2009](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/2009)); the application is
unchanged. Version 0.3.2 is 0.3.1 rebuilt so the image carries Debian's fixed `glibc` (CVE-2026-19499 and CVE-2026-5435, which
the website's image scan found in `v0.3.1`,
[run 45092780931](https://github.com/saulpatinojr/HCW-HybridCloudWorks/actions/runs/45092780931)); the application is
unchanged. Version 0.3.1 is 0.3.0 rebuilt so the image carries Debian's fixed `zlib` (CVE-2026-76844 and CVE-2026-85091,
[HCW-HybridCloudWorks#1600](https://github.com/saulpatinojr/HCW-HybridCloudWorks/issues/1600)); the application is
unchanged. Version 0.3.0 reads Terraform ([issue 29](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/29)); 0.2.0
carries the upload route ([issue 16](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/16)); 0.1.0 was the
lab application skeleton with the engine adopted. The 0.1.0, 0.2.0 and 0.3.0 images are published (`v0.3.0` on
2026-11-05). The website's lab-host row (the entry in the website repository that says which image the lab host runs)
pinned 0.3.0 by digest from 2026-11-05 to 2026-11-09; before that the host ran 0.2.0 from 2026-10-26
([issue 17](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/17)).
The `v0.3.1` image was published on 2026-11-09 and the row pinned it until 2026-11-23, then `v0.3.2` until 2026-12-05,
then `v0.3.3` until 2026-12-16.

**The current version is 0.3.4.** The tag `v0.3.4` was pushed on 2026-12-16, its run built the image, scanned it and
published it ([run 49744801121](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/49744801121)),
and the website's lab-host row pins that image by digest (a fingerprint of the exact image) with `image_tag: "v0.3.4"`
in the website's
[`lab-host/ansible/group_vars/all.yml`](https://github.com/saulpatinojr/HCW-HybridCloudWorks/blob/main/lab-host/ansible/group_vars/all.yml).
The lab host runs the image the row pins from the owner's next playbook run (the run that applies the website's
settings to the host); that run is the owner's and is not recorded in this repository.

What exists in 0.3.0 to 0.3.4:

- the lab application: configuration, the edition boundary and its startup refusal, content-free logging, security
  headers, exact-origin CORS, the upload and rate limits, and a flat `/api/health`;
- **the upload route**: a visitor uploads evidence (a Resource Graph export, or a Terraform state or plan, read the
  same way and under the same limits since 0.3.0) and a decision, behind human verification, and the lab runs the
  engine's ingest and drift code and answers with findings,
  review notes, a draft decision record and a report bundle that carries `NOT-AN-AUDIT.md`; the results live in memory
  for two hours, behind an owner token (see [the HTTP API](https://docs.hybridcloudworks.com/addons/cloud-crawler/api/) and
  [ADR 0004](https://docs.hybridcloudworks.com/addons/cloud-crawler/decisions/0004-the-upload-route/));
- the pane (file picker, decision chooser, samples, results) that posts `{type:'hcw-addon', id:'cloud-crawler', state}`
  with the states `loading | ready | working | unavailable` to the website origins only;
- the engine `cloud-crawler-core` 0.1.1 as a hash-pinned dependency (0.1.0 in the 0.1.0 and 0.2.0 images);
- the security suite that proves the boundary, including inside the image;
- the hardened Dockerfile and the publish, security and core-update workflows, with a release guard
  (`scripts/check_release_version.py`) that makes the publish workflow's dry run refuse everything a tag would be
  refused for (how to release: [the operations runbook](https://docs.hybridcloudworks.com/addons/cloud-crawler/runbook/)).

Not yet: the MCP server surface and the trusted-caller session API for the site's chat path (later releases).
Terraform *reading* (engine 0.1.1, [issue 29](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/issues/29)): the
engine reads a state or plan through its provider-type table, so claims about mapped resources are answered, and
anything the document cannot say stays `unknown`. It was first published in the `v0.3.0` image and is in every image
since, including `v0.3.4`, the one the website's lab-host row pins today; the website's catalogue row carries the
`terraform` tag and the "or your Terraform" summary. The roadmap is
section 22 of the website proposal
*Azure Architecture MCP Appliance on Azure MCP Server 3.0*; nothing here is production.

## Getting started

Prerequisites: Python 3.15.2 or a later 3.15 release (managed by `uv`), `uv` 0.13.6 or newer (CI uses 0.13.8).

```bash
uv sync --all-packages
uv run ruff check . && uv run ruff format --check .
uv run pytest -q --cov=src --cov-fail-under=85
```

Run it locally. Uploads answer `503` until human verification is configured;
the local-only switch below disables that requirement and must never be set
on the lab host:

```bash
CC_ALLOW_NO_TURNSTILE=1 uv run python -m cloud_crawler_lab
```

Then open `http://127.0.0.1:8080/`. The image is
`docker.io/hybridcloudworks/img-cc-lab-addon`, built from
`infrastructure/docker/Dockerfile`; the website pins it by digest and the
lab host runs it behind the site's reverse proxy at
`https://cloud-crawler.lab.hybridcloudworks.com`.

The image is built on a base image (the image a build starts from), pinned by digest (a fingerprint) in
`infrastructure/docker/versions.env` and on every `FROM` line of the Dockerfile. The website decides which one, and this
repository follows it by itself: `.github/workflows/base-update.yml` and `scripts/follow_website_base.py` open a pull
request that moves the pin when the website's pin changes, and a person reviews and merges it. The `lint` job in
`ci.yml` and `tests/unit/test_base_image_pin.py` fail if the file and a `FROM` line ever disagree, and the
`base-follows-website` job in `security.yml` stays as the second check. What to do when the run is red:
[the operations runbook](https://docs.hybridcloudworks.com/addons/cloud-crawler/runbook/).

## Integration with the website

| Contract | Value |
| --- | --- |
| Catalogue id | `cloud-crawler` |
| Site route | `/tools/cloud-crawler` |
| Origin | `https://cloud-crawler.lab.hybridcloudworks.com` |
| Health | `GET /api/health`, flat: `id`, `version`, `edition`, `capabilities`, `asOf`, `siteOrigins`, `azureConnectivity`, `limits` |
| Pane message | `{type:'hcw-addon', id:'cloud-crawler', state}` posted to each origin in `siteOrigins` only; states `loading`, `ready`, `working`, `unavailable` |
| Status proxy | the site's `GET /api/public/addons/cloud-crawler/status` reads six fields from health |
| Limits | 5 MB upload, 5,000 rows, 200 items held, 120-minute expiry |

The contract is the website's AddOn integration standard and ADR 0035; this
repository follows it rather than defining it. What exists on each side today,
and how the website's row was flipped to `available`, is in
the website integration guide, [`INTEGRATION.md`](INTEGRATION.md).

## Rules that do not bend

- Never weaken the boundary above, the fail-closed human verification, the
  owner-token isolation (hashed, constant-time, 404 for foreign ids), the
  limits, the exact-origin CORS, the content-free log writer, or the "not
  production" and "no cloud connectivity by design" labels. Every output
  bundle carries `NOT-AN-AUDIT.md`.
- No vendor names in anything a visitor can read: say "human verification"
  and "expires after two hours".
- No secrets, tokens, customer inventories or real tenant, subscription or
  resource identifiers anywhere. Samples use subscription
  `00000000-0000-0000-0000-000000000001` and `hcw-sample-*` names only.
- The engine is adopted from the App unchanged. Detector and tool changes go
  upstream first.

## Repository standards

This repository was created from the organisation's template repository. It
carries `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`,
`.github/SECURITY.md`, `.github/CODEOWNERS`, the pull request and issue
templates, CodeQL, dependency review, Dependabot and Qlty
configuration. Its documentation and decision records are on the HCW documentation site
([Cloud Crawler AddOn](https://docs.hybridcloudworks.com/addons/cloud-crawler/)); there is no `docs/` folder. Pull requests open ready for review and follow
`.github/PULL_REQUEST_TEMPLATE.md`; `CHANGELOG.md` is updated in the same pull
request as the change.

## Contributing, security, license

See `CONTRIBUTING.md`, `.github/SECURITY.md`, [LICENSE](LICENSE) (MIT) and [NOTICE](NOTICE) (the licence, where the
engine comes from, what the image installs, the copied theme tokens and the trademark statement).
