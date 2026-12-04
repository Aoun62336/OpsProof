# Deploy OpsProof on EKS

This is the owner-run procedure for a temporary Mumbai deployment. The
[cloud profile](readiness.md) defines its scope and links the previous AWS
exercise. Complete the checks for this session before writing to AWS. Use Git
Bash from the repository root.

## Review the release and prepare the session

- Verify the approved commit, CI checks, and all six image digests and
  attestations using the [release procedure](../engineering/release.md).
- Install the checked toolchain from the [developer guide](../engineering/repository-structure.md)
  plus AWS CLI, Terraform, kubectl, Helm, Docker, jq, and GitHub CLI. Confirm
  their versions and required authentication before starting.
- Follow the [identity and cost guide](identity-and-cost.md) for the
  `opsproof-cloud` profile, private operator access, and an agreed teardown
  deadline. Keep the local cluster and its kubeconfig separate.

Use a private workspace with owner-restricted filesystem access. Use absolute
Windows paths for files passed to native executables:

```bash
mkdir -p .runtime/cloud/private
private=$(cygpath -am .runtime/cloud/private)
export AWS_PROFILE=opsproof-cloud AWS_DEFAULT_REGION=ap-south-1
export AWS_EC2_METADATA_DISABLED=true AWS_PAGER=''
aws sts get-caller-identity --profile opsproof-cloud --output json
aws configure get region --profile opsproof-cloud
```

Confirm the account, assumed role, and Mumbai region before continuing. Store
tfvars, saved plans, state, inventories, and raw captures privately.

## Check account and regional offerings

Run these read-only queries using the reviewed profile. Set `postgres` to the
minor version under review. Choose only offerings supported by this account.

```bash
kubernetes=1.37
postgres='REPLACE_WITH_REVIEWED_POSTGRES_MINOR'
aws ec2 describe-availability-zones --filters Name=state,Values=available
aws ec2 describe-instance-type-offerings --location-type availability-zone \
  --filters Name=instance-type,Values=m7i-flex.large
aws service-quotas get-service-quota --service-code ec2 --quota-code L-1216C47A
aws eks describe-cluster-versions
aws rds describe-db-engine-versions --engine postgres --engine-version "$postgres"
aws rds describe-orderable-db-instance-options --engine postgres \
  --engine-version "$postgres" --db-instance-class db.t4g.micro --vpc

for addon in eks-pod-identity-agent vpc-cni kube-proxy coredns aws-ebs-csi-driver metrics-server; do
  aws eks describe-addon-versions --addon-name "$addon" \
    --kubernetes-version "$kubernetes" || break
done
```

Any failed or missing result blocks the corresponding selection. Check service
quotas for EKS, RDS, VPC/compute, NAT/EIP, ALB, API Gateway/VPC Link, and storage.
Confirm two distinct AZs, AL2023/x86_64 node support, and Single-AZ gp3 RDS
eligibility. Inspect each chosen add-on's configuration with
`aws eks describe-addon-configuration`. Record the actual exact versions and
capture times. Reprice before the owner approves the saved plans.

## Apply the state backend and private platform in order

Follow [Terraform operations](terraform-operations.md) for example input files,
per-root tool directories, and saved-plan commands. Review and apply the
state-bootstrap root first. Use the resulting private bucket and separate state
keys to initialize the platform and public-edge backends.

Review and owner-apply the platform CREATE plan after the topology check.
Use the reviewed temporary node policy for CNI bootstrap. Keep direct access
to the RDS master secret disabled until the narrow credential bootstrap step.
Preserve partial state and record actual resources on any failed apply.

## Verify the private runtime before creating the public edge

Use a dedicated kubeconfig, then check the two workers and selected add-ons:

```bash
kubeconfig="$private/kubeconfig"
aws eks update-kubeconfig --name opsproof-cloud --region ap-south-1 \
  --profile opsproof-cloud --kubeconfig "$kubeconfig" --alias opsproof-cloud-temporary
kubectl --kubeconfig "$kubeconfig" --context opsproof-cloud-temporary \
  get nodes -L topology.kubernetes.io/zone
kubectl --kubeconfig "$kubeconfig" --context opsproof-cloud-temporary get pods -A
```

Follow [runtime deployment](runtime-deployment.md) for controllers,
credentials, migration, authorization and network verification. Confirm
service and capacity checks, then remove temporary master and node access.
Use private loopback port-forwards. Once the internal ALB listener is healthy,
bind and review the edge plan against the actual platform outputs. The owner
applies that saved plan and verifies the restricted HTTPS routes.

## Record acceptance and tear down

Use [cloud verification and teardown](verification-and-teardown.md). Capture
the commit, six registry digests, timestamps, observed results, and exact
resource identities before deletion. Sanitize any screenshots for sharing.
Remove public edge first, let controllers clean up their resources, then
destroy platform, owned credentials, and the backend last. Verify absence and
review settled billing separately.
