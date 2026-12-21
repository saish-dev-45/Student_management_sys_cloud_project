import os
import subprocess
import sys
import unittest


APP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app"))


def run_app_check(code: str, settings: dict[str, str]) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    for key in (
        "ENVIRONMENT",
        "DATABASE_URL",
        "SESSION_SECRET",
        "ADMIN_USERNAME",
        "ADMIN_PASSWORD",
        "ADMIN_EMAIL",
    ):
        env.pop(key, None)
    env.update(settings)
    env["PYTHON_DOTENV_DISABLED"] = "1"
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=APP_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


class RuntimeConfigurationTests(unittest.TestCase):
    def test_production_requires_database_url(self):
        result = run_app_check(
            "import main",
            {
                "ENVIRONMENT": "production",
                "DATABASE_URL": "",
                "SESSION_SECRET": "test-session-secret",
            },
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DATABASE_URL must be set", result.stderr)

    def test_production_requires_session_secret(self):
        result = run_app_check(
            "import main",
            {
                "ENVIRONMENT": "production",
                "DATABASE_URL": "sqlite:///:memory:",
                "SESSION_SECRET": "",
            },
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SESSION_SECRET must be set", result.stderr)

    def test_production_disables_public_admin_seed_endpoint(self):
        result = run_app_check(
            "import main; "
            "assert '/admin/seed-default' not in main.app.openapi()['paths']; "
            "main.seed_initial_admin()",
            {
                "ENVIRONMENT": "production",
                "DATABASE_URL": "sqlite:///:memory:",
                "SESSION_SECRET": "test-session-secret",
                "ADMIN_USERNAME": "",
                "ADMIN_PASSWORD": "",
                "ADMIN_EMAIL": "",
            },
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Initial admin seeding skipped", result.stdout)

    def test_local_docker_mode_keeps_development_startup_available(self):
        result = run_app_check(
            "import main; "
            "assert main.is_local; "
            "assert '/admin/seed-default' in main.app.openapi()['paths']",
            {
                "ENVIRONMENT": "docker",
                "DATABASE_URL": "sqlite:///:memory:",
                "SESSION_SECRET": "test-session-secret",
            },
        )

        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
