# Investigation and controlled recovery

Use this guide to trace an alert to its evidence and decide whether the bounded
Compose resume action is eligible. [Local reliability evidence](../public/README.md#local-results-and-screenshots)
shows the results of previous drills.

## Scope and responsibilities

The authenticated API records investigations, proposals, expiring approvals and
audit events. The evidence worker collects facts, runs deterministic diagnosis
and independently verifies outcomes. The action worker holds the fixed demo
resume credential. Advisory model output has no operation authority.

Compose supports a bounded worker hold and resume. The
[local Kubernetes runbook](local-runbook.md#restricted-recovery) covers restoring
the supported worker from zero to one. The
[AWS EKS profile](../cloud/runtime-deployment.md) supports workload
observation with both recovery mechanisms disabled.

## Evidence and incident semantics

Investigations collect readiness, durable queued and processing counts,
authenticated hold state, and Prometheus samples. Counts are jobs. Hold TTL and
evidence age are seconds. At most eight unique linked experiment jobs are eligible.

Scrape health and sample timestamps must refer to the same unique targets.
Every returned replica must be healthy with a sample age from zero to
30 seconds. Missing, duplicate, changed, future-dated, or stale target evidence
cannot establish freshness. Investigation evidence expires after 60 seconds.

Alert delivery is authenticated. Per-fingerprint transaction locks serialize
updates, with batch locks acquired in fingerprint order. A later `started_at`
identifies a new alert occurrence. Repeated notifications do not duplicate
transitions or reopen the same resolved occurrence. The event's `occurred_at`
records source occurrence or resolution time, and `created_at` records when the
database received it. Resolution uses `endsAt` when present and receipt time
otherwise. Times require a timezone. Resolutions before the occurrence start
are ignored, and stale deliveries cannot advance the current evidence.

## Controlled recovery

The resume policy requires a firing supported incident, ready API, fresh scrape,
confirmed bounded hold, positive queued work, and an eligible verifying
Queue Burst experiment with exact linked job IDs. After deterministic policy
allows the proposal, the operator enters `APPROVE DEMO WORKER RESUME` within
120 seconds. The action worker rechecks the policy before acting.

Independent verification checks that the hold was removed, each linked job
completed, the experiment succeeded, and the incident resolved after the action.
Conclusive failure is recorded as failed. An unverifiable outcome is indeterminate.
Keep terminal outcomes intact and investigate uncertainty before a new proposal.

## Compose procedure

From the repository root in Git Bash, prepare storage and local recovery
configuration. Preparation preserves existing credentials.

```bash
uv run --project apps/control-plane --locked python -m scripts.compose.prepare_observability --storage
uv run --project apps/control-plane --locked python -m scripts.compose.prepare_recovery
```

Use [the demo base](../../compose.yaml) with the
[integration](../../compose.target-integration.yaml),
[telemetry](../../compose.demo.telemetry.yaml), and
[recovery](../../compose.demo.recovery.yaml) overlays. Use
[the control base](../../compose.control.yaml) with its
[telemetry](../../compose.control.telemetry.yaml) and
[recovery](../../compose.control.recovery.yaml) overlays. These match the
[shutdown procedure](worker-shutdown.md#safe-full-shutdown-git-bash-project-root).
Check dependency health before running application migrations. Resolve the
control schema with `alembic upgrade head`. Keep rendered credentials private.

Verify the existing experiment, auth, and telemetry flow before pausing a worker.

```bash
uv run --project apps/control-plane --locked python -m scripts.compose.verify_control
uv run --project apps/control-plane --locked python -m scripts.compose.verify_authentication
uv run --project apps/control-plane --locked python -m scripts.compose.verify_observability
```

During an explicitly approved hold drill, record when the hold, firing alert,
investigation, approval, action, and verification occur. Submit an eligible
experiment during the hold. Investigate its real alert and compare the exact
job IDs before approving. Use the actual recovery UUID in the final check.

```bash
uv run --project apps/control-plane --locked python -m scripts.compose.verify_recovery --recovery-id ACTUAL_RECOVERY_UUID
```

Verify restoration, disable demo recovery, keep runtime AI disabled and stop
only owned services. Retain failed and indeterminate receipts with the original
job IDs.

## Optional AI

[Advisory evaluation](../engineering/advisory-evaluation.md) records the supported
contract and limits of the historical qualification. Recovery works with the
deterministic path while runtime AI is disabled.
