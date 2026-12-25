import unittest

import pandas as pd

from src.etl_pipeline import (
    validate_structure,
    validate_numeric_column,
    add_product_attributes,
    PRODUCT_REQUIRED_COLUMNS,
)

class TestDataQuality(unittest.TestCase):

    def setUp(self):
        self.product_master = pd.DataFrame({
            "product_id": ["P001", "P002"],
            "product_name": ["Product A", "Product B"],
            "pack_size": [3, 6],
        })

    def test_valid_product_master(self):
        checks = validate_structure(
            "Product Master",
            self.product_master,
            PRODUCT_REQUIRED_COLUMNS,
            ["product_id"]
        )

        self.assertEqual(len(checks), 4)

        self.assertTrue(
            all(check["status"] == "PASS" for check in checks)
        )

    def test_duplicate_product_key(self):
        duplicated = pd.concat(
            [self.product_master, self.product_master.iloc[[0]]],
            ignore_index=True
        )

        checks = validate_structure(
            "Product Master",
            duplicated,
            PRODUCT_REQUIRED_COLUMNS,
            ["product_id"]
        )

        statuses = {
            check["check"]: check["status"]
            for check in checks
        }

        self.assertEqual(statuses["Duplicate keys"], "FAIL")

    def test_missing_value(self):
        self.product_master.loc[0, "product_name"] = None

        checks = validate_structure(
            "Product Master",
            self.product_master,
            PRODUCT_REQUIRED_COLUMNS,
            ["product_id"]
        )

        statuses = {
            check["check"]: check["status"]
            for check in checks
        }

        self.assertEqual(statuses["Missing values"], "FAIL")

    def test_negative_pack_size(self):
        self.product_master.loc[0, "pack_size"] = -3

        results = []

        validate_numeric_column(
            results,
            "Product Master",
            self.product_master,
            "pack_size",
            whole_number=True
        )

        self.assertEqual(results[0]["status"], "FAIL")

    def test_merge_rejects_duplicate_master(self):
        duplicated_master = pd.concat(
            [self.product_master, self.product_master.iloc[[0]]],
            ignore_index=True
        )

        sales = pd.DataFrame({
            "product_id": ["P001"],
            "actual_packs": [100],
        })

        with self.assertRaises(pd.errors.MergeError):
            add_product_attributes(sales, duplicated_master)
