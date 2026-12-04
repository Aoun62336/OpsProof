"""Fail-closed static HTML audit for manually reviewed evidence replay.

A passing audit does NOT make content safe for publication: human review remains
mandatory. Prevents obvious accidental live links and script-enabled surfaces.
"""

from __future__ import annotations

import argparse
import re
from html.parser import HTMLParser
from pathlib import Path

from scripts.cloud.build_public_replay import CASES
from scripts.cloud.public_site import (
    CSP,
    DOC_LINKS,
    IMAGE_PATHS,
    REVIEWER_SECTIONS,
    ROBOTS,
    artifact_sha256,
    read_screenshot,
)

DANGEROUS = re.compile(
    r"(?i)(?:AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|"
    r"\b(?:password|api[_-]?key|authorization|set-cookie)\s*[:=]|"
    r"\bBearer\s+[a-z0-9._-]+|(?:https?://)?(?:localhost|127\.0\.0\.1)(?::\d+)?|"
    r"https?://(?:10\.|192\.168\.|172\.(?:1[6-9]|2\d|3[01])\.)|"
    r"<%|\$\{\{|\{\{\s*secrets\.)"
)
FORBIDDEN = {
    "script",
    "iframe",
    "form",
    "input",
    "button",
    "object",
    "embed",
    "audio",
    "video",
    "canvas",
    "svg",
    "base",
    "link",
}
URL_ATTRIBUTES = {"src", "href", "action", "formaction", "srcdoc", "srcset", "poster", "ping"}
SECTION_LINKS = {f"#{section}" for section, _ in REVIEWER_SECTIONS}


class AuditParser(HTMLParser):
    def __init__(self, *, site: bool):
        super().__init__(convert_charrefs=True)
        self.articles = 0
        self.scenarios: list[str | None] = []
        self.ids: list[str | None] = []
        self.errors: list[str] = []
        self.csp: list[str] = []
        self.site = site
        self.images: list[str] = []
        self.links: set[str] = set()
        self.element_ids: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        a = dict(attrs)
        if len(a) != len(attrs):
            self.errors.append(f"Duplicate attribute on <{tag}>")
        if tag == "article":
            self.articles += 1
            self.scenarios.append(a.get("data-scenario"))
            self.ids.append(a.get("id"))
        if tag in FORBIDDEN:
            self.errors.append(f"Forbidden element <{tag}>")
        if a.get("id"):
            self.element_ids.append(a["id"])
        if (
            self.site
            and tag == "a"
            and a.get("href") in (SECTION_LINKS | IMAGE_PATHS | set(DOC_LINKS.values()))
        ):
            self.links.add(a.pop("href"))
        if self.site and tag == "img" and a.get("src") in IMAGE_PATHS and a.get("alt"):
            self.images.append(a.pop("src"))
        if any(key.startswith("on") or key in URL_ATTRIBUTES for key in a):
            self.errors.append(f"Executable or unapproved URL attribute on <{tag}>")
        if tag == "meta" and "http-equiv" in a:
            if (a["http-equiv"] or "").lower() == "content-security-policy":
                self.csp.append(a.get("content") or "")
            else:
                self.errors.append("Unapproved HTTP metadata")


def audit(html: str, *, require_six: bool = True, site: bool = False) -> dict:
    if len(html.encode("utf-8")) > 3_000_000:
        raise ValueError("Public HTML exceeds 3MB limit")
    if DANGEROUS.search(html):
        raise ValueError("Potential secret, template token or private endpoint")
    parser = AuditParser(site=site)
    parser.feed(html)
    parser.close()
    if parser.errors:
        raise ValueError("; ".join(parser.errors))
    if len(parser.csp) != 1 or "default-src 'none'" not in parser.csp[0]:
        raise ValueError("Missing restrictive inline CSP")
    if site:
        if parser.csp != [CSP]:
            raise ValueError("Unexpected site CSP")
        if len(parser.images) != len(IMAGE_PATHS) or set(parser.images) != IMAGE_PATHS:
            raise ValueError("Expected every approved screenshot exactly once")
        if parser.links != SECTION_LINKS | IMAGE_PATHS | set(DOC_LINKS.values()):
            raise ValueError("Missing reviewed source or navigation link")
        ids = set(parser.element_ids)
        if len(ids) != len(parser.element_ids) or not {url[1:] for url in SECTION_LINKS} <= ids:
            raise ValueError("Duplicate or missing navigation destination")
    if require_six and (
        parser.articles != len(CASES)
        or set(parser.scenarios) != CASES
        or None in parser.ids
        or len(set(parser.ids)) != len(CASES)
    ):
        raise ValueError("Exactly one uniquely identified curated record per scenario required")
    return {"status": "STATIC_REVIEW_PASSED_HUMAN_APPROVAL_REQUIRED", "cases": parser.articles}


def audit_site(root: Path, *, approved_sha256: str | None = None) -> dict:
    approved_files = IMAGE_PATHS | {"index.html", "robots.txt"}
    actual = {}
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            raise ValueError(f"Links are prohibited in the public artifact: {name}")
        if path.is_dir() and name in {"screenshots", "screenshots/aws"}:
            continue
        if name not in approved_files or not path.is_file():
            raise ValueError(f"Unexpected Pages artifact entry: {name}")
        actual[name] = path
    if set(actual) != approved_files:
        raise ValueError("Missing required public artifact files")
    index = actual["index.html"]
    if index.stat().st_size > 3_000_000:
        raise ValueError("Public HTML exceeds 3MB limit")
    files = {name: read_screenshot(actual[name]) for name in IMAGE_PATHS}
    files["index.html"] = index.read_bytes()
    robots = actual["robots.txt"]
    if robots.stat().st_size != len(ROBOTS) or robots.read_bytes() != ROBOTS:
        raise ValueError("Unexpected robots.txt")
    files["robots.txt"] = ROBOTS
    result = audit(files["index.html"].decode("utf-8"), site=True)
    digest = artifact_sha256(files)
    if approved_sha256 is not None and digest != approved_sha256:
        raise ValueError("Generated Pages artifact differs from the approved SHA-256")
    return {**result, "images": len(IMAGE_PATHS), "artifact_sha256": digest}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    target = p.add_mutually_exclusive_group(required=True)
    target.add_argument("--html", type=Path)
    target.add_argument("--site-dir", type=Path)
    p.add_argument("--approved-sha256")
    p.add_argument(
        "--allow-empty",
        action="store_true",
        help="Dry-run only: do not treat an empty site as release-ready",
    )
    a = p.parse_args()
    if a.site_dir is not None:
        if a.allow_empty:
            p.error("--allow-empty applies only to the standalone replay")
        print(audit_site(a.site_dir, approved_sha256=a.approved_sha256))
        return 0
    if a.approved_sha256 is not None:
        p.error("--approved-sha256 requires --site-dir")
    html = a.html.read_text(encoding="utf-8")
    print(audit(html, require_six=not a.allow_empty))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
