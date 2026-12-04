"""File and link allowlists for the static evidence site."""

import hashlib
from pathlib import Path

SCREENSHOT_DIR = "screenshots/aws"
SCREENSHOTS = frozenset(
    {
        "eks-node-groups.png",
        "loki-job-completion.png",
        "prometheus-alert-rule.png",
        "queue-burst-verification.png",
        "read-only-runbooks.png",
        "tempo-job-trace.png",
        "worker-readiness.png",
    }
)
IMAGE_PATHS = frozenset(f"{SCREENSHOT_DIR}/{name}" for name in SCREENSHOTS)
ROBOTS = b"User-agent: *\nDisallow: /\n"
CSP = (
    "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; "
    "base-uri 'none'; form-action 'none'"
)
REPO = "https://github.com/Aoun62336/OpsProof"
REVIEWER_SECTIONS = (
    ("system", "Overview"),
    ("workloads", "Workloads"),
    ("local-results", "Reliability trials"),
    ("aws-deployment", "Deployment evidence"),
    ("reproduce", "Reproduce"),
)
DOC_LINKS = {
    "System architecture": f"{REPO}/blob/main/docs/architecture/system.md",
    "Local Kubernetes setup": f"{REPO}/blob/main/docs/operations/local-platform.md",
    "AWS deployment and teardown guide": f"{REPO}/blob/main/docs/cloud/deploy-eks.md",
    "Benchmark and deployment evidence": f"{REPO}/blob/main/docs/public/README.md",
}


def read_screenshot(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
        raise ValueError(f"Missing or invalid screenshot: {path.name}")
    image = path.read_bytes()
    png_end = bytes.fromhex("49454e44ae426082")
    if not image.startswith(b"\x89PNG\r\n\x1a\n") or not image.endswith(png_end):
        raise ValueError(f"Expected a PNG screenshot: {path.name}")
    return image


def artifact_sha256(files: dict[str, bytes]) -> str:
    rows = "".join(f"{hashlib.sha256(files[name]).hexdigest()}  {name}\n" for name in sorted(files))
    return hashlib.sha256(rows.encode("utf-8")).hexdigest()
