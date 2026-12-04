# AWS identity, preflight, and cost

Use the approved deployment role in the intended account. A named profile tells
the AWS CLI how to obtain short-lived credentials and which region to use.
Use `opsproof-cloud` for deployment and read-only verification. The EKS worker
and controller Pod Identity roles are separate from that operator identity.
GitHub Container Registry publication uses GitHub credentials and needs no
AWS deployment role.

## Browser sign-in and role assumption

The AWS exercise used an AWS CLI browser login into a source profile and role
assumption through the deployment profile. Use AWS CLI v2.32.0 or newer for
`aws login`, an authorized non-root source identity, and a deployment role
whose trust and identity policies the account owner has reviewed. For console
login, AWS documents the `SignInLocalDevelopmentAccess` policy. Role trust and
permission to call `sts:AssumeRole` are separate requirements.

Run in Git Bash. Set the actual role ARN for the reviewed account:

```bash
role_arn='REPLACE_WITH_APPROVED_ROLE_ARN'
aws configure set region ap-south-1 --profile opsproof-console
aws login --profile opsproof-console
aws configure set role_arn "$role_arn" --profile opsproof-cloud
aws configure set source_profile opsproof-console --profile opsproof-cloud
aws configure set region ap-south-1 --profile opsproof-cloud
aws sts get-caller-identity --profile opsproof-cloud --no-cli-pager
aws configure get region --profile opsproof-cloud
```

The STS account must match the reviewed account, the caller ARN must represent
the intended assumed role, and the region must be `ap-south-1`. Stop if the
profile resolves to a source IAM user or another account. Obtain the IAM role
ARN from the account owner. An STS session ARN is an identity receipt.

If the account uses IAM Identity Center, configure the named deployment profile
with `aws configure sso --profile opsproof-cloud` and authenticate with
`aws sso login --profile opsproof-cloud`. Use the assigned permission set and
repeat the same identity and region checks.

## Regional and account preflight

Confirm two available Mumbai Availability Zones, the planned worker instance type
and EC2 vCPU quota, and the account's service restrictions. Check the exact
Kubernetes version, six EKS add-on builds and their configuration schemas, and
orderable Single-AZ PostgreSQL for the selected instance class and storage.
Use the [deployment runbook](owner-deployment-session.md#check-account-and-regional-offerings)
for CLI checks. Capture outcomes privately. Check that the operator's current
public IPv4 CIDR and the role match the Terraform inputs.

## Review the cost envelope

Copy [the input example](cost-input.example.json) to
`.runtime/cloud/private/cost-input.json` after checking for an existing file.
Populate all 17 categories with current account and regional quotes. Include
two workers, two zonal NAT gateways and their public IPv4s, EKS, RDS, ALB, all
application and telemetry storage, data transfer, logs, snapshots, state storage,
and downstream charges. The telemetry renderer requests six 1 GiB PVCs. Allow
for teardown time and any retained resources. Confirm eligible service credits
separately from gross cost.

```bash
uv run --project apps/control-plane --locked python -m scripts.cloud.cost_envelope \
  --input .runtime/cloud/private/cost-input.json \
  --output .runtime/cloud/cost-review.json
```

The checker requires fresh quotes and evaluates the reviewed 12-hour envelope.
`REVIEW_ONLY` confirms the input arithmetic fits the configured limits.
An owner still reviews the actual saved plans and sets a teardown deadline.
Budget alerts can lag and do not stop AWS usage. Compare posted cost with
credits after billing settles.

[CLI browser login](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html),
[CLI role profiles](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-role.html),
and [AWS pricing](https://aws.amazon.com/pricing/).
