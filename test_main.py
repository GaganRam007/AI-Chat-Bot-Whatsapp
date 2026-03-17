import os
import unittest


PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
from backend.app.main import app, frontend_dir  # noqa: E402


class MainAppTests(unittest.TestCase):
    def test_dashboard_directory_points_to_repo_dashboard(self):
        expected_dashboard_dir = os.path.join(PROJECT_ROOT, "dashboard")

        self.assertEqual(frontend_dir, expected_dashboard_dir)
        self.assertTrue(os.path.exists(frontend_dir))

    def test_dashboard_static_files_are_mounted(self):
        self.assertIn("dashboard", {route.name for route in app.routes})


if __name__ == "__main__":
    unittest.main()
