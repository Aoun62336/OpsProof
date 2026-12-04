# OpsProof

A dashboard can show that a queue is draining while an individual job is still
stuck. OpsProof is a reliability operations workspace that lets an operator
trace work through a system, run a controlled experiment, and check the outcome
against the exact jobs involved.

The system combines a durable demo workload with a separate control plane.
The operator console shows what was observed, what was approved, and whether
an independent worker verified the result. Recovery is limited to documented
actions on the local demo target.

![OpsProof Queue Burst result on temporary EKS showing five submitted jobs and five verified completions](docs/public/screenshots/aws/queue-burst-verification.png)

*Temporary AWS deployment, December 2, 2026. The Queue Burst experiment recorded
five submitted jobs, five verified completions, and zero failures.*
[See the AWS captures and teardown results](docs/public/README.md#temporary-aws-deployment).

## How it works

```mermaid
flowchart LR
  OP[Operator console] --> CP[Control plane]
  CP --> API[Demo job API]
  API --> OUT[Durable outbox]
  OUT --> QUEUE[Redis Streams]
  QUEUE --> WORK[Demo worker]
  WORK --> DB[(PostgreSQL job state)]
  VERIFY[Independent evidence worker] --> API
  VERIFY --> RESULT[Recorded verification outcome]
  RESULT --> OP
```

- **Durable jobs.** The API commits each job with its outbox entry. A dispatcher
  publishes it, and a worker uses a database lease to complete it. Verification
  can query the job ID even after processing moves between workers.
- **Controlled recovery.** The local operator reviews fresh evidence and
  explicitly approves a supported action. The action worker executes within its
  configured scope. A separate process checks the postconditions.
- **Observable behavior.** Prometheus measures service and queue health.
  Loki and Tempo let an operator follow a sampled job across the API, dispatcher,
  and worker. The console also exposes readiness, configuration, and evidence.

See the [system architecture](docs/architecture/system.md) for service boundaries,
the request path, and the recovery contract.

## Where to start

| Goal | Start here |
| --- | --- |
| Inspect the results | [Public evidence](docs/public/README.md) and [local measurements](docs/public/README.md#local-results-and-screenshots) |
| Run a local instance | [Local Kubernetes setup](docs/operations/local-platform.md) and [operating runbook](docs/operations/local-runbook.md) |
| Understand recovery and testing | [Investigation and recovery](docs/operations/investigation-and-recovery.md), [reliability verification](docs/operations/reliability-verification.md), and [monitoring](docs/operations/observability-verification.md) |
| Develop or review changes | [Developer setup and repository map](docs/engineering/repository-structure.md) |
| Reproduce the AWS environment | [Cloud readiness](docs/cloud/readiness.md) and [owner deployment runbook](docs/cloud/owner-deployment-session.md) |

## Development and verification

From the repository root, use Python 3.14, uv 0.13.7, Node.js 24, and the
committed lockfiles. Install Helm for the chart checks in the source gate.

```bash
uv sync --project apps/control-plane --locked
uv sync --project apps/demo-workload --locked
npm --prefix apps/web ci
uv run --project apps/control-plane --locked python -m scripts.reliability.validate_source
```

The source gate checks the Python applications, web build, rendered charts,
and secret patterns. The [developer guide](docs/engineering/repository-structure.md)
links to separate SQL, container, and infrastructure checks.

## Deployment profiles

| Profile | Operating boundary |
| --- | --- |
| Compose | Local job processing, telemetry, and a bounded worker hold and resume |
| Local Kubernetes | Scoped worker restore, canary abort and rollback, and controlled reliability trials |
| Temporary AWS | Private console on EKS, read-only workload runbooks, Single-AZ control PostgreSQL, and a separate public static ingress probe |

The AWS environment was torn down after verification. The teardown audit
confirmed the absence or termination of all 59 recorded deployment resource
identities. Future deployments use the [current release and readiness gates](docs/cloud/readiness.md).
[Runtime advisory AI](docs/engineering/advisory-evaluation.md) is disabled.
