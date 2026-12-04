# Terraform validation and execution

The [Terraform directory guide](../../infra/terraform/README.md) maps the three
state boundaries. Start with the [deployment runbook](owner-deployment-session.md)
for release, account, cost, and owner approval checks.

## Validate without AWS

```bash
uv run --project apps/control-plane --locked python -m scripts.cloud.validate_infrastructure
```

This runs native formatting, backend-free locked initialization, validation,
and the committed mock tests. Each root has separate tool data. The provider
cache and validation data live outside the checkout.

## Prepare the private inputs

Run from the repository root in Git Bash. Set up `$private` and `AWS_PROFILE`
from the deployment runbook. Each live root needs its own `TF_DATA_DIR`, separate
from its state files and validation data:

```bash
artifact_root=$(uv run --project apps/control-plane --locked python -c 'from scripts.paths import local_root; print(local_root())')
artifact_root=$(cygpath -am "$artifact_root")
export TF_PLUGIN_CACHE_DIR="$artifact_root/cache/terraform"
mkdir -p "$TF_PLUGIN_CACHE_DIR"
```

Prepare these files under `$private`. Keep credentials out of them.

| File | Reviewed inputs |
| --- | --- |
| `state-bootstrap.tfvars` | `enable_paid_resources`, `expected_account_id`, a dedicated globally unique `bucket_name`, `approval_reference`, and `approval_acknowledgement`. |
| `platform.tfvars` | Use the [platform example](../../infra/terraform/platform/terraform.tfvars.example) with the actual account, AZs, operator role and CIDR, versions, cost review and controller policy. |
| `public-edge.tfvars` | Use the [edge example](../../infra/terraform/public-edge/terraform.tfvars.example) and actual platform outputs after the internal ALB listener is verified. |
| `platform-backend.s3.hcl`, `public-edge-backend.s3.hcl` | Use the [platform](../../infra/terraform/platform/backend.s3.hcl.example) and [edge](../../infra/terraform/public-edge/backend.s3.hcl.example) examples. Set the approved bucket and account and preserve separate state keys and S3 locking. |

Use `I_APPROVE_TEMPORARY_OPSPROOF_AWS_CHARGES` only after the owner has approved
the actual account and cost review. Review the
[ALB controller policy](../../infra/k8s/cloud/aws-load-balancer-controller-policy.json)
against its pinned source metadata. The Terraform test policy is an offline fixture.

## Create the backend

The bootstrap root creates the dedicated encrypted, versioned, public-blocked
S3 state bucket. Keep its own state private and local.

```bash
export TF_DATA_DIR="$artifact_root/terraform/deployment/state-bootstrap"
mkdir -p "$TF_DATA_DIR"
bootstrap_state="$private/state-bootstrap.tfstate"
bootstrap_plan="$private/state-bootstrap.plan"
terraform -chdir=infra/terraform/state-bootstrap init -input=false -lockfile=readonly
terraform -chdir=infra/terraform/state-bootstrap plan -input=false \
  -var-file="$private/state-bootstrap.tfvars" -state="$bootstrap_state" -out="$bootstrap_plan"
terraform -chdir=infra/terraform/state-bootstrap show -no-color "$bootstrap_plan"
```

After owner review of that exact plan:

```bash
terraform -chdir=infra/terraform/state-bootstrap apply -state="$bootstrap_state" "$bootstrap_plan"
```

## Plan and apply the platform, then the edge

Run each command only after the previous one succeeds. Check the human-readable
plan before consuming its private JSON export.

```bash
export TF_DATA_DIR="$artifact_root/terraform/deployment/platform"
mkdir -p "$TF_DATA_DIR"
platform_plan="$private/platform.plan"
platform_json="$private/platform-plan.json"
terraform -chdir=infra/terraform/platform init -input=false -lockfile=readonly \
  -backend-config="$private/platform-backend.s3.hcl"
terraform -chdir=infra/terraform/platform plan -input=false \
  -var-file="$private/platform.tfvars" -out="$platform_plan"
terraform -chdir=infra/terraform/platform show -no-color "$platform_plan"
terraform -chdir=infra/terraform/platform show -json "$platform_plan" > "$platform_json"
uv run --project apps/control-plane --locked python -m scripts.cloud.verify_domainless_plan \
  --plan-json "$platform_json"
```

The topology checker covers initial CREATE topology. Once IAM, network, cost,
and the full diff are approved, the owner applies the reviewed platform plan
with `terraform -chdir=infra/terraform/platform apply "$platform_plan"`. After
the [private runtime](runtime-deployment.md) and internal listener pass, repeat
backend initialization, plan, inspection, and reviewed apply for `public-edge`
with its own tool directory and inputs.

Keep direct master-secret access disabled outside credential bootstrap. Remove
the temporary CNI node policy after verifying Pod Identity and denied node
privileges. Review a fresh plan for each permission change. Preserve state
and inventory actual resources after a partial failure. Use
[teardown](verification-and-teardown.md) for reviewed destroy plans and
backend removal last.
