from pathlib import Path

import pandas as pd
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_DIR = PROJECT_ROOT / "reports"

FORECAST_HORIZON = 3

FORECAST_KEYS = [
    "month",
    "country",
    "product_id",
    "product_name",
]

SERIES_KEYS = [
    "country",
    "product_id",
    "product_name",
]

def prepare_forecast_history(financials):
    history = financials.groupby(
        FORECAST_KEYS,
        as_index=False
    ).agg(
        actual_packs=("actual_packs", "sum"),
        net_sales_eur=("net_sales_eur", "sum")
    )

    return history.sort_values(
        ["country", "product_id", "month"]
    ).reset_index(drop=True)


def prepare_future_budget(budget):
    df = budget.copy()

    df["budget_revenue_eur"] = (
        df["budget_packs"] * df["budget_net_price_eur"]
    ).round(2)

    future = df.groupby(
        FORECAST_KEYS,
        as_index=False
    ).agg(
        budget_packs=("budget_packs", "sum"),
        budget_revenue_eur=("budget_revenue_eur", "sum")
    )

    return future.sort_values(
        ["country", "product_id", "month"]
    ).reset_index(drop=True)


def forecast_moving_average(
    history,
    origin_month,
    horizon=FORECAST_HORIZON
):
    origin_month = pd.Timestamp(origin_month)

    recent_months = pd.date_range(
        end=origin_month,
        periods=3,
        freq="MS"
    )

    recent = history.loc[
        history["month"].isin(recent_months)
    ].copy()

    averages = recent.groupby(
        SERIES_KEYS,
        as_index=False
    ).agg(
        forecast_packs=("actual_packs", "mean"),
        observations=("actual_packs", "size")
    )

    if averages.empty or not averages["observations"].eq(3).all():
        raise ValueError("Incomplete moving average history.")

    averages = averages.drop(columns="observations")

    forecasts = []

    for step in range(1, horizon + 1):
        prediction = averages.copy()

        prediction["month"] = (
            origin_month + pd.DateOffset(months=step)
        )

        prediction["forecast_origin"] = origin_month
        prediction["horizon_month"] = step
        prediction["method"] = "Moving Average"

        forecasts.append(prediction)

    return pd.concat(forecasts, ignore_index=True)

def forecast_seasonal_naive(
    history,
    origin_month,
    horizon=FORECAST_HORIZON
):
    origin_month = pd.Timestamp(origin_month)

    available_history = history.loc[
        history["month"] <= origin_month
    ].copy()

    expected_series = available_history[
        SERIES_KEYS
    ].drop_duplicates()

    forecasts = []

    for step in range(1, horizon + 1):
        forecast_month = (
            origin_month + pd.DateOffset(months=step)
        )

        reference_month = (
            forecast_month - pd.DateOffset(years=1)
        )

        reference = available_history.loc[
            available_history["month"] == reference_month,
            SERIES_KEYS + ["actual_packs"]
        ].copy()

        if (
            reference.empty
            or len(reference) != len(expected_series)
            or reference.duplicated(SERIES_KEYS).any()
        ):
            raise ValueError("Incomplete seasonal forecast history.")

        prediction = reference.rename(
            columns={"actual_packs": "forecast_packs"}
        )

        prediction["month"] = forecast_month
        prediction["forecast_origin"] = origin_month
        prediction["reference_month"] = reference_month
        prediction["horizon_month"] = step
        prediction["method"] = "Seasonal Naive"

        forecasts.append(prediction)

    return pd.concat(forecasts, ignore_index=True)

