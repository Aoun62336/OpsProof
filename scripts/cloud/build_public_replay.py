"""Build strictly static, operator-reviewed OpsProof evidence replay.

No raw logs, sessions or live API wiring. Refuses suspicious input before writing
any public file. Human review of chosen evidence still remains mandatory.
"""

import argparse
import hashlib
import html
import json
import re
from datetime import datetime
from pathlib import Path

from scripts.cloud.public_site import (
    DOC_LINKS,
    IMAGE_PATHS,
    ROBOTS,
    SCREENSHOT_DIR,
    SCREENSHOTS,
    read_screenshot,
)

CASES = frozenset(
    {
        "worker_saturation",
        "faulty_release",
        "database_connectivity",
        "worker_failure",
        "downstream_latency",
        "misleading_evidence",
    }
)
FIELDS = frozenset(
    {
        "id",
        "scenario",
        "title",
        "environment",
        "source_commit",
        "source_tree_sha256",
        "source_dirty",
        "status",
        "observed_utc",
        "summary",
        "findings",
        "limitations",
        "source_evidence_sha256",
    }
)
SUSPICIOUS = re.compile(
    r"(?i)(AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|-----BEGIN |"
    r"(?:password|token|api[_-]?key|authorization|set-cookie)\s*[:=]|"
    r"Bearer\s+[A-Za-z0-9._-]+|\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z]{2,}\b|"
    r"https?://(?:10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[0-1])\.|127\.0\.0\.1))"
)


def text(value: object, maximum: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError("Missing, empty or overlong evidence text")
    if SUSPICIOUS.search(value):
        raise ValueError("Potential secret, personal identifier or internal URL in public evidence")
    if any(ord(ch) < 32 and ch not in "\n\t" for ch in value):
        raise ValueError("Control characters prohibited")
    return value.strip()


def validate_case(obj: dict) -> dict:
    if not isinstance(obj, dict) or set(obj) != FIELDS:
        raise ValueError("Evidence requires exact allowlisted schema; no raw log fields")
    if obj["scenario"] not in CASES:
        raise ValueError("Unknown scenario")
    if obj["environment"] not in ("local-compose", "local-k3d", "temporary-eks"):
        raise ValueError("Environment identity must be explicit")
    if obj["status"] not in ("succeeded", "failed", "aborted", "indeterminate", "blocked"):
        raise ValueError("Unsupported result status")
    if not re.fullmatch(r"[a-f0-9]{40}", obj["source_commit"]):
        raise ValueError("Require real source commit SHA1, no placeholder")
    if type(obj["source_dirty"]) is not bool:
        raise ValueError("Explicit clean/dirty source state required")
    if not isinstance(obj["source_tree_sha256"], str) or not re.fullmatch(
        r"[a-f0-9]{64}", obj["source_tree_sha256"]
    ):
        raise ValueError("Actual tested source tree SHA256 required")
    if not re.fullmatch(r"[a-f0-9]{64}", obj["source_evidence_sha256"]):
        raise ValueError("Require actual evidence SHA256, not a title")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,79}", obj["id"]):
        raise ValueError("Invalid public case identifier")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z", obj["observed_utc"]):
        raise ValueError("Require UTC timestamp")
    datetime.fromisoformat(obj["observed_utc"])
    for key, size in (("title", 90), ("summary", 900), ("limitations", 900)):
        text(obj[key], size)
    if not isinstance(obj["findings"], list) or not 1 <= len(obj["findings"]) <= 12:
        raise ValueError("One to twelve curated observations required")
    for finding in obj["findings"]:
        text(finding, 400)
    return obj


def render_deployment(record: dict) -> str:
    fields = {"checked_utc", "identities_checked", "identities_absent", "screenshots"}
    if not isinstance(record, dict) or set(record) != fields:
        raise ValueError("Expected only the public teardown summary and screenshot captions")
    checked, absent = record["identities_checked"], record["identities_absent"]
    if type(checked) is not int or type(absent) is not int or checked != absent or checked < 1:
        raise ValueError("Public teardown summary requires verification of every recorded identity")
    date = datetime.strptime(record["checked_utc"], "%Y-%m-%dT%H:%M:%SZ")
    audited = date.strftime("%Y-%m-%d %H:%M UTC")
    captures = record["screenshots"]
    if not isinstance(captures, list) or len(captures) != len(SCREENSHOTS):
        raise ValueError("Expected captions for every approved screenshot")
    seen = set()
    figures = []
    for capture in captures:
        if not isinstance(capture, dict) or set(capture) != {"file", "title", "caption"}:
            raise ValueError("Expected only a public screenshot filename, title, and caption")
        filename = capture["file"]
        if filename not in SCREENSHOTS or filename in seen:
            raise ValueError("Unknown or repeated screenshot")
        seen.add(filename)
        title = html.escape(text(capture["title"], 90))
        caption = html.escape(text(capture["caption"], 300))
        image = f"{SCREENSHOT_DIR}/{filename}"
        figures.append(
            f'<figure><a href="{image}"><img loading="lazy" src="{image}" alt="{title}"></a>'
            f'<figcaption><strong>{title}</strong><p>{caption}</p></figcaption></figure>'
        )

    return f'''
<nav aria-label="Evidence sections">
  <a href="#system">System</a>
  <a href="#aws-deployment">AWS deployment</a>
  <a href="#local-results">Local results</a>
  <a href="#reproduce">Reproduce</a>
</nav>
<section id="system">
  <h2>System</h2>
  <p>The private operator console uses a control API and durable evidence ledger.
  The demo API records jobs in PostgreSQL. A dispatcher publishes to Redis Streams and
  workers process the jobs. Prometheus, Loki, and Tempo capture metrics, logs, and traces.</p>
  <p>The separate AWS public path served a static probe through an API Gateway HTTP API
  and an internal load balancer reached over a VPC link.</p>
  <p><a href="{DOC_LINKS["System architecture"]}">View the architecture diagram</a></p>
</section>
<section id="aws-deployment">
  <h2>Temporary AWS deployment</h2>
  <p>On December 2, 2026, OpsProof ran on EKS in Mumbai with two managed node groups and a
  Single-AZ RDS PostgreSQL database for the control plane.</p>
  <div class="gallery">{"".join(figures)}</div>
  <h3>Verified teardown</h3>
  <p>At {audited}, the post-destroy audit verified that all
  <strong>{checked} recorded deployment resource identities were absent</strong>.
  It reported <strong>{checked - absent} outstanding</strong> within that inventory.</p>
</section>'''


