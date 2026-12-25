import unittest

import pandas as pd

from src.commercial_finance import (
    calculate_financial_metrics,
    summarize_financials,
    calculate_monthly_trend,
)


class TestCommercialFinance(unittest.TestCase):

    def setUp(self):
        self.sales = pd.DataFrame({
            "actual_packs": [90],
            "budget_packs": [100],
            "actual_net_price_eur": [24.0],
            "budget_net_price_eur": [25.0],
            "unit_cost_eur": [12.0],
            "pack_size": [3],
        })

    def test_financial_metrics(self):
        result = calculate_financial_metrics(self.sales).iloc[0]

        self.assertAlmostEqual(result["net_sales_eur"], 2160.0)
        self.assertAlmostEqual(result["budget_revenue_eur"], 2500.0)
        self.assertAlmostEqual(result["budget_variance_eur"], -340.0)
        self.assertAlmostEqual(result["cogs_eur"], 1080.0)
        self.assertAlmostEqual(result["gross_profit_eur"], 1080.0)
        self.assertEqual(result["actual_lenses"], 270)

    def test_price_volume_reconciliation(self):
        result = calculate_financial_metrics(self.sales).iloc[0]

        self.assertAlmostEqual(result["volume_effect_eur"], -250.0)
        self.assertAlmostEqual(result["price_effect_eur"], -90.0)

        self.assertAlmostEqual(
            result["volume_effect_eur"] + result["price_effect_eur"],
            result["budget_variance_eur"]
        )

    def test_weighted_gross_margin(self):
        second = self.sales.assign(
            actual_packs=10,
            actual_net_price_eur=20.0,
            unit_cost_eur=18.0
        )

        combined = pd.concat(
            [self.sales, second],
            ignore_index=True
        )

        financials = calculate_financial_metrics(combined)
        summary = summarize_financials(financials).iloc[0]

        self.assertAlmostEqual(
            summary["gross_margin_pct"],
            1100.0 / 2360.0
        )

    def test_zero_denominator(self):
        zero_sales = self.sales.assign(
            actual_packs=0,
            budget_packs=0
        )

        financials = calculate_financial_metrics(zero_sales)
        summary = summarize_financials(financials).iloc[0]

        self.assertTrue(pd.isna(summary["gross_margin_pct"]))
        self.assertTrue(pd.isna(summary["target_achievement_pct"]))
        self.assertTrue(pd.isna(summary["asp_eur"]))

    def test_yoy_growth(self):
        history = pd.concat(
            [self.sales] * 13,
            ignore_index=True
        )

        history["month"] = pd.date_range(
            "2025-01-01",
            periods=13,
            freq="MS"
        )

        history["actual_packs"] = [100] * 12 + [110]

        financials = calculate_financial_metrics(history)
        trend = calculate_monthly_trend(financials)

        self.assertTrue(pd.isna(trend.iloc[0]["yoy_growth_pct"]))

        self.assertAlmostEqual(
            trend.iloc[-1]["yoy_growth_pct"],
            0.10
        )