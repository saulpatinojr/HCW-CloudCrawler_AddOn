# Documentation index

This repository documents the lab edition of Cloud Crawler. The engine (`cloud-crawler-core`) is written upstream in
`HCW-CloudCrawler_App`, so its decisions are cited here, not copied; the links are in `whats-new-upstream.md`.

| Document | Purpose |
| --- | --- |
| [`whats-new-upstream.md`](whats-new-upstream.md) | **Read first.** What the App released and changed that reaches this edition, what is pinned here, and how an upstream change is adopted. |
| [`demo/user-guide.md`](demo/user-guide.md) | For a visitor: what to upload, how to write a decision, how to read the verdicts, how to take the report away and delete the result. |
| [`demo/output-bundle.md`](demo/output-bundle.md) | The three report files a result carries, `NOT-AN-AUDIT.md` among them, and what each holds. |
| [`api.md`](api.md) | The lab's HTTP routes, the upload request, the limits and the errors. |
| [`website-integration/integration-guide.md`](website-integration/integration-guide.md) | How hybridcloudworks.com shows this AddOn: catalogue row, origin, status proxy, pane messages, sandbox, environment, copy rules. |
| [`website-integration/routes.md`](website-integration/routes.md) | The one site route, `/tools/cloud-crawler`. |
| [`deployment/lab-host.md`](deployment/lab-host.md) | How the lab host runs the image: the website's row, the environment, the container's restrictions, update and rollback. |
| [`deployment/appliance.md`](deployment/appliance.md) | A pointer: the Azure edition lives upstream, and why this image refuses to start where an Azure identity is on offer. |
| [`operations/runbook.md`](operations/runbook.md) | The procedures this repository owns: keeping the base image on the website's pin, Dependabot's Python updates, releasing a version. |
| [`security/threat-model.md`](security/threat-model.md) | What is protected, what could go wrong, and the control and test for each. |
| [`adr/`](adr/README.md) | This edition's decisions (ADR 0001 to 0004). |
| [`../samples/README.md`](../samples/README.md) | The fictional sample export and decisions, and how to write your own decision. |
| [`../VALIDATION.md`](../VALIDATION.md) | What was run and what was not, per run; limitations. |

To report a security problem, see [`../.github/SECURITY.md`](../.github/SECURITY.md).
