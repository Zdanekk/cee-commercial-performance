import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

from openpyxl import load_workbook

from src.commercial_finance import calculate_financial_metrics
from src import excel_reporting as er


class TestExcelReporting(unittest.TestCase):

    def setUp(self):

        self.report_month = pd.Timestamp("2026-11-01")

        sales = pd.DataFrame({
            "month": [
                self.report_month,
                self.report_month
            ],
            "country": ["Poland", "Hungary"],
            "product_id": ["P001", "P001"],
            "product_name": ["Product A", "Product A"],
            "customer_segment": [
                "Optical Chains",
                "Optical Chains"
            ],
            "pack_size": [30, 30],
            "actual_packs": [100, 50],
            "budget_packs": [110, 80],
            "actual_net_price_eur": [20.0, 20.0],
            "budget_net_price_eur": [20.0, 20.0],
            "unit_cost_eur": [10.0, 10.0],
        })

        self.financials = calculate_financial_metrics(sales)

        self.monthly_performance = pd.DataFrame({
            "month": [self.report_month],
            "yoy_growth_pct": [0.05]
        })

    def test_executive_summary(self):

        summary = er.build_executive_summary(
            self.financials,
            self.monthly_performance
        )

        kpis = summary.set_index("KPI")["Value"]

        self.assertAlmostEqual(
            kpis["Net Sales"], 3000
        )

        self.assertAlmostEqual(
            kpis["Budget Revenue"], 3800
        )

        self.assertAlmostEqual(
            kpis["Budget Variance"], -800
        )

        self.assertAlmostEqual(
            kpis["Gross Profit"], 1500
        )

        self.assertAlmostEqual(
            kpis["Gross Margin"], 0.5
        )

        self.assertAlmostEqual(
            kpis["Target Achievement"],
            3000 / 3800
        )

        self.assertAlmostEqual(
            kpis["YoY Growth"], 0.05
        )

    def test_performance_reconciliation(self):

        performance = er.build_performance_table(
            self.financials,
            ["country"]
        )

        self.assertEqual(len(performance), 2)

        self.assertAlmostEqual(
            performance["net_sales_eur"].sum(),
            self.financials["net_sales_eur"].sum()
        )

        self.assertAlmostEqual(
            performance["budget_variance_eur"].sum(),
            -800
        )

        self.assertEqual(
            performance.iloc[0]["country"],
            "Hungary"
        )

    def test_management_insights(self):

        summary = er.build_executive_summary(
            self.financials,
            self.monthly_performance
        )

        performance = er.build_performance_table(
            self.financials,
            ["country"]
        )

        monthly_outlook = pd.DataFrame({
            "forecast_revenue_eur": [1000, 1100, 1200],
            "budget_revenue_eur": [1200, 1200, 1300]
        })

        accuracy = pd.DataFrame({
            "country": ["Poland", "Hungary"],
            "wape_pct": [0.04, 0.10]
        })

        insights = er.build_management_insights(
            summary,
            performance,
            monthly_outlook,
            accuracy
        )

        self.assertEqual(len(insights), 4)

        self.assertIn(
            "Hungary",
            insights[1][1]
        )

        self.assertIn(
            "3,300",
            insights[2][1]
        )

        self.assertIn(
            "10.00%",
            insights[3][1]
        )

    def test_report_generation(self):

        expected_sheets = [
            "Executive Summary",
            "Country Performance",
            "Product Performance",
            "Customer Segment",
            "Sales Forecast",
            "Forecast Accuracy",
            "Data Quality"
        ]

        with TemporaryDirectory() as directory:

            report_path = (
                Path(directory) / "test_report.xlsx"
            )

            with patch.object(
                er,
                "REPORT_PATH",
                report_path
            ):

                er.main()

            self.assertTrue(report_path.exists())

            workbook = load_workbook(report_path)

            try:

                self.assertEqual(
                    workbook.sheetnames,
                    expected_sheets
                )

                summary = workbook["Executive Summary"]

                self.assertEqual(
                    len(summary._charts),
                    2
                )

                self.assertEqual(
                    workbook["Country Performance"].freeze_panes,
                    "A2"
                )

                self.assertEqual(
                    summary["B8"].number_format,
                    "0.00%"
                )

                labels = {
                    row[0].value
                    for row in summary.iter_rows(max_col=1)
                }

                self.assertIn(
                    "Management Insights",
                    labels
                )

            finally:
                workbook.close()


if __name__ == "__main__":
    unittest.main()