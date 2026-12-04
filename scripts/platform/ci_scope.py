"""Select PR validation jobs and reuse successful checks for identical inputs."""

import hashlib
import json
import os
import subprocess
from fnmatch import fnmatchcase
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CONTROL = ("apps/control-plane/**",)
DEMO = ("apps/demo-workload/**",)
CONTROL_TOOLS = ("scripts/reliability/data_access.py", "scripts/reliability/qualify.py")
CONTROL_ENV = ("apps/control-plane/pyproject.toml", "apps/control-plane/uv.lock")
COMPOSE = ("compose.yaml", "compose.control.yaml", "compose.target-integration.yaml")
KUBERNETES = ("infra/helm/**", "infra/k8s/**")
TELEMETRY = (
    "observability/**",
    "compose.observability.yaml",
    "compose.*.telemetry.yaml",
    "scripts/compose/prepare_observability.py",
    "scripts/platform/*observability*.py",
    "scripts/platform/*telemetry*.py",
    "scripts/platform/tests/test_observability*.py",
    "scripts/platform/tests/test_telemetry_security.py",
)
DATABASE = (
    *CONTROL_ENV,
    "apps/control-plane/alembic*",
    "apps/control-plane/alembic/**",
    "apps/control-plane/src/opsproof_control/**",
    "apps/control-plane/tests/**",
    "scripts/reliability/validate_postgres.py",
    "scripts/reliability/data_access.py",
    "conftest.py",
)
SCOPES = {
    "control": (
        "Control plane",
        "control-plane",
        (*CONTROL, *CONTROL_TOOLS, "conftest.py", "compose.control.recovery.yaml"),
    ),
    "demo": ("Job workload", "demo-workload", (*DEMO, "conftest.py")),
    "integration": (
        "Compose integration",
        "control-plane",
        (
            *COMPOSE,
            "scripts/compose/verify_demo.py",
            "scripts/compose/verify_control.py",
            "scripts/compose/verify_authentication.py",
            "scripts/compose/verify_first_fault.sh",
            "apps/control-plane/Dockerfile",
            "apps/control-plane/.dockerignore",
            "apps/control-plane/src/**",
            "apps/control-plane/alembic*",
            "apps/control-plane/alembic/**",
            *CONTROL_ENV,
            "apps/demo-workload/Dockerfile",
            "apps/demo-workload/.dockerignore",
            "apps/demo-workload/src/**",
            "apps/demo-workload/alembic*",
            "apps/demo-workload/alembic/**",
            "apps/demo-workload/pyproject.toml",
            "apps/demo-workload/uv.lock",
        ),
    ),
    "web": ("Web", "web", ("apps/web/**",)),
    "platform": (
        "Platform contracts",
        "platform",
        (
            *KUBERNETES,
            *CONTROL_ENV,
            "scripts/platform/**",
            "scripts/security_tools.py",
            "scripts/paths.py",
            "scripts/compose/prepare_observability.py",
            "infra/k3d/**",
            "observability/images.lock.json",
            "compose*.yaml",
            "conftest.py",
            "apps/control-plane/src/opsproof_control/kubernetes_operations.py",
        ),
    ),
    "charts": (
        "Cloud charts",
        "cloud",
        (
            *KUBERNETES,
            *TELEMETRY,
            "scripts/cloud/install_controllers.py",
            "scripts/cloud/validate_*.py",
            "scripts/platform/validate_charts.py",
            "scripts/platform/install_ci_helm.sh",
            "scripts/security_tools.py",
            "scripts/paths.py",
        ),
    ),
    "database": ("Database contracts", "cloud", DATABASE),
    "reliability": (
        "Reliability contracts",
        "reliability",
        (
            *CONTROL_ENV,
            *KUBERNETES,
            "infra/terraform/platform/**",
            "scripts/**",
            "benchmarks/**",
            ".github/workflows/**",
            "docs/cloud/cost-input.example.json",
            "docs/public/**",
            "observability/**",
            "compose*.yaml",
            "conftest.py",
            "apps/control-plane/src/**",
            "apps/demo-workload/src/**",
            "apps/web/src/app/App.tsx",
            "apps/edge-proof/**",
        ),
    ),
    "telemetry": (
        "Telemetry",
        "observability",
        (
            *TELEMETRY,
            *COMPOSE,
            *CONTROL_ENV,
            "infra/helm/opsproof-services/templates/workloads.yaml",
            "scripts/platform/preflight.py",
            "scripts/security_tools.py",
            "scripts/paths.py",
            "apps/demo-workload/Dockerfile",
            "apps/demo-workload/.dockerignore",
            "conftest.py",
        ),
    ),
    "security": (
        "Dependency and infrastructure security",
        "security",
        (
            "infra/**",
            "observability/**",
            "compose*.yaml",
            "**/Dockerfile",
            "**/.dockerignore",
            "**/uv.lock",
            "**/pyproject.toml",
            "**/package.json",
            "**/package-lock.json",
            ".trivy*",
            ".gitleaks*",
            "scripts/security_tools.py",
        ),
    ),
    **{
        f"terraform_{root.replace('-', '_')}": (
            f"Terraform {root}",
            "cloud",
            (f"infra/terraform/{root}/**",),
        )
        for root in ("state-bootstrap", "platform", "public-edge")
    },
}
ROUTING_FILES = (
    ".github/workflows/ci.yml",
    "scripts/platform/ci_scope.py",
    "scripts/platform/tests/test_ci_scope.py",
)


