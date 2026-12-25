from pathlib import Path

import pandas as pd

import numpy as np
PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

ADDITIVE_COLUMNS = [
    "actual_packs",
    "budget_packs",
    "actual_lenses",
    "budget_lenses",
    "net_sales_eur",
    "budget_revenue_eur",
    "budget_variance_eur",
    "cogs_eur",
    "gross_profit_eur",
    "volume_effect_eur",
    "price_effect_eur",
]

def calculate_financial_metrics(sales):
    df = sales.copy()

    # Sales volume in individual lenses
    df["actual_lenses"] = (
        df["actual_packs"] * df["pack_size"]
    )

    df["budget_lenses"] = (
        df["budget_packs"] * df["pack_size"]
    )

    # Actual net sales
    df["net_sales_eur"] = (
        df["actual_packs"] * df["actual_net_price_eur"]
    ).round(2)

    # Budget revenue
    df["budget_revenue_eur"] = (
        df["budget_packs"] * df["budget_net_price_eur"]
    ).round(2)

    # Budget variance
    df["budget_variance_eur"] = (
        df["net_sales_eur"] - df["budget_revenue_eur"]
    ).round(2)

    # Cost of goods sold
    df["cogs_eur"] = (
        df["actual_packs"] * df["unit_cost_eur"]
    ).round(2)

    # Gross profit
    df["gross_profit_eur"] = (
        df["net_sales_eur"] - df["cogs_eur"]
    ).round(2)

        # Revenue variance decomposition
    df["volume_effect_eur"] = (
        (df["actual_packs"] - df["budget_packs"])
        * df["budget_net_price_eur"]
    ).round(2)

    df["price_effect_eur"] = (
        df["actual_packs"]
        * (df["actual_net_price_eur"] - df["budget_net_price_eur"])
    ).round(2)

    if not np.allclose(
        df["volume_effect_eur"] + df["price_effect_eur"],
        df["budget_variance_eur"],
        atol=0.01,
        rtol=0
    ):
        raise ValueError("Price-volume reconciliation failed.")
    return df


def summarize_financials(sales, group_by=None):

    if group_by:
        summary = sales.groupby(
            group_by,
            as_index=False
        )[ADDITIVE_COLUMNS].sum()

    else:
        summary = pd.DataFrame([
            sales[ADDITIVE_COLUMNS].sum()
        ])

    summary["target_achievement_pct"] = (
        summary["net_sales_eur"]
        / summary["budget_revenue_eur"].replace(0, np.nan)
    )

    summary["budget_variance_pct"] = (
        summary["budget_variance_eur"]
        / summary["budget_revenue_eur"].replace(0, np.nan)
    )

    summary["gross_margin_pct"] = (
        summary["gross_profit_eur"]
        / summary["net_sales_eur"].replace(0, np.nan)
    )

    summary["asp_eur"] = (
        summary["net_sales_eur"]
        / summary["actual_packs"].replace(0, np.nan)
    )

    return summary

def calculate_monthly_trend(financials):
    trend = summarize_financials(
        financials,
        group_by=["month"]
    ).sort_values("month").reset_index(drop=True)

    trend["previous_year_sales_eur"] = (
        trend["net_sales_eur"].shift(12)
    )

    trend["yoy_growth_pct"] = (
        (
            trend["net_sales_eur"]
            - trend["previous_year_sales_eur"]
        )
        / trend["previous_year_sales_eur"].replace(0, np.nan)
    )

    return trend

def main():
    sales = pd.read_csv(
        PROCESSED_DIR / "historical_sales.csv",
        parse_dates=["month"]
    )

    financials = calculate_financial_metrics(sales)
    monthly_trend = calculate_monthly_trend(financials)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    financials.to_csv(
        PROCESSED_DIR / "sales_financials.csv",
        index=False,
        date_format="%Y-%m-%d"
    )

    monthly_trend.to_csv(
        PROCESSED_DIR / "monthly_performance.csv",
        index=False,
        date_format="%Y-%m-%d"
    )

    print("Financial datasets generated successfully.")

    report_month = financials["month"].max()

    monthly = financials.loc[
        financials["month"] == report_month
    ]

    print(f"\n--- Commercial Performance: {report_month:%Y-%m} ---")

    print(f"Net Sales: EUR {monthly['net_sales_eur'].sum():,.2f}")
    print(f"Budget Revenue: EUR {monthly['budget_revenue_eur'].sum():,.2f}")
    print(f"Budget Variance: EUR {monthly['budget_variance_eur'].sum():,.2f}")
    print(f"COGS: EUR {monthly['cogs_eur'].sum():,.2f}")
    print(f"Gross Profit: EUR {monthly['gross_profit_eur'].sum():,.2f}")


if __name__ == "__main__":
    main()