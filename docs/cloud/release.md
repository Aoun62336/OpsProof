# Approved release and public evidence

`.github/workflows/release.yml` is manual, restricted to reviewed `main`, and
requires `publish_approved=true` plus the protected `opsproof-release` environment.
Configure environment reviewers before first use. The temporary AWS deployment
used an approved five-image GHCR release and retained provenance and SBOM
verification results. No AWS identity is needed by the publishing workflow.

## Release image identity

The same source commit builds demo, control, web, isolated edge, Grafana and Tempo images. Each
image is scanned before push, receives a CycloneDX SBOM and requested provenance
and SBOM attestations. The policy blocks HIGH/CRITICAL findings including unfixed findings. Grafana
uses the supported Wolfi OS base; a narrowly bound OpenVEX fixed-source proof
resolves only the two Tempo pseudo-version mappings whose embedded commit
contains the upstream fixes. Raw reports and ancestry receipts are retained.
The workflow retains per-image receipts/SBOMs and assembles one manifest with the
source SHA, repository, workflow run ID and exactly five immutable GHCR digests.
Mixing runs, commits, repositories or duplicated roles fails assembly.

```sh
python -m scripts.cloud.verify_release_manifest --input .runtime/cloud/release-manifest.json
```

This is only offline consistency validation. After approved publication, verify
that all five actual digests are pullable, and verify both signatures against
the exact repository, source commit, main ref and release workflow:

```sh
gh attestation verify oci://ACTUAL_IMAGE_BY_DIGEST --repo ACTUAL_OWNER/ACTUAL_REPO --signer-workflow ACTUAL_OWNER/ACTUAL_REPO/.github/workflows/release.yml --source-digest ACTUAL_SOURCE_SHA --source-ref refs/heads/main --deny-self-hosted-runners
gh attestation verify oci://ACTUAL_IMAGE_BY_DIGEST --repo ACTUAL_OWNER/ACTUAL_REPO --signer-workflow ACTUAL_OWNER/ACTUAL_REPO/.github/workflows/release.yml --source-digest ACTUAL_SOURCE_SHA --source-ref refs/heads/main --deny-self-hosted-runners --predicate-type https://cyclonedx.org/bom
```

Use public, verified packages for the temporary cluster unless private registry
access has been separately designed and approved. No private registry token
injection is provided. Record hosted CI results, scanner database version,
SBOMs, actual attestation verification and the exact approved release manifest.
Do not relabel a locally built image or a requested attestation as verified
registry provenance. All workflow action references are immutable upstream SHAs;
review their official releases when updating.

## Reconciliation ownership

`scripts.cloud.render_gitops` binds all six workload Applications to the release's
full source SHA and image digests. Initial synchronization is manual and ordered;
Application sync-wave annotations alone do not order independent Application
syncs. After bootstrap validation, regenerate with `--enable-reconciliation` to
allow self-heal, with automatic pruning off. Thereafter update Applications/Git,
not parallel `helm upgrade` commands. Namespace RBAC excludes Secret access,
cluster resources and RBAC writes; owner bootstrap handles those resources.

Cloud APIs initially use Deployments/HPA and workers KEDA. The proven local
Rollout/Gateway profile is preserved. The cloud profile does not pretend to
exercise that local traffic-router plugin; enabling it in EKS would require a
separately reviewed router/plugin composition. Argo Rollouts controller health
and actual progressive delivery are different acceptance claims.

## Static publication

`.github/workflows/evidence-pages.yml` is a separate manual public release.
It requires a protected `github-pages` environment, reviewed `main`, and the
SHA-256 of the generated site artifact. The verifier covers the HTML,
`robots.txt`, and the seven allowlisted PNGs. Changes to the captions, audit
summary, case content, or image bytes change the approved digest.

Preview from the repository root in Git Bash with Python 3.14:

```bash
preview=$(mktemp -d)
python -m scripts.cloud.build_public_replay \
  --curated-input docs/public/cases.json --site-dir "$preview/OpsProof" \
  --review I_REVIEWED_PUBLIC_EVIDENCE
python -m scripts.cloud.verify_public_replay --site-dir "$preview/OpsProof"
python -m http.server 8080 --bind 127.0.0.1 --directory "$preview"
```

Open `http://127.0.0.1:8080/OpsProof/` and inspect the captions, screenshot
pixels, links, and teardown summary. Compare claims with the accepted private
evidence. Press Ctrl+C to stop the local server. At publication time, repeat
the preview from the reviewed `main` commit and provide the verifier's
`artifact_sha256` to the manual workflow. The workflow checks the digest again
immediately before publishing the verified directory.

The static edge serves only GET `/` and `/healthz`; it cannot proxy the operator
API. The operator console stays private on loopback port-forwarding. Both static
surfaces retain the original forest/porcelain palette. Publishing evidence and
running public AWS ingress are separate activities and approvals.

References: [GitHub artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations),
[official Pages actions](https://github.com/actions/upload-pages-artifact).
