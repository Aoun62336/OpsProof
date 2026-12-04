# Release images and publish evidence

Image publication and GitHub Pages are separate, owner-approved GitHub workflows.
Both run from reviewed `main`. An AWS deployment is a separate procedure.

## Publish a six-image release

1. Review CI on the exact `main` commit. Resolve any open distribution checks
   in the [container security guide](../engineering/container-security.md)
   before public publication.
2. In GitHub Actions, open **Approved GHCR Release**, choose **Run workflow**
   on `main`, and select the publication approval input. Review the
   `opsproof-release` environment deployment if GitHub requests approval.
3. After the run succeeds, download **approved-release-manifest**. It must
   contain `demo`, `control`, `web`, `edge`, `grafana`, and `tempo` from
   that single run. Each released image is scanned and receives a CycloneDX
   software bill of materials (SBOM) and build and SBOM attestations.
4. Inspect registry access and verify both attestations for each exact digest
   before using the manifest for deployment.

The December 2, 2026 AWS deployment used the historical five-image release.
Its evidence describes artifacts used in that run. The current workflow
publishes the independently built Tempo image with the other five roles.

## Verify release identity and attestations

Save the downloaded manifest as `.runtime/cloud/release-manifest.json`. The
offline verifier checks the required roles, digests, source, and run metadata.
Registry pulls and attestation verification check the actual published artifacts.
Run in Git Bash with jq, Docker, and an authenticated GitHub CLI:

```bash
manifest=.runtime/cloud/release-manifest.json
(
  set -euo pipefail
  uv run --project apps/control-plane --locked python -m scripts.cloud.verify_release_manifest --input "$manifest"
  repo=$(jq -erj '.repository' "$manifest")
  source_sha=$(jq -erj '.source_sha' "$manifest")
  signer="$repo/.github/workflows/release.yml"
  jq -er '.images[]' "$manifest" | tr -d '\r' | while IFS= read -r image; do
    docker pull "$image"
    gh attestation verify "oci://$image" --repo "$repo" --signer-workflow "$signer" \
      --source-digest "$source_sha" --source-ref refs/heads/main --deny-self-hosted-runners
    gh attestation verify "oci://$image" --repo "$repo" --signer-workflow "$signer" \
      --source-digest "$source_sha" --source-ref refs/heads/main --deny-self-hosted-runners \
      --predicate-type https://cyclonedx.org/bom
  done
)
```

Continue only after all six registry and attestation checks succeed. Ensure the
packages are publicly pullable before an EKS deployment that relies on anonymous
pulls. Keep the run ID, verified manifest, SBOMs, and verification results
together. See [GitHub artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations).

## Static publication

[Public evidence](../public/README.md) explains the original observations and
their limits. Verify each curated case against its private trial receipt.
Keep the raw trial data and bindings out of the preview directory served over
HTTP. Obtain the private bindings from the owner when using a fresh checkout.

Run from the reviewed `main` checkout in Git Bash. The preview stops if the
six-case lineage check or artifact verification fails.

```bash
(
  set -euo pipefail
  preview=$(mktemp -d)
  uv run --project apps/control-plane --locked python -m scripts.cloud.verify_curated_evidence \
    --curated-input docs/public/cases.json \
    --private-bindings .runtime/cloud/private/public-evidence-bindings.json \
    --output "$preview/lineage.json"
  uv run --project apps/control-plane --locked python -m scripts.cloud.build_public_replay \
    --curated-input docs/public/cases.json --site-dir "$preview/site/OpsProof" \
    --review I_REVIEWED_PUBLIC_EVIDENCE
  uv run --project apps/control-plane --locked python -m scripts.cloud.verify_public_replay \
    --site-dir "$preview/site/OpsProof"
  uv run --project apps/control-plane --locked python -m http.server 8080 \
    --bind 127.0.0.1 --directory "$preview/site"
)
```

Open `http://127.0.0.1:8080/OpsProof/` in a private browser window.
The reviewer workspace opens directly to **Overview**. Check **Workloads**,
**Reliability trials**, **Deployment evidence**, and **Reproduce**. Review
the original screenshots, captions, source links, and teardown summary.
Stop the server with Ctrl+C. The verifier prints `artifact_sha256` for the HTML, robots file, and
seven accepted screenshots. Its output records that human approval is required.

To publish, open **Approved Static Evidence Pages** on `main`, select the
publication approval input, and enter the reviewed hash. Review the
`github-pages` environment approval if requested. The workflow rebuilds the
artifact and rejects a hash difference. Open the deployed URL from the workflow
summary and check navigation, image loading, and the final scope statements.
Use a fresh preview and hash after any evidence artifact change.