def inputs_for(scope, path):
    _, workflow, patterns = SCOPES[scope]
    return path in (*ROUTING_FILES, f".github/workflows/{workflow}.yml") or (
        not path.endswith(".md")
        and any(fnmatchcase(path, pattern) for pattern in patterns)
    )


def plan(changed, tree, namespace):
    planned = {}
    for scope, (title, _, _) in SCOPES.items():
        affected = any(inputs_for(scope, path) for path in changed)
        identity = hashlib.sha256(f"{namespace}/{scope}\0".encode())
        if affected:
            for record, path in tree:
                if inputs_for(scope, path):
                    identity.update(record + b"\0")
        planned[scope] = {
            "run": affected,
            "label": f"{title} [{identity.hexdigest()[:24]}]",
        }
    return planned


def reuse(planned, runs, jobs_for_run, repository_id, current_run, same_workflow):
    """Only reuse a completed job for the same PR, scope and checked-out inputs."""
    wanted = {entry["label"]: scope for scope, entry in planned.items() if entry["run"]}
    for run in runs:
        if not wanted:
            break
        if (
            run["id"] == current_run
            or (run.get("head_repository") or {}).get("id") != repository_id
        ):
            continue
        successes = {}
        for job in jobs_for_run(run["id"]):
            caller, separator, child = job["name"].partition(" / ")
            if separator and caller in wanted and job["conclusion"] == "success":
                successes.setdefault(caller, set()).add(child)
        for caller, checked in successes.items():
            scope = wanted[caller]
            # Telemetry requires both the configuration and the runtime/security jobs.
            expected = 2 if scope == "telemetry" else 1
            if len(checked) == expected and same_workflow(
                run["head_sha"], SCOPES[scope][1]
            ):
                planned[wanted.pop(caller)]["run"] = False
                print(f"Reused {caller} from run {run['id']}")


def git_output(*args):
    return subprocess.check_output(["git", *args])


def main():
    event = json.loads(
        Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")
    )
    pr = event["pull_request"]
    # The PR merge commit covers the actual checked-out result, including deletions.
    changed = git_output("diff", "--no-renames", "--name-only", "-z", "HEAD^1", "HEAD")
    records = git_output("ls-tree", "-r", "-z", "HEAD").split(b"\0")
    tree = [(row, row.split(b"\t", 1)[1].decode()) for row in records if row]
    planned = plan(changed.decode().split("\0")[:-1], tree, event["number"])

    def api(path):
        request = Request(
            f"{os.environ['GITHUB_API_URL']}/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
            headers={
                "Authorization": "Bearer " + os.environ["GH_TOKEN"],
                "Accept": "application/vnd.github+json",
            },
        )
        with urlopen(request, timeout=8) as response:
            return json.load(response)

    def same_workflow(sha, workflow):
        return (
            subprocess.run(
                [
                    "git",
                    "diff",
                    "--quiet",
                    sha,
                    "HEAD",
                    "--",
                    *ROUTING_FILES,
                    f".github/workflows/{workflow}.yml",
                ],
                capture_output=True,
                check=False,
            ).returncode
            == 0
        )

    if event["action"] == "synchronize" and any(
        entry["run"] for entry in planned.values()
    ):
        query = urlencode(
            {
                "branch": pr["head"]["ref"],
                "event": "pull_request",
                "status": "completed",
                "per_page": 10,
            }
        )
        try:
            reuse(
                planned,
                api(f"actions/workflows/ci.yml/runs?{query}")["workflow_runs"],
                lambda run: api(f"actions/runs/{run}/jobs?per_page=100")["jobs"],
                pr["head"]["repo"]["id"],
                int(os.environ["GITHUB_RUN_ID"]),
                same_workflow,
            )
        except (OSError, ValueError, KeyError) as error:
            print(
                f"Previous checks unavailable ({type(error).__name__}); run unverified suites."
            )

    print(
        "Selected suites:",
        ", ".join(key for key, entry in planned.items() if entry["run"]) or "none",
    )
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        print(f"suites={json.dumps(planned, separators=(',', ':'))}", file=output)


if __name__ == "__main__":
    main()
