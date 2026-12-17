"""Data integrity and pipeline verification tests for the Olist EDA project."""

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.olist_eda import DATASET_FILES, default_data_dir, run_eda


class TestOlistEDAPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data_dir = default_data_dir()
        cls.results = run_eda(cls.data_dir, save_plots=False)

    def test_all_csv_files_exist(self) -> None:
        for filename in DATASET_FILES.values():
            self.assertTrue(
                (self.data_dir / filename).exists(),
                f"Expected dataset file missing: {filename}",
            )

    def test_table_row_counts(self) -> None:
        quality = self.results["quality"]
        expected_rows = {
            "orders": 99441,
            "items": 112650,
            "payments": 103886,
            "reviews": 99224,
            "products": 32951,
            "customers": 99441,
            "sellers": 3095,
            "geolocation": 1000163,
            "translation": 71,
        }
        for table, rows in expected_rows.items():
            self.assertEqual(int(quality.loc[table, "rows"]), rows)

    def test_cleaning_and_aggregation_invariants(self) -> None:
        self.assertEqual(self.results["reviews_removed"], 551)
        self.assertEqual(self.results["zip_prefixes"], 19010)
        self.assertEqual(self.results["total_orders"], 99441)
        self.assertEqual(self.results["delivered_orders"], 96478)
        self.assertEqual(self.results["unique_delivered_customers"], 93358)
        self.assertAlmostEqual(
            self.results["delivered_product_revenue_brl"], 13221498.11, places=2
        )
        self.assertAlmostEqual(self.results["repeat_customer_rate"], 0.03, places=3)
        self.assertAlmostEqual(self.results["late_order_rate"], 0.067, places=2)


if __name__ == "__main__":
    unittest.main()
