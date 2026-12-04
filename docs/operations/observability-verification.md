# Monitoring and alerting

Use metrics to identify a symptom, then check logs and traces for the affected
request or job. [Prometheus](../../observability/prometheus.yml) scrapes metrics,
Alertmanager routes alerts, and the Collector exports logs to Loki and traces
to Tempo. Grafana provides the dashboards and links between signals.

## Metrics and alerts

The Kubernetes metrics Services include unready Pods so Prometheus can observe
failed API replicas. Application Services route to Ready Pods. Both failed and
missing metrics targets can alert. Shared PostgreSQL counts and ages use the
maximum across observers to avoid counting one job more than once. A failed
database probe reports an unknown value and preserves the last successful
observation timestamp. Counts are jobs or experiments. Ages are seconds.
Completion and observation timestamps are Unix seconds.

| Signal | Threshold or interpretation |
| --- | --- |
| Oldest queued work | Above 45 seconds |
| Work stalled in processing | Processing and time since last completion exceed 60 seconds for demo work or 300 seconds for control work |
| Application HTTP error ratio | Above 1% with at least 100 application requests over five minutes |
| Application HTTP p95 | Above 1 second at more than 0.1 requests per second over five minutes |

The [alert rules](../../observability/alerts.yml) own the exact expressions,
hold times, and severity. These thresholds apply to the controlled workload. HTTP objectives
exclude health and metrics paths. Asynchronous job completion has its own
measurements. The rules also cover dependencies, partial replica availability,
telemetry backends, notification failures, and Collector export pressure.

## Trace a job

W3C trace context crosses the API, the durable outbox, and Redis Streams.
For a sampled job, search Loki by its exact job ID, then look up the associated
trace ID in Tempo in the job's time window. An unsampled job may have a log
with a trace ID and no retained trace. Treat trace lookup as its own check.
Control runs have run IDs, and demos have job IDs. Credential values and
baggage are excluded from propagation.

The [AWS evidence](../public/README.md#aws-eks-deployment-verification) includes a Loki
completion log and a separate sampled Tempo trace spanning the Job API,
dispatcher and worker. The alert screenshot captures a configured rule in its
inactive state. Notification delivery requires a separate firing and receipt.

## Deployment and checks

The Collector has a bounded persistent queue of 256 requests per exporter and
120 seconds of retries. Persistence covers queued exports. In-memory batches
can still be lost on process interruption. Telemetry containers use bounded
resources and storage, nonroot users and read-only roots. Prometheus gets an
expiring Kubernetes node-metrics identity, with direct kubelet TLS verified.

For Compose, prepare credentials and the named volume roots from the repository
root. Preparation preserves existing data ownership.

```bash
uv run --project apps/control-plane --locked python -m scripts.compose.prepare_observability --storage
```

The [image lock](../../observability/images.lock.json) pins four external images.
Compose builds Grafana and Tempo from source-controlled Dockerfiles. Kubernetes
uses the reviewed local or released image IDs. See
[container security](../engineering/container-security.md) for inventory and
scan policy, including how the scratch Collector is checked.

Use artifacts from the [observability workflow](../../.github/workflows/observability.yml)
build step to run the same configuration and disposable runtime checks.

```bash
tempo_id=$(docker image inspect opsproof-tempo:verification --format '{{.Id}}')
grafana_id=$(docker image inspect opsproof-grafana:verification --format '{{.Id}}')
fixture_id=$(docker image inspect opsproof-telemetry-fixture:verification --format '{{.Id}}')

uv run --project apps/control-plane --locked python -m scripts.platform.validate_observability \
  --tempo-image "$tempo_id" --output .runtime/verification/observability-config
uv run --project apps/control-plane --locked python -m scripts.platform.verify_observability_runtime \
  --fixture-image "$fixture_id" --grafana-image "$grafana_id" --tempo-image "$tempo_id" \
  --output .runtime/verification/observability-runtime
```

Configuration checks cover pinned binaries, rendered profiles and alert rules.
Disposable runtime checks use owned containers and volumes to test export,
query, and webhook delivery. Allow 2 GiB free host RAM for the runtime gate.

For an attended deployment, forward Prometheus and Alertmanager to explicit
loopback ports 19090 and 19093. The independent watch checks both services
without using the OpsProof API.

```bash
uv run --project apps/control-plane --locked python -m scripts.platform.watch_observability --watch --duration 300
```

Unknown or stale evidence and unavailable endpoints fail the watch. It runs
only while the operator is present and uses no external notification provider.
