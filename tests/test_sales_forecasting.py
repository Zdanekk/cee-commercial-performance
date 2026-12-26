import unittest

import pandas as pd

from src.sales_forecasting import (
    forecast_moving_average,
    forecast_seasonal_naive,
    run_backtest,
    calculate_forecast_metrics,
    get_backtest_origins,
    build_final_forecast,
)


class TestSalesForecasting(unittest.TestCase):

    def setUp(self):
        self.history = pd.DataFrame({
            "month": pd.date_range(
                "2024-12-01",
                periods=24,
                freq="MS"
            ),
            "country": "Poland",
            "product_id": "P001",
            "product_name": "Test Product",
            "actual_packs": list(range(100, 124)),
            "net_sales_eur": [
                volume * 20 for volume in range(100, 124)
            ],
        })

        self.origin = pd.Timestamp("2025-11-01")

    def test_moving_average(self):
        result = forecast_moving_average(
            self.history,
            self.origin
        )

        self.assertEqual(len(result), 3)

        self.assertEqual(
            result["forecast_packs"].tolist(),
            [110, 110, 110]
        )

    def test_seasonal_naive(self):
        result = forecast_seasonal_naive(
            self.history,
            self.origin
        )

        self.assertEqual(
            result["forecast_packs"].tolist(),
            [100, 101, 102]
        )

    def test_no_future_data_leakage(self):
        modified = self.history.copy()

        modified.loc[
            modified["month"] > self.origin,
            "actual_packs"
        ] = 99999

        for model in [
            forecast_moving_average,
            forecast_seasonal_naive
        ]:
            original = model(self.history, self.origin)
            changed = model(modified, self.origin)

            pd.testing.assert_frame_equal(
                original,
                changed
            )

    def test_backtest_scoring(self):
        result = run_backtest(
            self.history,
            [self.origin]
        )

        self.assertEqual(len(result), 6)

        self.assertTrue(
            (result["month"] > result["forecast_origin"]).all()
        )

        seasonal = result.loc[
            result["method"] == "Seasonal Naive"
        ]

        self.assertEqual(
            seasonal["error_packs"].tolist(),
            [-12, -12, -12]
        )

    def test_accuracy_metrics(self):
        data = pd.DataFrame({
            "method": ["Test", "Test"],
            "actual_packs": [1000, 100],
            "error_packs": [100, -20],
            "absolute_error_packs": [100, 20],
        })

        metrics = calculate_forecast_metrics(data).iloc[0]

        self.assertAlmostEqual(metrics["mae_packs"], 60)
        self.assertAlmostEqual(metrics["wape_pct"], 120 / 1100)
        self.assertAlmostEqual(metrics["bias_pct"], 80 / 1100)

    def test_zero_denominator(self):
        data = pd.DataFrame({
            "method": ["Test"],
            "actual_packs": [0],
            "error_packs": [10],
            "absolute_error_packs": [10],
        })

        metrics = calculate_forecast_metrics(data).iloc[0]

        self.assertTrue(pd.isna(metrics["wape_pct"]))
        self.assertTrue(pd.isna(metrics["bias_pct"]))

    def test_backtest_split(self):
        origins, holdout_origin = get_backtest_origins(
            self.history
        )

        self.assertEqual(len(origins), 7)

        self.assertEqual(
            holdout_origin,
            pd.Timestamp("2026-08-01")
        )

        self.assertEqual(
            origins[-1],
            pd.Timestamp("2026-05-01")
        )

    def test_final_forecast(self):
        future_budget = pd.DataFrame({
            "month": pd.date_range(
                "2026-12-01",
                periods=3,
                freq="MS"
            ),
            "country": "Poland",
            "product_id": "P001",
            "product_name": "Test Product",
            "budget_packs": [130, 130, 130],
            "budget_revenue_eur": [2600, 2600, 2600],
        })

        forecast = build_final_forecast(
            self.history,
            future_budget,
            "Seasonal Naive",
            self.history["month"].max()
        )

        self.assertEqual(len(forecast), 3)

        self.assertAlmostEqual(
            forecast.iloc[0]["expected_net_price_eur"],
            20.0
        )

        self.assertAlmostEqual(
            forecast.iloc[0]["forecast_revenue_eur"],
            2240.0
        )