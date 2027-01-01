import unittest

import workflow_pins
import yaml


class CodeQLWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        path = workflow_pins.WORKFLOW_DIRECTORY / "codeql.yml"
        self.workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.job = self.workflow["jobs"]["analyze"]

    def test_every_pull_request_to_main_gets_both_required_checks(self):
        self.assertEqual(
            self.workflow["on"],
            {
                "pull_request": {"branches": ["main"]},
                "push": {"branches": ["main"]},
                "schedule": [{"cron": "22 6 * * 5"}],
            },
        )
        self.assertEqual(self.job["name"], "Analyze (${{ matrix.language }})")
        self.assertEqual(self.job["strategy"]["matrix"], {"language": ["actions", "python"]})
        self.assertIs(self.job["strategy"]["fail-fast"], False)
        for scope in [self.job, *self.job["steps"]]:
            with self.subTest(scope=scope["name"]):
                self.assertNotIn("if", scope)
                self.assertIs(scope.get("continue-on-error", False), False)

    def test_scans_use_pinned_actions_without_a_project_build(self):
        self.assertEqual(self.workflow["permissions"], {"contents": "read", "security-events": "write"})
        self.assertNotIn("permissions", self.job)
        checkout, init, analyze = self.job["steps"]
        workflow_pins.assert_pinned(checkout["uses"], "actions/checkout")
        self.assertEqual(checkout["with"], {"persist-credentials": False})
        self.assertEqual(
            workflow_pins.assert_pinned(init["uses"], "github/codeql-action/init"),
            workflow_pins.assert_pinned(analyze["uses"], "github/codeql-action/analyze"),
        )
        self.assertEqual(init["with"], {"languages": "${{ matrix.language }}", "build-mode": "none"})
        self.assertEqual(analyze["with"], {"category": "/language:${{ matrix.language }}"})
