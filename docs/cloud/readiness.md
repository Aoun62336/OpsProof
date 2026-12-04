# Cloud profile and deployment gates

OpsProof's temporary EKS profile runs the workload, the private operator console,
and the monitoring stack. Operators can inspect the supported worker and verify
job completion. Recovery actions and runtime AI are disabled in this profile.
The public HTTPS endpoint serves an isolated static ingress probe.

The [December 2, 2026 deployment evidence](../public/README.md#temporary-aws-deployment)
shows the exercise and its teardown. Its images, observed behavior, and resource
audit belong to that run.

## What the cloud configuration provides

| Area | Cloud profile |
| --- | --- |
| Infrastructure | Separate Terraform state roots for the backend, private platform, and public edge. Paid resources default to disabled. |
| Compute and networking | Two private managed EKS node groups in different Availability Zones, with one node and one NAT gateway per zone. The EKS API has private access and a public endpoint restricted to the reviewed operator IPv4 CIDR. |
| Data | Single-AZ RDS PostgreSQL for control-plane state, separated application and migration roles, authenticated TLS for Redis, and encrypted gp3 persistent volumes where configured. |
| Access | Loopback port-forwarding for the operator console, Grafana, and Argo CD. Pod Identity scopes controller access. The cloud observer can read the named demo worker. |
| Monitoring and scaling | Shared telemetry configuration, per-replica API discovery, app-level HPA and KEDA definitions. The node groups have fixed capacity. |
| Ingress | API Gateway routes GET requests to the static probe through a VPC Link and internal ALB. The operator API has no public route. |

The deployment uses a Single-AZ database and some single-replica dependencies.
The recorded worker observation stayed at one replica. The
[scaling measurements](../public/README.md#local-results-and-screenshots) are
from local Kubernetes. The local Rollouts/Gateway progressive-delivery profile
has separate evidence.

## Gates for a new AWS session

1. Review [release trust](../engineering/release.md) for the six current image
   roles. Use a complete manifest with verified registry digests and attestations
   from one approved workflow run.
2. Verify the account, deployment role, Mumbai region, exact service versions,
   capacity, costs, and a teardown deadline. Use the
   [identity and cost review](identity-and-cost.md) before any cloud write.
3. Follow the [owner deployment runbook](owner-deployment-session.md). Review
   each Terraform plan, verify the private runtime, and create the edge after
   the internal ALB is healthy.
4. Record [live acceptance and teardown](verification-and-teardown.md). Use
   exact resource identities and current discovery for cleanup. Confirm settled
   cost separately if reporting what the exercise cost.

The [Terraform procedures](terraform-operations.md) and
[emulator rehearsal](emulator-rehearsal.md) cover offline checks. See the
[container security guide](../engineering/container-security.md) for the open
controller-review and Grafana distribution items.
