<p align="center">
  <img src=".github/assets/banner.svg" width="100%" alt="Cloud Crawler lab edition banner in the app's own green: the Hybrid Cloud Works logo and name, a 'Lab edition' pill, the product name and the words 'Hand it evidence. It never fetches, and forgets in two hours', beside a decision with three claims, two that hold and one that does not. It has a light and a dark version.">
</p>

# HCW Cloud Crawler, AddOn (lab edition)

[![ci](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/workflows/ci.yml/badge.svg)](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/workflows/ci.yml)
[![security](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/workflows/security.yml/badge.svg)](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/workflows/security.yml)
[![CodeQL](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/workflows/codeql.yml/badge.svg)](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/workflows/codeql.yml)
![Python 3.15](https://img.shields.io/badge/python-3.15-3776AB)
![no cloud connectivity by design](https://img.shields.io/badge/cloud%20connectivity-none%20by%20design-37652D)
![status: not production](https://img.shields.io/badge/status-not%20production-94A3B8)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

The full Cloud Crawler checks architecture decisions against what Azure reports, and that needs a managed identity and
a real Azure scope. I wanted anyone on the website to try the idea in a minute, with nothing to sign in to and nothing
that could touch their estate. This lab edition is that: you hand it evidence, it checks it against a decision, and it
forgets everything two hours later.

It is the only Cloud Crawler edition that [hybridcloudworks.com](https://hybridcloudworks.com) integrates with: the
site frames it as a sandboxed pane at `/tools/cloud-crawler`. The engine inside is the full App's, unchanged.

> [!IMPORTANT]
> **Lab edition, no cloud connectivity by design.** It cannot reach Azure, it holds no token, and nothing here is
> production. Every report bundle carries `NOT-AN-AUDIT.md`, which says what the verdicts do and do not mean.

**Documentation:** [docs.hybridcloudworks.com/addons/cloud-crawler](https://docs.hybridcloudworks.com/addons/cloud-crawler/)
&nbsp;·&nbsp; **The full App:** [HCW-CloudCrawler_App](https://github.com/saulpatinojr/HCW-CloudCrawler_App)
([its docs](https://docs.hybridcloudworks.com/apps/cloud-crawler/))

![The Cloud Crawler pane after a run on the built-in sample: a note that the result is not an audit; six summary tiles (6 contradicted, 19 supported, 3 unknown, 24 not applicable, score 67.4, coverage 89%); a table of the four claims of the starter decision with the detector, severity and verdict counts of each; and a line saying the sample file was read into 13 resources.](.github/assets/cloud-crawler-sample-result.png)

*A run on the built-in fictional sample* ("Use the sample export" in the pane), checked against the starter decision.
The sample's resources are named `hcw-sample-*` (`hcwsamplest*` for the two storage accounts, whose names take no
hyphen) and its one subscription is the placeholder `00000000-0000-0000-0000-000000000001`.

## Why a lab edition exists

The App edition collects evidence from Azure through Azure MCP Server under a managed identity. That is the right
design for an architect's own estate, and the wrong one for a public web page. So the lab edition turns the flow
around: **it collects evidence but never fetches it.**

| | Lab edition (this repository) | [App edition](https://github.com/saulpatinojr/HCW-CloudCrawler_App) |
| --- | --- | --- |
| Where evidence comes from | Files you upload | Azure, through Azure MCP Server 3.0.0, or ingested files |
| Azure access | None, enforced and tested | Read-only, under a managed identity or your own `az login` |
| Sign-in | None; uploads pass human verification | Optional Microsoft Entra sign-in |
| How long it keeps things | In memory, expires after two hours | An evidence ledger (in memory today, persistent planned) |
| Decisions | Kept as drafts; a person accepts nothing here | Accepted and reviewed by a person, with an approval trail |
| Engine | `cloud-crawler-core`, installed as the App's release wheel | `cloud-crawler-core`, written there |

## What it runs

```mermaid
flowchart LR
    V(["Visitor in the<br/>website's pane"]) -- "Resource Graph export,<br/>Terraform state or plan,<br/>a decision file" --> HV{"Human<br/>verification"}
    HV -- passed --> IN["Validate, hash,<br/>redact, normalise"]
    IN --> ENG{{"Engine detectors<br/>(the App's wheel)"}}
    ENG --> OUT["Findings, review notes,<br/>draft decision record,<br/>report bundle"]
    OUT --> MEM[("In memory,<br/>behind an owner token")]
    MEM -. "after 120 minutes" .-> GONE(["Deleted"])
    ENG ~~~ AZ["Azure"]
    AZ:::unreachable
    classDef unreachable stroke-dasharray: 5 5,color:#94A3B8
```

The dashed Azure box has no arrow on purpose: nothing in this repository can reach it.

- **Inputs.** Up to five JSON files: an Azure Resource Graph export, or a Terraform state (version 4) or plan
  (`terraform show -json`), read through the engine's azurerm type table. A plan counts as what Terraform would build,
  not what exists, and anything a file cannot say stays `unknown`. Then a decision: the starter, a sample, or your own
  file in the App's `adr_create` shape.
- **The engine.** [`cloud-crawler-core`](https://github.com/saulpatinojr/HCW-CloudCrawler_App), written in the App
  repository and installed here unchanged as its release wheel, pinned by URL on the `# CORE_REF` line of
  `pyproject.toml` and by sha256 in `uv.lock`. `main` pins the App's `v0.4.1`; the published `v0.4.0` image carries
  engine 0.4.0. `.github/workflows/core-update.yml` opens the pull request when the App releases a newer engine, after
  checking GitHub's signed record that the App's own release workflow built the wheel, and
  [`UPSTREAM.md`](UPSTREAM.md) records what each adoption brought.
- **Outputs.** Drift findings per claim, review notes, a draft decision record and four report files:
  `report.md`, `report.json`, `findings.csv` (opens in a spreadsheet) and `NOT-AN-AUDIT.md`. Delete them yourself at any time, or let them expire.

## Verdicts

Verdicts come from deterministic detectors, never from a model.

| Verdict | Meaning |
| --- | --- |
| `supported` | The evidence shows the claim holds. |
| `contradicted` | The evidence shows the claim does not hold. |
| `unknown` | The evidence cannot answer (a property the file does not carry, a tag only known after apply). **Unknown lowers coverage, never score.** |
| `not-applicable` | The claim does not apply to that resource. |

## Limits

| 5 MB | 5,000 rows | 5 files | 200 items | 120 minutes | 10 uploads |
| :---: | :---: | :---: | :---: | :---: | :---: |
| per upload | per upload | per upload | held at once | until everything expires | per client, refilled over 10 minutes |

Two uploads are worked on at once (a third waits up to two seconds, then gets `503 overloaded` with `Retry-After: 2`), and everything held
for visitors together stays under 64 MB, oldest first out. Each limit has a `CC_` setting in
`src/cloud_crawler_lab/config.py`; the defaults above are what the lab host runs.

## The boundary

This edition is technically unable to reach Azure. That is enforced and tested, not a configuration choice:

- no cloud SDK is installed, and the application refuses to start if `azure`, `msal` or `boto3` can be imported (an
  import guard refuses them even if one appeared later);
- it refuses to start under `IDENTITY_ENDPOINT`, `MSI_ENDPOINT`, `AZURE_CLIENT_SECRET`, `AZURE_FEDERATED_TOKEN_FILE`,
  `AZURE_CLIENT_ID` or `AZURE_TENANT_ID`;
- no code and no pane file names `management.azure.com`, `login.microsoftonline.com` or `graph.microsoft.com`;
- the pane has no sign-in and no password field; its only input is a file picker;
- `/api/health` reports `"azureConnectivity": "disabled-by-design"`.

`tests/security/test_edition_boundary.py` tests each of these, and the `ci` and `publish-images` workflows repeat
the import and start-up checks against the built image. Around the boundary:
uploads fail closed without human verification (`503`), results sit behind an owner token that is stored only as a
hash, compared in constant time, and answers `404` for anyone else's id; CORS allows exact origins only; and the log
writer is content-free.

> [!NOTE]
> The website's own lab chat may one day hand this edition results it fetched with the visitor's delegated access,
> through a trusted-caller session API. That API and an MCP server surface are **not built yet**. When they are, the
> token still stays in the website and only the result arrives here.

## Run it locally

You need Python 3.15.2 or later on the 3.15 line and [uv](https://docs.astral.sh/uv/) 0.13.6 or newer (CI uses
0.13.8).

```bash
uv sync --all-packages
uv run ruff check . && uv run ruff format --check .
uv run pytest -q --cov=src --cov-fail-under=85
make run
```

Then open `http://127.0.0.1:8080/`. `make run` sets the local-only switch that lets uploads through without human
verification, and logs a warning that it did; it must never be set on the lab host. With Docker, `docker compose up
--build` runs the same image hardened the way the lab host runs it (read-only file system, no capabilities, loopback
only).

The published image is `docker.io/hybridcloudworks/img-cc-lab-addon`, built from `infrastructure/docker/Dockerfile`.
The website pins it by digest and serves it at `https://cloud-crawler.lab.hybridcloudworks.com`. The current release is
**0.5.0** ([CHANGELOG.md](CHANGELOG.md) has every version, and the
[operations runbook](https://docs.hybridcloudworks.com/addons/cloud-crawler/runbook/) has the release steps).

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

The contract is the website's AddOn integration standard; this repository follows it rather than defining it. What
exists on each side, and how the website's row was switched to `available`, is in the integration guide,
[`INTEGRATION.md`](INTEGRATION.md).

<details>
<summary><strong>Releases, and what to do if one stops half-way</strong></summary>

A `vX.Y.Z` tag runs `publish-images.yml`, which builds the image, proves the edition boundary inside it, scans it,
pushes `docker.io/hybridcloudworks/img-cc-lab-addon` and attests it. The tag is the owner's step. The steps are under
"Releasing a version" in the [operations runbook](https://docs.hybridcloudworks.com/addons/cloud-crawler/runbook/).

**If a release stops half-way, or someone presses Re-run jobs.** A published version never changes: the website's lab
host uses the image by its digest (the fingerprint of the image), and every build applies Debian's security updates,
so a second build of the same commit is a different image. So before it builds anything, `publish-images.yml` asks
Docker Hub whether the image tag `vX.Y.Z` already exists, in a step named "This version is not already published"
(`scripts/refuse-published-tag.sh`). The image is pushed without a tag first and gets its `vX.Y.Z` tag last, after the
attestation (the signed record of where the image was built), so a run that stops earlier leaves no version tag.

If the answer is yes, the step is red and says "this version is already published; nothing was changed". If it cannot
get an answer (Docker Hub did not reply, or replied with an error), the step is also red and says "could not tell": it
never guesses. A run started by hand (**Run workflow**) is only allowed on `main`, and it never pushes. Only a tag of
the form `vX.Y.Z` starts the workflow.

The check protects versions released from the commit that added it onward. A re-run uses the workflow as it was when
the run first started, so the older release runs do not have it: do not press **Re-run jobs** on
[v0.3.3](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/47458545948) (until 4 January 2027),
[v0.3.4](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/49744801121) (until 15 January 2027),
[v0.4.0](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/52077867268) (until 26 January 2027),
[v0.5.0](https://github.com/saulpatinojr/HCW-CloudCrawler_AddOn/actions/runs/52446622318) (until 28 January 2027).
GitHub allows a re-run for [30 days after a run started](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs),
so each button goes away by itself on the date shown.

| What happened | What a re-run does | What to do |
|---------------|--------------------|------------|
| The release finished, and someone pressed **Re-run jobs** | It stops at "This version is not already published". Nothing is rebuilt or moved. | Nothing. If a change is needed, release the next version. |
| The step says "could not tell" | Nothing was built or published. | Press **Re-run failed jobs**. An answer of "HTTP 429" (too many requests) often means the tag exists, so look at [`hybridcloudworks/img-cc-lab-addon` on Docker Hub](https://hub.docker.com/r/hybridcloudworks/img-cc-lab-addon/tags) first. |
| The run failed before the `vX.Y.Z` image tag was given (the build, a check, the scan, the push or the attestation) | It builds a new image and finishes. | If the cause was outside the repository (an outage), press **Re-run failed jobs**. If the cause is in the code or the workflow, a re-run cannot pick up a fix, because it runs the tagged commit: release the next patch version. Docker Hub may keep the first image as a digest that no tag points at; nothing uses it. |
| The run failed after the `vX.Y.Z` image tag was given | It stops: the version is published. | Nothing: the image is out and attested. Only the extra commit tag or the run's summary can be missing; the digest is on the [Tags page on Docker Hub](https://hub.docker.com/r/hybridcloudworks/img-cc-lab-addon/tags). |

"Release the next patch version" means the usual release steps with the last number of `X.Y.Z` raised by one. A tag is
never deleted or moved to get a second try.

</details>

## Documentation

All of this edition's documentation is on the HCW documentation site, in the
[Cloud Crawler add-on](https://docs.hybridcloudworks.com/addons/cloud-crawler/) section:
the [user guide](https://docs.hybridcloudworks.com/addons/cloud-crawler/user-guide/),
[the output bundle](https://docs.hybridcloudworks.com/addons/cloud-crawler/output-bundle/),
[the HTTP API](https://docs.hybridcloudworks.com/addons/cloud-crawler/api/),
[the operations runbook](https://docs.hybridcloudworks.com/addons/cloud-crawler/runbook/) and the
[decision log](https://docs.hybridcloudworks.com/addons/cloud-crawler/decision-log/). There is no `docs/` folder here.

## Rules that do not bend

- Never weaken the boundary above, the fail-closed human verification, the owner-token isolation, the limits, the
  exact-origin CORS, the content-free log writer, or the "not production" and "no cloud connectivity by design"
  labels. Every output bundle carries `NOT-AN-AUDIT.md`.
- No vendor names in anything a visitor can read: say "human verification" and "expires after two hours".
- No secrets, tokens, customer inventories or real tenant, subscription or resource identifiers anywhere. Samples use
  subscription `00000000-0000-0000-0000-000000000001` and `hcw-sample-*` names only.
- The engine is adopted from the App unchanged. Detector and tool changes go upstream first.

## Contributing, security, license

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](.github/SECURITY.md), [LICENSE](LICENSE) (MIT) and
[NOTICE](NOTICE) (the licence, where the engine comes from, what the image installs, the copied theme tokens and the
trademark statement). Pull requests open ready for review and follow `.github/PULL_REQUEST_TEMPLATE.md`;
`CHANGELOG.md` is updated in the same pull request as the change.
