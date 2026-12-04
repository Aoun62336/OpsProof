# OpsProof

A queue can look healthy while an individual job is still stuck. After a
restart or rollback, a green dashboard cannot tell an operator which jobs
actually finished. OpsProof is a reliability operations workspace that lets
operators follow individual jobs, run controlled experiments, and verify the
outcome against recorded evidence.

A job processing workload handles the work. A separate control plane records
what the operator observed and approved, then exposes what an independent
verifier found.

[Preview the reviewer workspace](docs/engineering/release.md#static-publication) &middot;
[Verified results](#verified-results) &middot; [Run locally](#getting-started)

## What OpsProof does

- **Durable job processing.** The API writes the job and its outbox entry in
  one PostgreSQL transaction. A dispatcher publishes the queued work, and a
  worker uses a lease to protect the durable completion record.
- **Controlled recovery.** The local operator reviews fresh observations and
  explicitly approves a supported action. A restricted worker carries it out,
  and a separate evidence worker checks the result.
- **Independent verification.** Experiments reconcile the exact job IDs and
  record a verification outcome. Local reliability trials also check whether
  the target recovered and cleanup completed.
- **Operational visibility.** The console shows workload readiness,
  deployment details, and capacity observations. Metrics describe queue and
  service health, while logs and sampled traces show how work moves through
  the system.

## Architecture

```mermaid
flowchart LR
  UI[Operator console] --> CP[Control plane]
  CP --> API[Job API]
  API --> DB[(Job state and outbox)]
  DB --> D[Dispatcher]
  D --> Q[Redis Streams]
  Q --> W[Job worker]
  W --> DB
  CP --> V[Independent evidence worker]
  V -->|Checks exact jobs| API
  V --> R[(Recorded outcomes)]
  R --> CP
  API -.-> T[Telemetry]
  D -.-> T
  W -.-> T
```

The [system architecture](docs/architecture/system.md) explains the separate
control database, service permissions, and recovery boundaries.

## Verified results

| Verification | Recorded result |
| --- | --- |
| AWS EKS Queue Burst | Five jobs submitted, five verified completions, zero failures. [Run evidence](docs/public/README.md#aws-eks-deployment-verification) |
| AWS teardown | Zero outstanding identities out of 59 checked for the deployment. [Teardown audit](docs/public/README.md#teardown) |
| Local reliability | Six scenario records include independent evidence for the expected behavior and cleanup. [Scenario evidence](docs/public/README.md#recovery-and-ui-evidence) |
| Local scaling | Three accepted trials each for fixed replicas, API HPA, and KEDA worker scaling. [Measurements and methodology](docs/public/README.md#local-results-and-screenshots) |

![OpsProof Queue Burst result showing five submissions and five verified completions](docs/public/screenshots/aws/queue-burst-verification.png)

*Queue Burst in the private operator console during AWS EKS deployment verification on December 2, 2026.*

## Technology stack

| Responsibility | Implementation |
| --- | --- |
| Operator console and service APIs | React, TypeScript, Python, and FastAPI |
| Durable state and work delivery | PostgreSQL and Redis Streams |
| Deployment and infrastructure | Docker Compose, Kubernetes, Helm, Argo CD, and Terraform |
| Metrics, alerts, logs, and traces | Prometheus, Alertmanager, OpenTelemetry, Loki, Tempo, and Grafana |
| Delivery and security checks | GitHub Actions, Gitleaks, and Trivy |

## Getting started

Use Git, Python 3.14, uv 0.13.7, Node.js 24 with npm, and Helm for
source checks. From the repository root, install the locked dependencies
and run the source gate.

```bash
uv sync --project apps/control-plane --locked
uv sync --project apps/demo-workload --locked
npm --prefix apps/web ci
uv run --project apps/control-plane --locked python -m scripts.reliability.validate_source
```

| Goal | Guide |
| --- | --- |
| Set up development and find the code | [Developer setup and repository map](docs/engineering/repository-structure.md) |
| Run and operate locally | [Local Kubernetes setup](docs/operations/local-platform.md) and [operating runbook](docs/operations/local-runbook.md) |
| Inspect recovery and observability | [Recovery](docs/operations/investigation-and-recovery.md), [reliability verification](docs/operations/reliability-verification.md), and [monitoring](docs/operations/observability-verification.md) |
| Reproduce the cloud run | [Cloud readiness](docs/cloud/readiness.md), [EKS deployment](docs/cloud/deploy-eks.md), and [verification and teardown](docs/cloud/verification-and-teardown.md) |

## Deployment boundaries

- **Docker Compose** runs job processing and telemetry locally and supports a
  bounded worker hold and resume.
- **Local Kubernetes** supports scoped worker restore, canary abort and rollback,
  and controlled reliability trials.
- **AWS EKS** used a private operator console, read-only workload runbooks,
  Single-AZ RDS for control state, and a separate public static ingress probe.
  The observed worker stayed at one replica. Scaling measurements come from
  local trials. The EKS environment was torn down after verification.

[Runtime advisory AI](docs/engineering/advisory-evaluation.md) is disabled.
