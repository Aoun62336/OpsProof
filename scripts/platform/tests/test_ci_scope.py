import unittest

from scripts.platform.ci_scope import plan, reuse


def selected(*changes):
    return {scope for scope, entry in plan(changes, [], 28).items() if entry["run"]}


class ScopeTests(unittest.TestCase):
    def test_document_only_change(self):
        self.assertEqual(selected("README.md", "apps/control-plane/README.md"), set())

    def test_web_change(self):
        self.assertEqual(selected("apps/web/src/pages/ReportsPage.tsx"), {"web"})

    def test_terraform_roots_are_independent(self):
        self.assertEqual(
            selected("infra/terraform/public-edge/main.tf"),
            {"terraform_public_edge", "security"},
        )

    def test_monitoring_routes_to_its_contracts(self):
        scopes = selected("observability/alerts.yml")
        self.assertTrue({"telemetry", "charts", "reliability", "security"} <= scopes)
        self.assertFalse({"integration", "database", "demo", "web"} & scopes)

    def test_workload_source_changes_skip_synthetic_telemetry(self):
        scopes = selected("apps/demo-workload/src/opsproof_demo/worker.py")
        self.assertEqual(scopes, {"demo", "integration", "reliability"})

    def test_joint_compose_check_is_selected(self):
        scopes = selected("compose.target-integration.yaml")
        self.assertIn("integration", scopes)
        self.assertNotIn("database", scopes)

    def test_input_signature_changes_with_dependency_not_docs(self):
        changed = ["apps/web/src/pages/ReportsPage.tsx"]
        content = [(b"source-a", changed[0])]
        baseline = plan(changed, content, 28)["web"]
        self.assertEqual(
            plan(changed, [*content, (b"docs-b", "README.md")], 28)["web"], baseline
        )
        self.assertNotEqual(
            plan(changed, [*content, (b"lock-b", "apps/web/package-lock.json")], 28)[
                "web"
            ],
            baseline,
        )
        self.assertNotEqual(plan(changed, content, 29)["web"], baseline)

    def test_only_a_matching_success_can_be_reused(self):
        planned = plan(["apps/web/src/pages/ReportsPage.tsx"], [], 28)
        name = planned["web"]["label"] + " / TypeScript, Lint, Tests and Build"
        run = {"id": 1, "head_sha": "previous", "head_repository": {"id": 12}}

        def jobs(conclusion):
            return lambda _: [{"name": name, "conclusion": conclusion}]

        for conclusion in ("skipped", "failure", "cancelled"):
            reuse(planned, [run], jobs(conclusion), 12, 2, lambda *_: True)
            self.assertTrue(planned["web"]["run"])
        reuse(planned, [run], jobs("success"), 13, 2, lambda *_: True)
        self.assertTrue(planned["web"]["run"])
        reuse(planned, [run], jobs("success"), 12, 2, lambda *_: False)
        self.assertTrue(planned["web"]["run"])
        reuse(planned, [run], jobs("success"), 12, 2, lambda *_: True)
        self.assertFalse(planned["web"]["run"])

    def test_telemetry_requires_both_jobs_to_pass(self):
        planned = plan(["observability/alerts.yml"], [], 28)
        name = planned["telemetry"]["label"] + " / "
        run = {"id": 1, "head_sha": "previous", "head_repository": {"id": 12}}
        jobs = [
            {"name": name + "configuration", "conclusion": "success"},
            {"name": name + "runtime", "conclusion": "failure"},
        ]
        reuse(planned, [run], lambda _: jobs, 12, 2, lambda *_: True)
        self.assertTrue(planned["telemetry"]["run"])
        jobs[1]["conclusion"] = "success"
        reuse(planned, [run], lambda _: jobs, 12, 2, lambda *_: True)
        self.assertFalse(planned["telemetry"]["run"])
