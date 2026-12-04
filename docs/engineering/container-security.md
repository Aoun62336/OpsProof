# Container security and release checks

The [release workflow](release.md) scans the built images before publication.
Trivy blocks HIGH and CRITICAL findings, including unfixed findings. The
source workflow scans source and Git history with redacted Gitleaks output
and checks infrastructure and dependencies with Trivy.

## Build and runtime controls

- Python images use pinned Wolfi, signed package updates, and locked production
  Python dependencies. CI checks real PostgreSQL and Redis TLS against both
  final Python images, including certificate, hostname, and authentication
  rejection cases.
- Web and edge images refresh signed Alpine packages and require the corrected
  libxml2 floor. The web image serves bundled dependency and font notices at
  `/third-party-licenses.txt`.
- Runtime profiles use nonroot identities, read-only root filesystems and
  dropped capabilities where specified in their deployment manifests.
- Prometheus, Alertmanager, Loki and the OpenTelemetry Collector have immutable
  references in [the telemetry image lock](../../observability/images.lock.json).
  OpsProof builds Grafana and Tempo from their Dockerfiles. The full telemetry
  check scans OS packages and embedded Go modules. It requires actual package
  inventories. The official scratch Collector has a Go binary inventory and
  no distribution packages.

## Tempo backport and Grafana plugin findings

The previous Tempo 3.1.1 image embedded vulnerable OpenTelemetry configuration
modules at `0.153.0`. The current [Tempo Dockerfile](../../observability/tempo/Dockerfile)
builds checksum-verified stable source with both modules at `1.71.0` and
`go-jose/v4` at `4.1.9`. It checks those versions in the binary and includes the
upstream license. The [backport](../../observability/tempo/dependencies.patch)
and [added checksums](../../observability/tempo/go.sum) record what is rebuilt.
Replace the backport with a supported upstream stable image once the fixed
modules, complete scan, and monitoring checks have been verified.
[OpenTelemetry advisory](https://github.com/advisories/GHSA-vf52-ppm4-c35w) and
[Go JOSE advisory](https://github.com/advisories/GHSA-mgcc-cww5-fp2q).

Grafana's bundled Tempo plugin is a separate binary. Two Trivy findings use its
Go pseudo-version as a version signal. The release gate checks that the exact
embedded plugin revision includes both upstream fixes and binds the OpenVEX
`fixed` statement to that binary, image and finding. A changed identity or failed
ancestry check invalidates the statement. Raw scans and the verification receipts
remain available for inspection.

## Grafana distribution review

The [Grafana Dockerfile](../../observability/grafana/Dockerfile) copies the
CleanStart server, web assets, and Loki, Prometheus and Tempo plugins from a
pinned image onto Wolfi. It uses a supported OS advisory feed for the resulting
image. The pinned registry image advertises AGPL-3.0-only. Grafana's
[v13.3.2 upstream licensing file](https://github.com/grafana/grafana/blob/v13.3.2/LICENSING.md)
describes the upstream license and exceptions.

The exact build's distributor notices and corresponding source for the copied
server, assets, and plugins still require confirmation before republishing.
Record exact source and patch references and verify the notices are available
for the distributed artifact. An SBOM, image scan, and upstream version tag
provide component and security evidence but do not establish the distribution
record by themselves.

## Dated checks and open items

- The November 21, 2026 remediation verified the Wolfi Python runtime,
  patched SQLite, signed Alpine updates, and TLS/auth behavior on recorded
  local images. Those image IDs and full scans are preserved in the private
  image-remediation receipts and Git history.
- The December 3 release review found higher-severity packages in older
  published image digests used for AWS EKS deployment verification. The subsequent
  rebuilt application artifacts passed local scans. Commit `694e639` passed
  the [hosted telemetry check](https://github.com/Aoun62336/OpsProof/actions/runs/47117515860)
  after the standalone Tempo patch. This is validation of the new source
  and scanned artifacts.
- The December 3 scan of expanded controller manifests reported five CRITICAL
  and seven HIGH configuration findings across Argo Rollouts, the AWS
  Load Balancer Controller, External Secrets, and KEDA. Review the actual
  controller permissions and settings against their responsibilities before
  the next AWS deployment.
