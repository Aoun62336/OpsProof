# Local operating runbook

Use this runbook for an existing k3d installation. For initial setup and private
console access, see the [local platform guide](local-platform.md). Run commands
from the repository root in Git Bash.

## Cluster boundary and routine checks

Every manual Kubernetes command selects the isolated kubeconfig and local
context explicitly.

```bash
kubectl --kubeconfig .runtime/platform/kubeconfig.yaml --context k3d-opsproof get applications -n argocd
kubectl --kubeconfig .runtime/platform/kubeconfig.yaml --context k3d-opsproof get pods -A
kubectl --kubeconfig .runtime/platform/kubeconfig.yaml --context k3d-opsproof get rollout demo-api -n opsproof-demo
```

Check that the Applications are Synced/Healthy at the intended revision and
that the Rollout and its service are healthy. Local platform scripts validate
the loopback Kubernetes API. Use reviewed Git revisions and immutable image
identities. The [GitOps guide](gitops.md) covers adoption and updates, parameter
ownership, and the scoped exceptions for route weights and worker replicas.

## Targeted checks

```bash
uv run --project apps/control-plane --locked --with PyYAML==6.0.3 python -m scripts.platform.smoke
uv run --project apps/control-plane --locked --with PyYAML==6.0.3 python -m scripts.platform.verify_recovery_security
uv run --project apps/control-plane --locked --with PyYAML==6.0.3 python -m scripts.platform.verify_release_incident
uv run --project apps/control-plane --locked --with PyYAML==6.0.3 python -m scripts.platform.security_checks
```

Use the smoke check for exact job completion, recovery security for the role
boundaries, and release incident verification for the alert and incident path.
Check [monitoring](observability-verification.md) separately after changing
telemetry. `scripts.platform.verify_rollouts --faulty-only` creates a bad
candidate. Run it only in a reviewed local trial window with a healthy baseline.
After cleanup, verify the stable image, Healthy Rollout and HTTPRoute weights
of stable 100 and canary 0.

## Restricted recovery

The local Kubernetes action restores `Deployment/opsproof-demo/demo-worker`
from zero to one. The operator approves with `APPROVE DEMO WORKER RESTORE`.
Approval expires after 120 seconds and is bound to the incident, target
identity, revision, and fresh observations. The action rejects conflicting
scaler ownership. Independent verification checks workload readiness and image,
service response, exact job completion, and alert resolution. Investigate an
uncertain result before issuing a new proposal. The
[Compose resume procedure](investigation-and-recovery.md) has a separate contract.

## Memory, cleanup and data protection

Preserve PVCs and named database and telemetry volumes when stopping the local
environment. The release drill stops below 1 GiB free host RAM. The
[bootstrap cleanup drill](../../scripts/platform/verify_bootstrap_cleanup.py)
temporarily stops the existing cluster, creates and removes a uniquely named
disposable cluster, and verifies that the original resumes with the same PVCs.
Schedule that disruptive check separately from normal cleanup.

## Evidence

Keep original receipts under `.runtime/platform/acceptance/`. Record the tested
revision and image identities. Publish a reviewed subset of operational facts
with the [public evidence](../public/README.md). Keep environment files,
kubeconfigs, Secrets, credentials, and raw node annotations private.
