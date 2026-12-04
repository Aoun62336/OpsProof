import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.cloud.build_public_replay import build, build_site
from scripts.cloud.verify_public_replay import audit_site

PUBLIC = Path(__file__).resolve().parents[3] / "docs/public"


class ReplayTests(unittest.TestCase):
    def test_empty_is_explicit_not_a_fake_success(self):
        result = build([])
        self.assertIn("No curated evidence", result)
        self.assertNotIn("fetch(", result)

    def test_rejects_secrets_and_injected_html(self):
        case = {
            "id": "worker-test-001",
            "scenario": "worker_failure",
            "title": "Safe test",
            "environment": "local-k3d",
            "source_commit": "a" * 40,
            "source_tree_sha256": "c" * 64,
            "source_dirty": False,
            "status": "failed",
            "observed_utc": "2026-11-08T12:00:00Z",
            "summary": "Observed a synthetic interruption",
            "findings": ["Job state checked"],
            "limitations": "Only local validation",
            "source_evidence_sha256": "b" * 64,
        }
        for dangerous in ("password=secret", "person@example.org", "Bearer abc.def.ghi"):
            with self.subTest(dangerous=dangerous), self.assertRaises(ValueError):
                build([{**case, "summary": dangerous}])
        rendered = build([{**case, "summary": "<img src=x onerror=alert(1)>"}])
        self.assertIn("&lt;img", rendered)
        self.assertNotIn("<img src=x", rendered)

    def test_requires_exact_fields(self):
        with self.assertRaises(ValueError):
            build([{"id": "fake"}])


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.site = Path(directory.name) / "site"
        build_site(PUBLIC / "cases.json", self.site)

    def test_approved_hash_binds_site_html_and_screenshots(self):
        result = audit_site(self.site)
        self.assertEqual((result["cases"], result["images"]), (6, 7))
        self.assertEqual(audit_site(self.site, approved_sha256=result["artifact_sha256"]), result)
        index = self.site / "index.html"
        original = index.read_bytes()
        index.write_bytes(original.replace(b"Verified teardown", b"Teardown summary"))
        with self.assertRaisesRegex(ValueError, "differs from the approved"):
            audit_site(self.site, approved_sha256=result["artifact_sha256"])
        index.write_bytes(original)
        paths = sorted((self.site / "screenshots/aws").glob("*.png"))
        paths[0].write_bytes(paths[1].read_bytes())
        with self.assertRaisesRegex(ValueError, "differs from the approved"):
            audit_site(self.site, approved_sha256=result["artifact_sha256"])

    def test_rejects_unlisted_file_or_missing_artifact(self):
        extra = self.site / "unreviewed.txt"
        extra.write_text("extra", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unexpected Pages artifact entry"):
            audit_site(self.site)
        extra.unlink()
        (self.site / "screenshots/aws/eks-node-groups.png").unlink()
        with self.assertRaisesRegex(ValueError, "Missing required"):
            audit_site(self.site)

    def test_rejects_unapproved_image_and_redirect(self):
        index = self.site / "index.html"
        page = index.read_text(encoding="utf-8")
        for addition in (
            '<img src="../outside.png" alt="Unapproved">',
            '<meta http-equiv="refresh" content="1;url=https://example.com">',
        ):
            with self.subTest(addition=addition):
                index.write_text(page.replace("</body>", addition + "</body>"), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "unapproved|Unapproved"):
                    audit_site(self.site)

    def test_reviewer_workspace_exposes_only_read_only_navigation(self):
        page = (self.site / "index.html").read_text(encoding="utf-8")
        self.assertIn("Reviewer workspace", page)
        self.assertIn('href="#workloads"', page)
        self.assertIn('href="#local-results"', page)
        self.assertNotIn("Sign in", page)
        self.assertNotIn("/api/", page)
        index = self.site / "index.html"
        for markup in (
            '<form><input type="password"></form>',
            '<a href="/api/v1/auth/session">Refresh session</a>',
            '<script>fetch("/api/v1/kubernetes/recoveries")</script>',
        ):
            with self.subTest(markup=markup):
                index.write_text(page.replace("</body>", markup + "</body>"), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Forbidden|unapproved URL"):
                    audit_site(self.site)

    def test_teardown_and_caption_validation(self):
        deployment = json.loads((PUBLIC / "aws-deployment.json").read_text(encoding="utf-8"))
        cases = json.loads((PUBLIC / "cases.json").read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "every recorded identity"):
            build(cases, deployment={**deployment, "identities_absent": 1})
        deployment["screenshots"][0]["file"] = "../outside.png"
        with self.assertRaisesRegex(ValueError, "Unknown or repeated screenshot"):
            build(cases, deployment=deployment)


if __name__ == "__main__":
    unittest.main()
