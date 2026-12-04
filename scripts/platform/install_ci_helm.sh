#!/usr/bin/env bash
set -euo pipefail

cd "$RUNNER_TEMP"
archive=helm-v4.1.4-linux-amd64.tar.gz
curl --fail --location --silent --show-error -O "https://get.helm.sh/$archive"
curl --fail --location --silent --show-error -O "https://get.helm.sh/$archive.sha256sum"
sha256sum --check "$archive.sha256sum"
tar -xzf "$archive"
mkdir -p "$RUNNER_TEMP/platform-bin"
cp linux-amd64/helm "$RUNNER_TEMP/platform-bin/helm"
echo "$RUNNER_TEMP/platform-bin" >> "$GITHUB_PATH"