def build(
    cases: list[dict], *, require_all: bool = False, deployment: dict | None = None
) -> str:
    if not isinstance(cases, list) or len(cases) > 24:
        raise ValueError("Expected a bounded set of curated evidence cases")
    if require_all and (
        len(cases) != len(CASES)
        or {x.get("scenario") for x in cases if isinstance(x, dict)} != CASES
    ):
        raise ValueError("Publication requires exactly one record for each of the six scenarios")
    ids = set()
    sections = []
    for case in cases:
        case = validate_case(case)
        if case["id"] in ids:
            raise ValueError("Duplicate evidence case identifier")
        ids.add(case["id"])

        def e(value):
            return html.escape(str(value), quote=True)

        findings = "".join(f"<li>{e(line)}</li>" for line in case["findings"])
        sections.append(f"""<article class="case"
 data-scenario="{e(case["scenario"])}" id="{e(case["id"])}">
  <div class="case-top">
  <span class="kicker">{e(case["scenario"].replace("_", " "))}</span>
  <span class="status">{e(case["status"])}</span></div>
  <h3>{e(case["title"])}</h3><p class="summary">{e(case["summary"])}</p>
  <dl><div><dt>Environment</dt><dd>{e(case["environment"])}</dd></div>
  <div><dt>Recorded UTC</dt><dd>{e(case["observed_utc"])}</dd></div>
  <div><dt>Source revision</dt><dd><code>{e(case["source_commit"])}</code></dd></div>
  <div><dt>Tested source tree</dt><dd><code>{e(case["source_tree_sha256"])}</code>
  ({"uncommitted changes included" if case["source_dirty"] else "clean checkout"})</dd></div>
  <div><dt>Evidence SHA-256</dt><dd><code>{e(case["source_evidence_sha256"])}</code></dd></div></dl>
  <details><summary>Observations and limitations</summary><h4>Observations</h4><ul>{findings}</ul>
  <h4>Limitations</h4><p>{e(case["limitations"])}</p></details>
</article>""")
    main = (
        "\n".join(sections)
        if sections
        else (
            '<p class="empty">No curated evidence has been approved for publication. '
            "This is not a successful experiment report.</p>"
        )
    )
    template = Path(__file__).with_name("templates") / "replay.html"
    local = (
        '<section id="local-results"><h2>Local reliability evidence</h2>'
        '<p>The cases document bounded local experiments. The repository evidence page '
        'contains the separate local Kubernetes scaling benchmark and methodology.</p>'
        f"{main}</section>"
    )
    content = local
    if deployment is not None:
        links = "".join(f'<li><a href="{url}">{label}</a></li>' for label, url in DOC_LINKS.items())
        reproduce = (
            '<section id="reproduce"><h2>Reproduce the checks</h2>'
            f"<ul>{links}</ul></section>"
        )
        content = render_deployment(deployment) + local + reproduce
    return template.read_text(encoding="utf-8").replace("__OPSPROOF_CASES__", content, 1)


def build_site(curated_input: Path, site_dir: Path) -> None:
    public = curated_input.parent
    cases = json.loads(curated_input.read_text(encoding="utf-8"))
    deployment = json.loads((public / "aws-deployment.json").read_text(encoding="utf-8"))
    rendered = build(cases, require_all=True, deployment=deployment)
    images = {name: read_screenshot(public / name) for name in sorted(IMAGE_PATHS)}
    site_dir.mkdir(parents=True, exist_ok=True)
    if any(site_dir.iterdir()):
        raise ValueError("Site output directory must be empty")
    (site_dir / SCREENSHOT_DIR).mkdir(parents=True)
    for name, image in images.items():
        (site_dir / name).write_bytes(image)
    (site_dir / "index.html").write_bytes(rendered.encode("utf-8"))
    (site_dir / "robots.txt").write_bytes(ROBOTS)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--curated-input", type=Path, required=True)
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument("--output", type=Path)
    output.add_argument("--site-dir", type=Path)
    parser.add_argument("--review", choices=["I_REVIEWED_PUBLIC_EVIDENCE"], required=True)
    args = parser.parse_args()
    if args.site_dir is not None:
        build_site(args.curated_input, args.site_dir)
        print("Static evidence site rendered. Run the artifact verifier before publication.")
        return 0
    if args.output.suffix.lower() != ".html":
        parser.error("Output must be an HTML file")
    data = json.loads(args.curated_input.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        parser.error("Curated input must be a list")
    rendered = build(data, require_all=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8")
    digest = hashlib.sha256(rendered.encode()).hexdigest()
    print(
        f"Offline replay created ({len(data)} cases), SHA256={digest}. "
        "Manual review still required."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
