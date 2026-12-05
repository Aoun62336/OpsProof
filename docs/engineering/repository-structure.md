# Developer setup and repository map

Use this guide to identify the right code owner, set up a clean checkout, and
run source checks. For system behavior see the
[architecture](../architecture/system.md). For cluster setup see
[local Kubernetes](../operations/local-platform.md).

## Toolchain

| Task | Tools |
| --- | --- |
| Python and web development | Git, Python 3.14, uv 0.13.7, Node.js 24, npm. Use the committed Python and npm lockfiles. |
| Source and infrastructure checks | Helm 4.1.4 and Terraform 1.17.1 are the versions used by CI. The native secret-scanner version and checksums are in `scripts/security_tools.py`. |
| Local runtime | Docker with Linux containers, k3d, kubectl, and Helm. The local preflight checks installation, context prerequisites, and resource headroom. |
| AWS release and deployment | AWS CLI, GitHub CLI, jq, and the infrastructure tools above. See [release](release.md) and the [AWS runbook](../cloud/deploy-eks.md). |
| Load trials | k6 and a reviewed local deployment. Use the [trial protocol](../operations/reliability-verification.md). |

## Bootstrap a clean checkout

Run from the repository root in Git Bash:

```bash
uv sync --project apps/control-plane --locked
uv sync --project apps/demo-workload --locked
npm --prefix apps/web ci
uv run --project apps/control-plane --locked python -m scripts.reliability.validate_source
```

The source gate resolves the pinned native scanner through the
[security tool bootstrap](../../scripts/security_tools.py). It verifies the
archive checksum when fetching the tool. Source validation records commands,
exit codes, and source hashes in ignored local output. It covers Python and web checks, Helm rendering, schema
validation, k6 script syntax, and secret scanning. It uses public dependencies
as needed. The [Terraform guide](../cloud/terraform-operations.md#validate-without-aws)
covers mock validation. [Reliability verification](../operations/reliability-verification.md)
covers disposable SQL/browser and live Kubernetes checks.

For local execution, start with [the environment example](../../.env.example)
only if `.env` is absent. Supply independent local credentials. Keep runtime
AI and recovery disabled until their separate operating requirements are met.
Install from locks in a fresh checkout. Virtual environments, installed
packages, and another workspace's runtime files are local state.

## Where code belongs

| Path | Responsibility |
| --- | --- |
| `apps/control-plane/` | Authenticated API, experiment and incident state, action/evidence workers, migrations, and tests. |
| `apps/demo-workload/` | Job API, PostgreSQL job state, durable outbox, Redis Streams dispatcher, workers and tests. |
| `apps/web/` | Operator console, unit and browser checks, build and serving configuration. |
| `apps/edge-proof/` | Isolated public static probe. |
| `infra/` | Terraform roots, deployment profiles, controller policy, local cluster config, and emulator packaging. |
| `observability/` | Metric discovery, alert rules, log/trace exports, data sources, and image inputs. |
| `scripts/` | Compose, platform, reliability, and cloud tooling. Invoke Python modules from the repository root. |
| `benchmarks/` and `.github/` | Frozen evaluation inputs, load profile, CI, release and dependency updates. |

Use existing module and test naming conventions. API routes, Helm keys,
migration revisions, acknowledgment strings, and benchmark identities are
compatibility contracts. Use **job processing workload** and **operator console**
for reader-facing descriptions. Use the exact resource, API, or schema name
when documenting a command or integration.

## Generated files and retention

Keep source, config, migrations, locks, and curated evidence in Git. Current
private results belong under ignored `.runtime`. The external tool/cache
directory is `%LOCALAPPDATA%/OpsProof` on Windows and
`${XDG_CACHE_HOME:-~/.cache}/opsproof` on Linux, with the optional
`OPSPROOF_LOCAL_DIR` override. Keep tools/caches separate from state, kubeconfigs,
and unique evidence. Preserve historical receipts at their recorded identities.
`scripts.paths.read_artifact` resolves the current and retained historical
locations. Broad Git cleanup can remove local secrets, data, and unique results.

Review [dependency updates](../../.github/dependabot.yml) with the affected
tests and the corresponding deployment or release guide.

## Pull request checks

[OpsProof CI](../../.github/workflows/ci.yml) scans PR commits for secrets and
selects checks from the files changed in the proposed merge. An unrelated
follow-up can reuse a passing suite from that PR when its inputs match.
A README-only PR runs the planning and secret scan job. Skipped suites
appear in the check list and use no runner. Checks run before merge. The full telemetry and source security workflows also run on
a schedule and can be started manually. Publication has separate approval
workflows described in the [release guide](release.md).
