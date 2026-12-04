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
    REVIEWER_SECTIONS,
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
ENVIRONMENT_LABELS = {
    "local-compose": "Local Docker Compose",
    "local-k3d": "Local Kubernetes",
    "temporary-eks": "AWS EKS",
}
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
    environment = obj["environment"]
    if not isinstance(environment, str) or environment not in ENVIRONMENT_LABELS:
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


def render_deployment(record: dict, trial_count: int) -> tuple[str, str, str]:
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
    captions = {}
    for capture in captures:
        if not isinstance(capture, dict) or set(capture) != {"file", "title", "caption"}:
            raise ValueError("Expected only a public screenshot filename, title, and caption")
        filename = capture["file"]
        if filename not in SCREENSHOTS or filename in seen:
            raise ValueError("Unknown or repeated screenshot")
        seen.add(filename)
        title = html.escape(text(capture["title"], 90))
        caption = html.escape(text(capture["caption"], 300))
        captions[filename] = (title, caption)
        image = f"{SCREENSHOT_DIR}/{filename}"
        figures.append(
            f'<figure><a href="{image}"><img loading="lazy" src="{image}" alt="{title}"></a>'
            f"<figcaption><strong>{title}</strong><p>{caption}</p></figcaption></figure>"
        )

    overview = f"""
<section id="system" class="view" tabindex="-1">
  <header class="view-heading">
    <h2>Overview</h2>
    <p>Review job processing, controlled recovery, and the verified AWS EKS deployment.</p>
  </header>
  <dl class="metrics">
    <div><dt>Reliability trials</dt><dd>{trial_count}</dd><dd>Reviewed local results</dd></div>
    <div><dt>Deployment screenshots</dt><dd>{len(figures)}</dd><dd>Recorded on AWS EKS</dd></div>
    <div><dt>Resources verified absent</dt><dd>{absent}<small> / {checked}</small></dd>
    <dd>Post-teardown inventory</dd></div>
  </dl>
  <div class="panel">
    <h3>How jobs are processed</h3>
    <ol class="job-flow">
      <li><strong>Job API</strong><span>Accepts job requests.</span></li>
      <li><strong>PostgreSQL</strong><span>Records jobs with a durable outbox.</span></li>
      <li><strong>Redis Streams</strong><span>Queues work published by the dispatcher.</span></li>
      <li><strong>Job worker</strong><span>Processes jobs and records outcomes.</span></li>
    </ol>
    <p><a href="{DOC_LINKS["System architecture"]}">Read the system architecture</a></p>
  </div>
</section>"""
    workload_cards = []
    for filename in (
        "worker-readiness.png",
        "queue-burst-verification.png",
        "read-only-runbooks.png",
    ):
        title, caption = captions[filename]
        workload_cards.append(
            f'<div class="panel"><h3>{title}</h3><p>{caption}</p>'
            f'<p><a href="{SCREENSHOT_DIR}/{filename}">View capture</a></p></div>'
        )
    workloads = f"""
<section id="workloads" class="view" tabindex="-1">
  <header class="view-heading">
    <h2>Workloads</h2>
    <p>Recorded worker observations and job results from the AWS EKS deployment.</p>
  </header>
  <div class="panel-grid">{"".join(workload_cards)}</div>
</section>"""
    deployment = f"""
<section id="aws-deployment" class="view" tabindex="-1">
  <header class="view-heading">
    <h2>AWS EKS deployment verification</h2>
    <p>On December 2, 2026, OpsProof ran on EKS in Mumbai with two managed node groups and a
    Single-AZ RDS PostgreSQL database for the control plane.</p>
  </header>
  <div class="gallery">{"".join(figures)}</div>
  <div class="panel teardown">
    <h3>Verified teardown</h3>
    <p>At {audited}, the audit verified that all
    <strong>{checked} recorded deployment resource identities were absent</strong>.
    It reported <strong>{checked - absent} outstanding</strong> within that inventory.</p>
  </div>
</section>"""
    return overview, workloads, deployment


def build(cases: list[dict], *, require_all: bool = False, deployment: dict | None = None) -> str:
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
  <header class="case-top">
    <h3>{e(case["title"])}</h3>
    <span class="status status--{e(case["status"])}">{e(case["status"].capitalize())}</span>
  </header>
  <p>{e(case["summary"])}</p>
  <p class="case-context">{e(ENVIRONMENT_LABELS[case["environment"]])} |
    <time datetime="{e(case["observed_utc"])}">{e(case["observed_utc"][:10])}</time></p>
  <details>
    <summary>Observations, scope and provenance</summary>
    <h4>Observations</h4><ul>{findings}</ul>
    <h4>Limitations</h4><p>{e(case["limitations"])}</p>
    <dl>
      <div><dt>Recorded UTC</dt><dd>{e(case["observed_utc"])}</dd></div>
      <div><dt>Source revision</dt><dd><code>{e(case["source_commit"])}</code></dd></div>
      <div><dt>Tested source tree</dt><dd><code>{e(case["source_tree_sha256"])}</code>
      ({"uncommitted changes included" if case["source_dirty"] else "clean checkout"})</dd></div>
      <div><dt>Evidence SHA-256</dt><dd><code>{e(case["source_evidence_sha256"])}</code></dd></div>
    </dl>
  </details>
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
        '<section id="local-results" class="view" tabindex="-1">'
        '<header class="view-heading"><h2>Reliability trials</h2>'
        "<p>Each result describes a controlled local trial and its recorded source revision.</p>"
        "</header>"
        f'<div class="trial-grid">{main}</div></section>'
    )
    nav = ""
    content = local
    if deployment is not None:
        nav = (
            '<nav class="navigation" aria-label="Reviewer workspace">'
            + "".join(f'<a href="#{section}">{label}</a>' for section, label in REVIEWER_SECTIONS)
            + "</nav>"
        )
        links = "".join(
            f'<li><a href="{url}">{label}</a></li>'
            for label, url in DOC_LINKS.items()
            if label != "System architecture"
        )
        reproduce = (
            '<section id="reproduce" class="view" tabindex="-1">'
            '<header class="view-heading"><h2>Reproduce the checks</h2>'
            "<p>Setup instructions, validation procedures, and benchmark methodology.</p></header>"
            f'<div class="panel"><ul class="guide-links">{links}</ul></div></section>'
        )
        overview, workloads, deployment_evidence = render_deployment(deployment, len(sections))
        content = overview + workloads + local + deployment_evidence + reproduce
    return (
        template.read_text(encoding="utf-8")
        .replace("__OPSPROOF_NAV__", nav, 1)
        .replace("__OPSPROOF_CASES__", content, 1)
    )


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
