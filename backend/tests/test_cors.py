import importlib
import os
import sys
import unittest
from unittest.mock import patch


APP_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app"))
sys.path.insert(0, APP_DIR)


def load_cors_options(environment: str, configured_origins: str) -> dict:
    with patch.dict(
        os.environ,
        {
            "ENVIRONMENT": environment,
            "ALLOWED_ORIGINS": configured_origins,
            "DATABASE_URL": "sqlite:///:memory:",
            "SESSION_SECRET": "test-session-secret",
        },
    ):
        app_module = importlib.import_module("main")
        app_module = importlib.reload(app_module)
        cors = next(
            middleware
            for middleware in app_module.app.user_middleware
            if middleware.cls.__name__ == "CORSMiddleware"
        )
        return cors.kwargs


class CorsConfigurationTests(unittest.TestCase):
    def test_production_uses_only_configured_origins(self):
        options = load_cors_options(
            "production", "https://portal.example.com,https://admin.example.com"
        )

        self.assertEqual(
            options["allow_origins"],
            ["https://portal.example.com", "https://admin.example.com"],
        )
        self.assertNotIn("allow_origin_regex", options)

    def test_local_origins_are_added_only_in_local_environment(self):
        options = load_cors_options("local", "")

        self.assertEqual(
            options["allow_origins"],
            [
                "http://localhost:3000",
                "http://127.0.0.1:3000",
                "http://localhost:5173",
                "http://127.0.0.1:5173",
            ],
        )

    def test_cors_methods_and_headers_are_limited_to_app_usage(self):
        options = load_cors_options("production", "https://portal.example.com")

        self.assertEqual(
            options["allow_methods"], ["GET", "POST", "PUT", "PATCH", "DELETE"]
        )
        self.assertEqual(options["allow_headers"], ["Content-Type"])


if __name__ == "__main__":
    unittest.main()
