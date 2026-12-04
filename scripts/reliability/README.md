# Reliability tooling

This directory contains source and image checks, trial execution and independent
verification, exact-job load tools, and advisory evaluation. Run modules from
the repository root with the locked control-plane environment.

| Task | Entry point and scope |
| --- | --- |
| Validate source | `validate_source` runs locked application, chart, and secret checks. |
| Validate the Python image | `validate_python_image` uses a locally available image and owned TLS PostgreSQL/Redis fixtures. |
| Validate SQL and browser behavior | `validate_postgres` creates a disposable database and optionally runs the isolated browser harness. |
| Run or reconcile a trial | `run_local_trial` and `reconcile_local_trial` use the explicit local cluster. |
| Reconcile job results under load | `run_k6_local` checks exact submitted IDs. `analyze_capacity` reads comparable trial receipts. |
| Check advisory behavior | `qualify` supports offline deterministic checks. `evaluate_advisory` works from frozen inputs and a separately reviewed request limit. |

```bash
uv run --project apps/control-plane --locked python -m scripts.reliability.validate_source
uv run --project apps/control-plane --locked python -m pytest scripts/reliability/tests -q
```

The image check requires Docker and 2 GiB free host RAM. For `--image` use the
exact Docker image ID or a concrete local image reference. The
[approved release workflow](../../.github/workflows/release.yml) shows the
checks for both applications. Results cover TLS acceptance and rejection,
runtime and worker behavior, cooperative shutdown, and owned fixture cleanup.

Use the [reliability runbook](../../docs/operations/reliability-verification.md)
for live trial prerequisites, commands, and evidence. The
[advisory decision](../../docs/engineering/advisory-evaluation.md) documents
runtime status and qualification limits.
