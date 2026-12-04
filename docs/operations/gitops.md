# GitOps ownership and reconciliation

Argo CD reconciles adopted application resources from a reviewed Git revision
and image identities. Verify which application owns a resource before editing
it. Source revision, image provenance, and live workload state each answer
a different question.

## Local adoption and routine updates

Start from a verified [local deployment](local-platform.md). Inspect the
foundation and gateway receipts. The existing helpers
`scripts.platform.serve_local_git`, `scripts.platform.install_argocd`, and
`scripts.platform.adopt_gitops` prepare the local source, install Argo CD, and
adopt the five local Applications. The installer uses the pinned
`PyYAML==6.0.3` tooling environment. Adoption consumes
`.runtime/platform/acceptance/gitops-images.json`. Recover or regenerate the
verified provenance from a reviewed build if that receipt is missing.

The read-only local Git server lets repo-server read a reviewed local commit.
Check live reachability at the full SHA. Use the matching recorded image
identity. A commit-derived tag alone does not identify the inputs of a dirty
build.

After adoption, change the intended revision and affected image parameters in
the owned Applications. Avoid competing Helm updates. Keep secrets out of Git,
retain PVCs and Helm history, and preserve the narrow field exceptions for
Rollouts-managed route weights and recovery-managed worker replicas.

## Temporary cloud ownership

Use the [release procedure](../engineering/release.md) to verify the six-image
manifest. `scripts.cloud.render_gitops` renders six workload Applications at its
source SHA. Initial sync is manual and ordered. Complete dependency and storage
checks, migrations, application readiness, and UI routing in the sequence
defined by the [cloud runtime procedure](../cloud/runtime-deployment.md).

After bootstrap, the owner can enable reconciliation with pruning off.
Controllers, RBAC, secrets, and telemetry remain under their documented
bootstrap owners. The cloud workloads use Deployments, HPA, and KEDA.
Local progressive delivery has its own Rollouts/router checks.

## Verify convergence

Check repository reachability, live revision and image identity, scoped
permissions, readied dependencies, and intended reconciliation. Application
sync-wave annotations do not order separate Application syncs. Record the
actual result and distinguish successful sync from workload behavior or
rollback verification.
