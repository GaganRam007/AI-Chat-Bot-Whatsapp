import os

os.environ["APP_ENV"] = "test"

import unittest


PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
from backend.app.main import app  # noqa: E402


class MainAppTests(unittest.TestCase):
    def test_dashboard_directory_exists(self):
        project_root = os.path.dirname(os.path.abspath(__file__))
        dashboard_dir = os.path.join(project_root, "dashboard")
        self.assertTrue(os.path.exists(dashboard_dir))

    def test_dashboard_static_files_are_mounted(self):
        routes_str = str([str(r) for r in app.routes])
        self.assertIn("dashboard", routes_str)

    def test_health_endpoint(self):
        from fastapi.testclient import TestClient
        client = TestClient(app)
        resp = client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("status", resp.json())


if __name__ == "__main__":
    unittest.main()