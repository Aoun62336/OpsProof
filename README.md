# OpsProof: Cloud Reliability & Safe Operations

[![AWS EKS](https://img.shields.io/badge/AWS_EKS-FF9900?style=for-the-badge)](docs/cloud/deploy-eks.md)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)](docs/operations/local-platform.md)
[![Terraform](https://img.shields.io/badge/Terraform-5C4EE5?style=for-the-badge&logo=terraform&logoColor=white)](infra/terraform/README.md)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](compose.yaml)

[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](.github/workflows/ci.yml)
[![Argo CD](https://img.shields.io/badge/Argo_CD-EF7B4D?style=for-the-badge&logo=argo&logoColor=white)](docs/operations/gitops.md)

[![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-212121?style=for-the-badge&logo=opentelemetry&logoColor=white)](observability/otel-collector.yml)
[![Prometheus](https://img.shields.io/badge/Prometheus-E6522C?style=for-the-badge&logo=prometheus&logoColor=white)](observability/prometheus.yml)
[![Grafana](https://img.shields.io/badge/Grafana-F46800?style=for-the-badge&logo=grafana&logoColor=white)](docs/operations/observability-verification.md)

[![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](apps/web/README.md)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](apps/control-plane/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](docs/architecture/system.md#job-processing)
[![Redis Streams](https://img.shields.io/badge/Redis_Streams-B72B27?style=for-the-badge&logo=redis&logoColor=white)](docs/architecture/diagrams/job-processing-and-verification.png)

---

OpsProof is a cloud reliability operations workspace for systems that process
background jobs. It tracks jobs from submission to completion, connects queue
alerts to affected work, and records the evidence used to verify recovery.

**Operator** uses the private console to inspect workloads, run Queue Burst
experiments, and investigate incidents. On supported local targets, the
operator can approve a worker recovery and review the verified outcome.

**Reviewer** uses the public, read-only workspace to inspect trial results, AWS
deployment screenshots, and teardown evidence without signing in.

**Developer or maintainer** runs the services locally, reproduces reliability
checks, and reviews the infrastructure and release workflows.

[Job lifecycle, service boundaries, and recovery permissions](docs/architecture/system.md)

The **application layer** uses React 19, TypeScript, FastAPI, PostgreSQL 18, and
Redis Streams.

The **cloud and DevOps layer** uses AWS EKS, VPC, API Gateway, an internal ALB,
RDS, S3 for Terraform state, IAM, Secrets Manager, and CloudWatch Logs. Terraform
defines the infrastructure. Docker, Kubernetes, Helm, and Argo CD run and manage
the workloads. GitHub Actions handles CI and approved releases. Prometheus,
Alertmanager, OpenTelemetry, Loki, Tempo, and Grafana provide observability.

[Open the public reviewer workspace](https://aoun62336.github.io/OpsProof/) ·
[Architecture](#architecture) · [Verified results](#verified-results) ·
[Getting started](#getting-started)

## What OpsProof implements

| Area | Implementation | Where to look |
| --- | --- | --- |
| Operator interface | React and TypeScript console backed by the FastAPI control service. | [Console source](apps/web/) |
| Local environments | Docker Compose supports approved worker resume. Local Kubernetes uses Helm and Argo CD and supports scoped worker restore and controlled fault trials. | [Local setup](docs/operations/local-platform.md) |
| Observability | Prometheus and Alertmanager deliver alerts. OpenTelemetry sends logs to Loki and traces to Tempo. Grafana queries all three signals. | [Monitoring guide](docs/operations/observability-verification.md) |
| Release and security | GitHub Actions runs scoped PR checks with Gitleaks and scans approved release images with Trivy. Image and evidence publication have separate approvals. | [Release guide](docs/engineering/release.md) |
| AWS deployment | Terraform provisioned EKS and private RDS. The operator console was private. The public HTTPS endpoint served an isolated probe. | [EKS deployment](docs/cloud/deploy-eks.md) |

## Architecture

[![OpsProof architecture with the private operator console, control plane, job processing workload, and public evidence site](docs/architecture/diagrams/system-overview.png)](docs/architecture/diagrams/system-overview.png)

The **job workload** processes jobs and stores their status. The **control
plane** serves the operator console and keeps separate records of experiments,
incidents, approvals, and verification.

| Component | What it does |
| --- | --- |
| **Control API** | Handles operator sign-in, serves the console, and records experiments, incidents, and recovery approvals. |
| **Action worker** | Submits experiment jobs and carries out approved recovery actions on supported local targets. |
| **Evidence worker** | Collects observations and verifies job results and recovery conditions separately from the action worker. |
| **Job API and worker** | The API accepts jobs and reports their status. The worker processes jobs and records the outcome. |
| **Dispatchers** | Publish saved work messages from PostgreSQL to Redis Streams. The job workload and control plane each have a dispatcher. |
| **Trial coordinator** | Records checks before a local fault trial and expires approvals or requests that time out. |

The Job API saves the job and its pending delivery message in one PostgreSQL
transaction. The dispatcher can send the message once Redis is available.
If a message is redelivered, the database checks the current worker claim
before accepting completion. [System design and permissions](docs/architecture/system.md)

**Diagrams** · [Job processing](docs/architecture/diagrams/job-processing-and-verification.png) ·
[Controlled recovery](docs/architecture/diagrams/controlled-recovery.png) ·
[Observability](docs/architecture/diagrams/observability-and-alerting.png) ·
[AWS networking](docs/architecture/diagrams/aws-eks-deployment.png) ·
[CI and release](docs/architecture/diagrams/ci-and-release.png)

## Recovery workflow

1. Start a **Queue Burst** experiment. OpsProof submits a small batch of jobs
   and records their IDs.
2. If the queue backs up and an alert fires, inspect the incident and check
   how recently worker readiness and queue depth were observed.
3. Approve an eligible recovery. In local Kubernetes, this restores one stopped
   worker. The proposal expires and the action worker rechecks policy before acting.
4. Review the result. OpsProof checks each submitted job by ID as well as the
   required recovery conditions, including worker readiness and alert resolution.
   An outcome that cannot be confirmed is recorded as indeterminate.

## Verified results

| Check | Environment | Recorded result |
| --- | --- | --- |
| [Queue Burst](docs/public/README.md#aws-eks-deployment-verification) | AWS EKS | 5 submitted jobs, 5 verified completions, 0 failures. |
| [Teardown audit](docs/public/README.md#teardown) | AWS | Zero outstanding resources across 59 recorded resource identities. |
| [Fault trials](docs/public/README.md#recovery-and-ui-evidence) | Local Kubernetes | Six scenario records with evidence of the outcome and cleanup. |
| [Scaling comparison](docs/public/README.md#local-results-and-screenshots) | Local Kubernetes | Median job completion p95 was 101.43 s with fixed replicas, 102.27 s with API autoscaling, and 35.42 s with KEDA worker scaling. |

The scaling comparison used three accepted trials per mode. The verified EKS
run observed one job worker replica with recovery disabled. The AWS environment
was torn down after verification. [Queue Burst screenshot](docs/public/screenshots/aws/queue-burst-verification.png)

## Getting started

- **Run locally.** Follow the [Kubernetes setup guide](docs/operations/local-platform.md)
  to deploy the services, run the smoke check, and open the private console.
- **Develop and test.** Follow the [developer guide](docs/engineering/repository-structure.md)
  for tool versions, locked dependencies, and source validation.
- **Reproduce the AWS run.** Follow [deployment](docs/cloud/deploy-eks.md) and
  [verification and teardown](docs/cloud/verification-and-teardown.md).

<details>
<summary>Source validation commands</summary>

Run from the repository root in Git Bash after installing the developer tools.

```bash
uv sync --project apps/control-plane --locked
uv sync --project apps/demo-workload --locked
npm --prefix apps/web ci
uv run --project apps/control-plane --locked --with PyYAML==6.0.3 \
  python -m scripts.cloud.install_controllers lock --execute
uv run --project apps/control-plane --locked python -m scripts.reliability.validate_source
```

</details>

[Runtime advisory AI](docs/engineering/advisory-evaluation.md) is disabled.
