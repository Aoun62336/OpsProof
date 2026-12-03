# syntax=docker/dockerfile:1.7
FROM --platform=$BUILDPLATFORM golang:1.27.4-alpine@sha256:70bd7ddea8b6cbe5d6943cde279d6b67feb10cc924fb9100d1d8757c1575b280 AS build

# Stable Tempo v3.1.1. Verify the archive before applying the reviewed backport.
ADD --checksum=sha256:a42f9ffacb3f8fdca315f15fd9fda855607c43cfb9c20e4ec86c084585036497 https://codeload.github.com/grafana/tempo/tar.gz/9db7df79d2af105a90d96484e6403e1fda0d011e /tmp/tempo.tar.gz
COPY dependencies.patch go.sum /tmp/backport/
WORKDIR /src
RUN apk add --no-cache patch \
    && tar -xzf /tmp/tempo.tar.gz --strip-components=1 --exclude '*/vendor' \
    && patch --batch --fuzz=0 -p1 < /tmp/backport/dependencies.patch \
    && LC_ALL=C sort -u go.sum /tmp/backport/go.sum > /tmp/tempo.go.sum \
    && mv /tmp/tempo.go.sum go.sum

ARG TARGETOS
ARG TARGETARCH
ENV CGO_ENABLED=0 GOTOOLCHAIN=local
RUN --mount=type=cache,target=/go/pkg/mod --mount=type=cache,target=/root/.cache/go-build \
    GOOS="$TARGETOS" GOARCH="$TARGETARCH" go build -mod=readonly -trimpath \
        -ldflags="-s -w -X main.Version=v3.1.1-opsproof.1 -X main.Revision=9db7df79d2af105a90d96484e6403e1fda0d011e" \
        -o /out/tempo ./cmd/tempo \
    && go version -m /out/tempo | grep -E 'config/configgrpc[[:space:]]+v1\.71\.0[[:space:]]' \
    && go version -m /out/tempo | grep -E 'config/confighttp[[:space:]]+v1\.71\.0[[:space:]]' \
    && go version -m /out/tempo | grep -E 'go-jose/go-jose/v4[[:space:]]+v4\.1\.9[[:space:]]' \
    && mkdir -m 0700 /out/storage

FROM gcr.io/distroless/static-debian13:nonroot@sha256:8ce6dd87e9823c5b48dcfb2c8604714ccb351ce59607327bcc4957448da279b5
LABEL org.opencontainers.image.version="3.1.1-opsproof.1" \
      org.opencontainers.image.licenses="AGPL-3.0-only" \
      org.opencontainers.image.vendor="OpsProof" \
      org.opencontainers.image.description="Stable Grafana Tempo with the OpenTelemetry security update"
COPY --from=build /out/tempo /usr/bin/tempo
COPY --from=build --chown=10001:10001 /out/storage /var/tempo
COPY --from=build /src/LICENSE /usr/share/licenses/tempo/LICENSE
COPY --from=build /src/LICENSING.md /usr/share/licenses/tempo/LICENSING.md
USER 10001:10001
EXPOSE 3200 4318
ENTRYPOINT ["/usr/bin/tempo"]