def run_backtest(history, origins, horizon=FORECAST_HORIZON):
    results = []

    actuals = history[
        FORECAST_KEYS + ["actual_packs"]
    ].copy()

    models = [
        forecast_moving_average,
        forecast_seasonal_naive,
    ]

    for origin in origins:
        training_data = history.loc[
            history["month"] <= origin
        ].copy()

        for model in models:
            predictions = model(
                training_data,
                origin,
                horizon
            )

            evaluated = predictions.merge(
                actuals,
                on=FORECAST_KEYS,
                how="left",
                validate="one_to_one",
                indicator=True
            )

            if not evaluated["_merge"].eq("both").all():
                raise ValueError("Missing actuals for backtesting.")

            evaluated = evaluated.drop(columns="_merge")

            evaluated["error_packs"] = (
                evaluated["forecast_packs"]
                - evaluated["actual_packs"]
            )

            evaluated["absolute_error_packs"] = (
                evaluated["error_packs"].abs()
            )

            results.append(evaluated)

    return pd.concat(results, ignore_index=True)


def calculate_forecast_metrics(backtest, group_by=None):

    if group_by is None:
        group_by = ["method"]

    metrics = backtest.groupby(
        group_by,
        as_index=False
    ).agg(
        observations=("actual_packs", "size"),
        mae_packs=("absolute_error_packs", "mean"),
        total_absolute_error=("absolute_error_packs", "sum"),
        total_error=("error_packs", "sum"),
        total_actual_packs=("actual_packs", "sum")
    )

    denominator = metrics["total_actual_packs"].replace(
        0, np.nan
    )

    metrics["wape_pct"] = (
        metrics["total_absolute_error"] / denominator
    )

    metrics["bias_pct"] = (
        metrics["total_error"] / denominator
    )

    return metrics

def calculate_expected_prices(history, origin_month):
    recent_months = pd.date_range(
        end=origin_month,
        periods=3,
        freq="MS"
    )

    recent = history.loc[
        history["month"].isin(recent_months)
    ].copy()

    prices = recent.groupby(
        SERIES_KEYS,
        as_index=False
    ).agg(
        recent_packs=("actual_packs", "sum"),
        recent_revenue=("net_sales_eur", "sum"),
        observations=("month", "nunique")
    )

    if (
        prices.empty
        or not prices["observations"].eq(3).all()
        or prices["recent_packs"].le(0).any()
    ):
        raise ValueError("Insufficient data for expected pricing.")

    prices["expected_net_price_eur"] = (
        prices["recent_revenue"] / prices["recent_packs"]
    ).round(2)

    return prices[
        SERIES_KEYS + ["expected_net_price_eur"]
    ]

def build_final_forecast(
    history,
    future_budget,
    selected_method,
    origin_month
):
    models = {
        "Moving Average": forecast_moving_average,
        "Seasonal Naive": forecast_seasonal_naive,
    }

    forecast = models[selected_method](
        history,
        origin_month
    )

    expected_prices = calculate_expected_prices(
        history,
        origin_month
    )

    forecast = forecast.merge(
        expected_prices,
        on=SERIES_KEYS,
        how="left",
        validate="many_to_one",
        indicator=True
    )

    if not forecast["_merge"].eq("both").all():
        raise ValueError("Missing expected prices.")

    forecast = forecast.drop(columns="_merge")

    forecast = forecast.merge(
        future_budget,
        on=FORECAST_KEYS,
        how="left",
        validate="one_to_one",
        indicator=True
    )

    if (
        not forecast["_merge"].eq("both").all()
        or len(forecast) != len(future_budget)
    ):
        raise ValueError("Forecast and budget mismatch.")

    forecast = forecast.drop(columns="_merge")

    forecast["forecast_packs"] = (
        forecast["forecast_packs"].round().astype(int)
    )

    forecast["forecast_revenue_eur"] = (
        forecast["forecast_packs"]
        * forecast["expected_net_price_eur"]
    ).round(2)

    forecast["forecast_variance_eur"] = (
        forecast["forecast_revenue_eur"]
        - forecast["budget_revenue_eur"]
    ).round(2)

    forecast["forecast_achievement_pct"] = (
        forecast["forecast_revenue_eur"]
        / forecast["budget_revenue_eur"].replace(0, np.nan)
    )

    forecast["forecast_prepared_date"] = (
        pd.Timestamp.today().normalize()
    )

    return forecast

