# Terraform roots for the temporary AWS profile

Run from the repository root. Each subdirectory is an independent Terraform
root with its own state. Start with the
[AWS deployment runbook](../../docs/cloud/owner-deployment-session.md) and use
[Terraform operations](../../docs/cloud/terraform-operations.md) for native
validation, private inputs, initialization, and saved plans.

| Root | State and responsibility |
| --- | --- |
| `state-bootstrap/` | Private local state for the encrypted, versioned, public-blocked backend bucket. Apply first and destroy last. |
| `platform/` | Its own S3 state key for VPC, two zonal NAT gateways, private managed EKS nodes, identity, add-ons, security groups, and private Single-AZ RDS. |
| `public-edge/` | Its own S3 state key for API Gateway and VPC Link. Apply after the internal ALB listener is healthy. Destroy before the platform. |

All roots default paid resources off and pin AWS provider 6.73.0. The checked-in
tests use mocked AWS providers. The
[cloud profile](../../docs/cloud/readiness.md) explains deployment limits and
the [teardown guide](../../docs/cloud/verification-and-teardown.md) covers
controller-created resources and exact-identity absence checks.
