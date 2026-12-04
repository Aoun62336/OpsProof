# Set up local Kubernetes

Use this guide to install the local OpsProof profile and reach its private
operator console. For a cluster that is already installed, start with the
[local runbook](local-runbook.md).

## Check the target and prerequisites

Run from the repository root in Git Bash. Install the
[developer toolchain](../engineering/repository-structure.md#toolchain) and
start Docker. Check for an existing cluster with `k3d cluster list`. The local
helpers use `.runtime/platform/kubeconfig.yaml` and verify a loopback API.
A default kubectl context may point to a different environment.

```bash
uv run --project apps/control-plane --locked python -m scripts.platform.preflight
```

Require a passing preflight with at least 5 GiB free host memory, 5 GiB
available to Docker, and 15 GiB free disk. Resolve running Compose conflicts
or insufficient resources before proceeding.

## Deploy the foundation

For a new local installation, prepare ignored `.env` with independent database,
operator, inspection, and recovery credentials as required by the selected
profile. Start from [the environment example](../../.env.example) only when an
existing `.env` is absent. Preserve existing credentials and keep recovery and
AI disabled during setup.

Run these commands in order and inspect each result before moving on:

```bash
uv run --project apps/control-plane --locked python -m scripts.platform.bootstrap
uv run --project apps/control-plane --locked python -m scripts.platform.deploy_foundation
uv run --project apps/control-plane --locked python -m scripts.platform.smoke
```

Bootstrap creates the local cluster and dedicated kubeconfig. Foundation builds
and imports the source-identified images, installs dependencies, and applies
migrations before starting applications. The smoke check reconciles exact jobs
through the owned loopback forwards. Verify current readiness, storage, DNS,
and intended and denied traffic before accepting the deployment. Existing
clusters and volumes are handled by the operating runbook.

## Open the operator console

For an approved local installation, the gateway procedure consumes the verified
foundation source and image record. It uses Gateway API v1.6.1 and Traefik chart
42.3.0. The HTTPRoute sends traffic to the web Service. Nginx serves the compiled
React application and routes `/api/` to the authenticated control API.

```bash
uv run --project apps/control-plane --locked python -m scripts.platform.deploy_gateway
uv run --project apps/control-plane --locked python -m scripts.platform.verify_gateway
```

Open `http://127.0.0.1:8081`. Verify the loopback binding, accepted Gateway and
HTTPRoute, served asset identity, login and logout, and keyboard and mobile
navigation. An unauthenticated session request should return API status 401.
An invalid CSRF token should fail for a protected browser write. Check that
workload cards label observed freshness and disabled integrations.

Keep this HTTP cookie profile on loopback. The
[cloud runtime](../cloud/runtime-deployment.md#verify-private-access-and-hand-off-to-the-public-edge) uses
private port-forwarding and a separate public static probe.

## Inspect or hand over ownership

```bash
kubectl --kubeconfig .runtime/platform/kubeconfig.yaml --context k3d-opsproof get nodes -o wide
kubectl --kubeconfig .runtime/platform/kubeconfig.yaml --context k3d-opsproof get pods -A
```

Before [GitOps adoption](gitops.md), verify the recorded source and image
identities. After adoption, use the reviewed Argo-managed inputs for application
updates. Gateway acceptance covers UI routing and API proxying. The local
Rollouts/router verification covers traffic weighting and abort separately.

Use the [monitoring guide](observability-verification.md) to verify signal
delivery and the [local runbook](local-runbook.md) for routine updates and
shutdown. Keep PVCs, job history, private credentials, and evidence receipts.