def get_backtest_origins(history):
    months = pd.DatetimeIndex(
        history["month"].unique()
    ).sort_values()

    holdout_origin = months[-(FORECAST_HORIZON + 1)]

    first_selection_origin = months[11]

    last_selection_origin = (
        holdout_origin
        - pd.DateOffset(months=FORECAST_HORIZON)
    )

    selection_origins = months[
        (months >= first_selection_origin)
        & (months <= last_selection_origin)
    ]

    if len(selection_origins) == 0:
        raise ValueError("Insufficient history for model selection.")

    return selection_origins, holdout_origin

def summarize_forecast_outlook(forecast, group_by):
    summary = forecast.groupby(
        group_by,
        as_index=False
    ).agg(
        forecast_packs=("forecast_packs", "sum"),
        budget_packs=("budget_packs", "sum"),
        forecast_revenue_eur=("forecast_revenue_eur", "sum"),
        budget_revenue_eur=("budget_revenue_eur", "sum"),
        forecast_variance_eur=("forecast_variance_eur", "sum")
    )

    summary["forecast_achievement_pct"] = (
        summary["forecast_revenue_eur"]
        / summary["budget_revenue_eur"].replace(0, np.nan)
    )

    return summary

def main():
    financials = pd.read_csv(
        PROCESSED_DIR / "sales_financials.csv",
        parse_dates=["month"]
    )

    budget = pd.read_csv(
        PROCESSED_DIR / "future_budget.csv",
        parse_dates=["month"]
    )

    history = prepare_forecast_history(financials)
    future_budget = prepare_future_budget(budget)

    # Model selection
    selection_origins, holdout_origin = get_backtest_origins(
        history
    )

    backtest_results = run_backtest(
        history,
        selection_origins
    )

    model_metrics = calculate_forecast_metrics(
        backtest_results
    )

    valid_metrics = model_metrics.dropna(subset=["wape_pct"])

    if valid_metrics.empty:
        raise ValueError("No valid forecasting accuracy results.")

    selected_method = valid_metrics.loc[
        valid_metrics["wape_pct"].idxmin(),
        "method"
    ]

    # Independent holdout evaluation
    holdout_results = run_backtest(
        history,
        [holdout_origin]
    )

    selected_holdout = holdout_results.loc[
        holdout_results["method"] == selected_method
    ].copy()

    holdout_metrics = calculate_forecast_metrics(
        selected_holdout
    )

    # Final sales forecast
    forecast_origin = history["month"].max()

    final_forecast = build_final_forecast(
        history,
        future_budget,
        selected_method,
        forecast_origin
    )

    monthly_outlook = summarize_forecast_outlook(
        final_forecast,
        group_by=["month"]
    )

    # Forecast accuracy reports
    accuracy_report = pd.concat(
        [
            model_metrics.assign(
                evaluation_period="Model Selection"
            ),
            holdout_metrics.assign(
                evaluation_period="Independent Holdout"
            )
        ],
        ignore_index=True
    )

    country_accuracy = calculate_forecast_metrics(
        selected_holdout,
        group_by=["country"]
    )

    horizon_accuracy = calculate_forecast_metrics(
        backtest_results,
        group_by=["method", "horizon_month"]
    )

    # Export results
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    final_forecast.to_csv(
        PROCESSED_DIR / "sales_forecast.csv",
        index=False,
        date_format="%Y-%m-%d"
    )

    monthly_outlook.to_csv(
        PROCESSED_DIR / "forecast_monthly_outlook.csv",
        index=False,
        date_format="%Y-%m-%d"
    )

    accuracy_report.to_csv(
        REPORT_DIR / "forecast_accuracy.csv",
        index=False
    )

    country_accuracy.to_csv(
        REPORT_DIR / "forecast_accuracy_by_country.csv",
        index=False
    )

    horizon_accuracy.to_csv(
        REPORT_DIR / "forecast_accuracy_by_horizon.csv",
        index=False
    )

    print(f"Selected model: {selected_method}")
    print(f"Forecast records: {len(final_forecast)}")
    print(f"Holdout WAPE: {holdout_metrics.iloc[0]['wape_pct']:.2%}")

    print("\nSales forecasting completed successfully.")


if __name__ == "__main__":
    main()