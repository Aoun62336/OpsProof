# Reliability verification runbook

Use these checks to validate database behavior, job completion, and controlled
local faults. [Local evidence](../public/README.md#local-results-and-screenshots)
contains the retained results.

## Toolchain and source checks

Use the [developer setup](../engineering/repository-structure.md) for the locked
source gate. Run the commands below from the repository root in Git Bash. Live
checks require a reviewed local Kubernetes environment and private config.
Load and capacity checks also require k6.

## Real SQL and isolated browser validation

```bash
uv run --project apps/control-plane --locked python scripts/reliability/validate_postgres.py --browser
```

This command requires local Docker access and creates an owned disposable PostgreSQL 18 container on localhost port 15432. It migrates through the preserved baseline schema, inserts preservation data, upgrades to head (`0008`) and runs the selected real SQL integration suites, including alert concurrency and AI-worker ownership. The browser option exercises a real isolated API/database using the existing frontend. The harness removes its container and stops its servers. A passing result includes migration, preserved rows, integration, browser and cleanup checks.

Use the current run receipts to confirm the tested source, checks and cleanup.

## Local deployment and resource profile

```bash
python -m scripts.reliability.start_local
```

Startup uses the existing k3d cluster and explicit `.runtime/platform/kubeconfig.yaml` context `k3d-opsproof`. It checks the existing 5 GiB host RAM, 5 GiB Docker capacity and 15 GiB disk floors and preserves PVC identities. It refreshes the reviewed private API endpoint peers when required.

Active trials require 2 GiB free host RAM and 15 GiB free disk, with the existing 1 GiB emergency stop. Live Kubernetes node identity, Ready status and at least 5 GiB node capacity establish the running cluster's capacity. Active trials can use that API measurement when the desktop sandbox cannot open Docker's Windows pipe.

Historical deployment records bind actual source/image, role and Secret identities. Inspect a current deployment independently; do not use an old commit or migration as its expected identity. HTTP arming and AI remain disabled by default.

Use the same measurement profile across trials. The optional profile pauses
Grafana and the Argo CD UI server while controllers, collectors, data services
and the OpsProof UI keep running. Restore and verify both UIs after measurements.

```bash
uv run --project apps/control-plane --locked python -m scripts.reliability.ui_test_profile restore
```

## Bounded fault trials and reconciliation

Before dispatch, confirm the expected local workload and image, check that no
trial is active, and record the original configuration. Use only the explicit
local target and the supported fault mechanisms in the [scenario catalog](scenario-catalog.md).
The CLI verifies a healthy baseline and creates a durable trial before injection.

```bash
uv run --project apps/control-plane --locked python -m scripts.reliability.run_local_trial --scenario worker_saturation --acknowledge M6_LOCAL_FAULT_TRIAL
```

The fixed catalog also includes `faulty_release`, `database_connectivity`, `worker_failure`, `downstream_latency` and `misleading_evidence`. The worker-failure CLI uses exact Pod deletion. A short job can complete during shutdown, producing a failed hypothesis with verified cleanup. The passing hard-crash evidence used the owner's separately approved one-off container signal test. Its exact helper and target guards are retained with the local-review evidence.

Success requires an independent matching hypothesis and cleanup receipt. Missing hypothesis evidence can produce a failed trial after restoration. Unknown dispatch or restoration retains an indeterminate record. A ledger
deadline does not cancel cleanup. Keep each attempt, exact job IDs, raw
measurements and manual interventions. Cleanup reconciliation appends evidence
and releases the reservation when restoration is independently established.

```bash
uv run --project apps/control-plane --locked python -m scripts.reliability.reconcile_local_trial --run-directory .runtime/reliability/trials/RETAINED_RUN_ID --acknowledge M6_RECONCILE_ONLY
```

Use the actual retained run directory. Reconciliation uses the original checkpoint and performs cleanup only. Inspect the original result, reconciliation result, independent receipt and access-cleanup record together.

## k6 and capacity measurements

```bash
uv run --project apps/control-plane --locked python -m scripts.reliability.run_k6_local --run-id local-job-check-01 --rate 2 --seconds 30 --duration-ms 250 --vus 4 --acknowledge LOCAL_DURABLE_JOBS
```

Choose a fresh run ID starting with `local-` followed by 8 to 33 lowercase
letters, digits or hyphens. This profile submits exactly 60 bounded jobs and reconciles their durable outcomes. The recorded stop test injected a below-threshold memory reading, stopped an actual owned k6 process and checked both submitted jobs in PostgreSQL and Redis.

```bash
uv run --project apps/control-plane --locked python -m scripts.reliability.run_local_trial --scenario worker_saturation --capacity-mode fixed --acknowledge M6_LOCAL_FAULT_TRIAL
uv run --project apps/control-plane --locked python -m scripts.reliability.run_local_trial --scenario worker_saturation --capacity-mode hpa --acknowledge M6_LOCAL_FAULT_TRIAL
uv run --project apps/control-plane --locked python -m scripts.reliability.run_local_trial --scenario worker_saturation --capacity-mode keda --acknowledge M6_LOCAL_FAULT_TRIAL
```

Execute sequentially and collect at least three independently passing trials per mode under the same profile. The capacity protocol uses 60 jobs at 2,000 ms, a 120-second background target of 80 requests per second, bounded concurrency and nearest-rank percentiles. Actual served rates, failures, IDs, resource samples and scale transitions are retained. Failed attempts keep their original outcome. Use separate evidence for the k6 exact-job check and the capacity comparison. The analysis CLI accepts repeated `--trial MODE:PATH` arguments and requires all three modes with at least three valid equivalent trials.

## Additional verification and evidence review

The retained operator checks deploy the existing reuse Helm contract, collect actual normal/delayed/recovered investigations, verify unsupported targeting and remove the owned resources. The image comparison uses the preserved baseline and candidate images with the same read-only protocol and limits. The deployed browser check covers authentication, CSRF, actual trial evidence, desktop/mobile navigation, accessibility and session revocation.

Deterministic synthetic diagnosis uses the versioned dataset. The NVIDIA adapter subsequently passed its frozen 42-case development qualification; earlier Groq/Gemini failures remain historical evidence. Runtime AI stays disabled. See [the current decision](../engineering/advisory-evaluation.md). No provider rerun is needed for routine source verification. Follow the AWS deployment verification procedure for account-specific checks.
```bash
uv run --project apps/control-plane --locked python -m scripts.reliability.qualify --provider deterministic --output .runtime/reliability/acceptance/NEW_DETERMINISTIC_RESULT.json
```

Keep failed and indeterminate outcomes with their original receipts.
