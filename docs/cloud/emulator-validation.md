# Validate AWS integrations with AWS Emulator

Local integration validation used AWS Emulator 1.0.385 and ran 34 loopback SDK
requests. The owned emulator container and generated session credentials were
removed. The validation made no real AWS or model requests.

## What was tested

- Secrets Manager helpers created tagged application and migration credentials,
  resumed with the existing passwords, and requested deletion.
- S3 round-tripped a versioned object and rejected a conflicting conditional lock.
- Cleanup verified absence of emulated objects and removed private session files.
- Endpoint guards rejected external hosts, plaintext, and unexpected ports.

The validation covers API client behavior and reconciliation. Test IAM, EKS,
RDS, Terraform state, networking, and quotas in the actual deployment
environment. See [AWS Emulator security guidance](https://docs.aws.amazon.com/emulator/latest/userguide/security.html).

## Run local validation

Use Git Bash from the repository root with Docker, jq, curl and GnuPG. The
[toolchain lock](../../infra/emulator/toolchain.json) pins the package, publisher
fingerprint, platform, base image and SDK. Use an isolated download directory
and a build context containing only the verified RPM and Dockerfile.

```bash
(
  set -euo pipefail
  lock=infra/emulator/toolchain.json
  package=$(mktemp -d)
  mkdir -p "$package/context" "$package/gnupg"

  curl --fail --location "$(jq -erj '.package.source' "$lock")" \
    --output "$package/context/aws-emulator.rpm"
  curl --fail --location "$(jq -erj '.signature.source' "$lock")" \
    --output "$package/aws-emulator.rpm.sig"
  curl --fail --location https://downloads.aws.com/keys/gpg/current.asc \
    --output "$package/aws-publishing.asc"

  printf '%s  %s\n' "$(jq -erj '.package.sha256' "$lock")" \
    "$package/context/aws-emulator.rpm" | sha256sum -c -
  printf '%s  %s\n' "$(jq -erj '.signature.sha256' "$lock")" \
    "$package/aws-emulator.rpm.sig" | sha256sum -c -

  gpg --homedir "$package/gnupg" --import "$package/aws-publishing.asc"
  gpg --homedir "$package/gnupg" --fingerprint
  gpg --homedir "$package/gnupg" --status-fd 1 \
    --verify "$package/aws-emulator.rpm.sig" "$package/context/aws-emulator.rpm" \
    > "$package/signature-status.txt"
  fingerprint=$(jq -erj '.publisher_fingerprint' "$lock")
  awk -v expected="$fingerprint" '
    $1 == "[GNUPG:]" && $2 == "VALIDSIG" && ($3 == expected || $NF == expected) { valid = 1 }
    END { exit !valid }
  ' "$package/signature-status.txt"

  cp infra/emulator/Dockerfile "$package/context/Dockerfile"
  docker build --platform linux/amd64 -t opsproof-emulator:1.0.385 "$package/context"
)
```

Both hashes, the signature, and the pinned fingerprint must match before the
build. The package and signing-key procedure follow
[AWS Linux installation guidance](https://docs.aws.amazon.com/emulator/latest/userguide/getting-started-linux.html).

```bash
uv run --project apps/control-plane --locked --with boto3==1.44.3 --with botocore==1.44.3 \
  python -m scripts.cloud.validate_emulator --execute
```

The runner uses only `https://127.0.0.1:9297`, an isolated CA, generated session
credentials, and bounded SDK requests. Its container is nonroot and read-only,
with a private session mount and no Docker socket. Keep Terraform pointed at its
intended deployment environment.

Private receipts are preserved at their original
`.runtime/verification/cloud/emulator/` locators. See
[artifact retention](../engineering/repository-structure.md#generated-files-and-retention)
for how historical records are resolved. Earlier failed deletion receipts retain
their original outcomes. Use the current result to check the emulator's cleanup.
