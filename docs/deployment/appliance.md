# Deployment: the Azure edition (upstream, not here)

The edition of Cloud Crawler that reads a real Azure estate is the App, `saulpatinojr/HCW-CloudCrawler_App`. It runs
on Azure Container Apps beside an Azure MCP Server container, under a managed identity (an identity Azure gives a
running service, so no password is stored) or with a token passed on for the signed-in user
([ADR 0003](../adr/0003-runs-on-the-lab-host.md), "Context"). Deploying it belongs to that repository. Nothing in
this repository deploys to Azure, and there is no Terraform here (`infrastructure/README.md`).

Why the **lab** image refuses to start where Azure offers an identity: when the application is imported,
`src/cloud_crawler_lab/edition.py` checks that none of `IDENTITY_ENDPOINT`, `MSI_ENDPOINT`, `AZURE_CLIENT_SECRET`,
`AZURE_FEDERATED_TOKEN_FILE`, `AZURE_CLIENT_ID` and `AZURE_TENANT_ID` is set and that none of the cloud libraries
`azure`, `msal` and `boto3` can be imported, and refuses to start otherwise. It also blocks any later import of those
libraries. So a lab image started inside an Azure service that offers an identity never serves a request: the two
editions cannot be confused in deployment ([ADR 0001](../adr/0001-lab-edition-never-calls-azure.md)).

Both halves are proved on the built image, in `ci.yml` on every pull request and in `publish-images.yml` before
anything is published: `import azure` must fail inside the image, and a container started with `IDENTITY_ENDPOINT`
set must exit.
