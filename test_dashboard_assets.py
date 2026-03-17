import os
import unittest


PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DASHBOARD_JS = os.path.join(PROJECT_ROOT, 'dashboard', 'app.js')


def read_dashboard_js():
    with open(DASHBOARD_JS, encoding='utf-8') as file:
        return file.read()


class DashboardAssetTests(unittest.TestCase):
    def test_dashboard_uses_existing_api_routes(self):
        content = read_dashboard_js()

        self.assertIn("fetch('/api/orders')", content)
        self.assertIn("fetch('/api/products')", content)
        self.assertNotIn('localhost:8000/orders', content)

    def test_dashboard_targets_current_table_ids(self):
        content = read_dashboard_js()

        self.assertIn("orders-table-body", content)
        self.assertIn("products-table-body", content)
        self.assertIn("total-orders", content)
        self.assertIn("pending-orders", content)
        self.assertIn("total-revenue", content)


if __name__ == '__main__':
    unittest.main()
