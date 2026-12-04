# System architecture

OpsProof lets operators verify what happened to individual jobs during a
controlled experiment or recovery. The demo workload owns job execution. The
control plane owns authentication, decisions, approvals, and verification.

## Job processing

```mermaid
flowchart LR
  C[Client] --> A[Job API]
  A --> P[(Job PostgreSQL state and outbox)]
  P --> D[Dispatcher]
  D --> R[Redis Streams]
  R --> W[Job worker]
  W --> P
  A -. telemetry .-> O[OpenTelemetry and Prometheus]
  D -. telemetry .-> O
  W -. telemetry .-> O
```

The [Job API](../../apps/demo-workload/src/opsproof_demo/api.py) writes the
job and its outbox entry in one PostgreSQL transaction. This preserves work if
Redis is unavailable during submission. The
[dispatcher](../../apps/demo-workload/src/opsproof_demo/dispatcher.py) publishes
committed entries. Redis Streams can deliver an entry again after an interruption.
The [worker](../../apps/demo-workload/src/opsproof_demo/worker.py) claims the
job with a lease and fencing token. Completion checks the current token and
the terminal state so an earlier lease holder cannot commit another durable
completion. External side effects would need their own idempotency contract.

## Operations and verification

```mermaid
flowchart LR
  UI[Private operator console] --> API[Control API]
  ALERT[Authenticated alert delivery] --> API
  API --> DB[(Control PostgreSQL and outbox)]
  DB --> DISPATCH[Control dispatcher]
  DISPATCH --> REDIS[Control Redis Streams]
  REDIS --> ACT[Restricted action worker]
  REDIS --> VERIFY[Independent evidence worker]
  ACT --> TARGET[Approved demo target]
  VERIFY --> TARGET
  VERIFY --> OBS[Metrics and durable job evidence]
  VERIFY --> DB
```

The [control API](../../apps/control-plane/src/opsproof_control/api.py) records
operations in its own database and queue. Operator sessions can be revoked,
session tokens are stored as hashes, and authenticated browser mutations require
CSRF protection. The control API has no Kubernetes mutation credential.
Bounded action workers hold the permissions needed for their specific target.
Advisory model output has no authority to approve or issue an action.

| Record | Purpose |
| --- | --- |
| Job | One unit of demo work, tracked to a durable terminal outcome |
| Experiment | A bounded set of target jobs and a recorded verification outcome |
| Incident | A received alert occurrence with its own lifecycle and evidence |
| Recovery | An expiring operator-approved action and independently checked postconditions |
| Trial | A controlled local fault with a tested hypothesis and separate cleanup result |

The [trial ledger](../../apps/control-plane/src/opsproof_control/trial_store.py)
stores intent, identities, and expiry. The local executor requires explicit
acknowledgment, target ownership, and resource headroom. The
[verifier](../../apps/control-plane/src/opsproof_control/trial_verification.py)
checks observer and target identities, the exact jobs, and restoration. The
executor's own assertion is insufficient. Machine and database administrators
are trusted. See the [trial protocol](../operations/scenario-catalog.md) and
[recovery procedure](../operations/investigation-and-recovery.md).

## Deployment boundaries

- **Compose** can apply a timed hold to the job worker and resume it after
  explicit approval and fresh observations.
- **Local Kubernetes** permits only the supported worker restoration from zero to
  one in the recovery path. [Recovery RBAC](../../infra/k8s/recovery-rbac.yaml)
  limits the deployment identity. Argo Rollouts handles the separate canary path.
- **AWS EKS** grants [workload observation](../../infra/k8s/cloud/observation-rbac.yaml)
  to the private control plane. Queues use TLS and authentication, database
  roles are separated, and the control database used Single-AZ RDS. The job processing workload and parts of the
  telemetry stack use single replicas. The [public edge](../../infra/terraform/public-edge/main.tf) routes through API
  Gateway, a VPC link, and an internal load balancer to the static probe.
  The operator console is reached privately.

See [monitoring and alerting](../operations/observability-verification.md)
for signal flow and thresholds, [public evidence](../public/README.md) for
measured results, and [cloud readiness](../cloud/readiness.md) for release gates.
[Advisory AI](../engineering/advisory-evaluation.md) remains disabled at runtime.
