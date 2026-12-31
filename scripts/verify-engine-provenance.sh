#!/usr/bin/env bash
# Check who built a new engine release before this repository takes it. core-update.yml runs this in both of its jobs:
# before the new engine's code runs for the first time, and again before the bump pull request is opened.
#
#   bash scripts/verify-engine-provenance.sh v0.5.0
#
# Why it exists: the hash in the lock file only proves that the file has not changed since the lock was written. It does
# not say who made the file. Build provenance does: it is a signed record, made by GitHub during the build, of which
# repository, which workflow file and which tag produced exactly these bytes. A file put on the release by any other
# route has no such record and is refused here.
#
# What it does, for the release tag it is given:
#   1. reads the engine's address and hash from the lock file in the current folder (just written by the bump);
#   2. downloads that wheel and the release's provenance file, and checks the hash;
#   3. runs `gh attestation verify`, which must find a valid signature made by UPSTREAM's own WORKFLOW, on this very
#      tag, on a GitHub-hosted runner (https://cli.github.com/manual/gh_attestation_verify).
# Exit 0 means all of that held. Exit 1 means it did not, or could not be checked: not being able to tell is a failure on
# purpose, so nothing is adopted. Exit 2 means the script was called wrongly.
#
# It needs no token and is given none: the release is public, and the signature comes from the provenance file.
# Releases before v0.2.0 have no provenance file, so they cannot be adopted through core-update.yml any more.
# Needs bash, curl, sha256sum and gh, which GitHub's runners have.
set -euo pipefail

UPSTREAM=saulpatinojr/HCW-CloudCrawler_App
WORKFLOW=.github/workflows/publish-core.yml

say_error() {
  if [ "${GITHUB_ACTIONS:-}" = "true" ]; then echo "::error::$*"; fi
  printf 'ERROR: %s\n' "$*" >&2
}
refuse() {
  say_error "the engine release ${TAG} is refused: $*. Nothing was adopted."
  exit 1
}

TAG="${1:-}"
if [ $# -ne 1 ] || ! [[ "$TAG" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  say_error "usage: bash scripts/verify-engine-provenance.sh vMAJOR.MINOR.PATCH (got '${TAG}')"
  exit 2
fi
VERSION="${TAG#v}"
RELEASE="https://github.com/${UPSTREAM}/releases/download/${TAG}"
PROVENANCE="cloud_crawler_core-${VERSION}.intoto.jsonl"
WHEEL="cloud_crawler_core-${VERSION}-py3-none-any.whl"

# uv.lock has one line for the wheel: { url = "<address>", hash = "sha256:<64 hex digits>" }.
expected="$(grep -F "{ url = \"${RELEASE}/${WHEEL}\", hash = \"sha256:" uv.lock | sed -nE 's/.*hash = "sha256:([0-9a-f]{64})".*/\1/p' || true)"
[[ "$expected" =~ ^[0-9a-f]{64}$ ]] || refuse "uv.lock does not pin ${WHEEL} from this release exactly once, with a sha256"

dir="$(mktemp -d)"
trap 'rm -rf "$dir"' EXIT
fetch() {
  curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 120 -o "${dir}/$1" "${RELEASE}/$1" \
    || refuse "$1 could not be downloaded from the release"
}
verify() {
  # --cert-identity names the repository, the workflow file and the tag in one exact value.
  gh attestation verify "${dir}/$1" --repo "$UPSTREAM" --bundle "${dir}/${PROVENANCE}" \
    --cert-identity "https://github.com/${UPSTREAM}/${WORKFLOW}@refs/tags/${TAG}" --deny-self-hosted-runners \
    || refuse "$1 has no valid provenance from ${WORKFLOW} in ${UPSTREAM} for this tag"
  echo "ok: $1 was built by ${WORKFLOW} in ${UPSTREAM} for ${TAG}"
}

fetch "$PROVENANCE"
fetch "$WHEEL"
printf '%s  %s\n' "$expected" "${dir}/${WHEEL}" | sha256sum -c --quiet - \
  || refuse "${WHEEL} on the release is not the file uv.lock pins"
verify "$WHEEL"
