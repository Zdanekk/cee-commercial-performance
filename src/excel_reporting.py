from pathlib import Path

import pandas as pd

from src.commercial_finance import summarize_financials
from src.sales_forecasting import summarize_forecast_outlook
from src.excel_formatting import format_workbook
from src.excel_charts import (
    add_report_charts,
    add_management_insights
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"

REPORT_PATH = REPORTS_DIR / "monthly_management_report.xlsx"


def load_reporting_data():
    """Load processed financial data."""

    financials = pd.read_csv(
        PROCESSED_DIR / "sales_financials.csv",
        parse_dates=["month"]
    )

    monthly_performance = pd.read_csv(
        PROCESSED_DIR / "monthly_performance.csv",
        parse_dates=["month"]
    )

    return financials, monthly_performance


def build_executive_summary(monthly, monthly_performance):
    """Prepare regional KPIs for the reporting month."""

    report_month = monthly["month"].max()

    summary = summarize_financials(monthly).iloc[0]

    trend = monthly_performance.loc[
        monthly_performance["month"] == report_month
    ].iloc[0]

    return pd.DataFrame({
        "KPI": [
            "Reporting Month",
            "Actual Volume (Packs)",
            "Budget Volume (Packs)",
            "Net Sales",
            "Budget Revenue",
            "Budget Variance",
            "Budget Variance %",
            "Target Achievement",
            "COGS",
            "Gross Profit",
            "Gross Margin",
            "Average Selling Price",
            "YoY Growth",
        ],
        "Value": [
            report_month.strftime("%B %Y"),
            summary["actual_packs"],
            summary["budget_packs"],
            summary["net_sales_eur"],
            summary["budget_revenue_eur"],
            summary["budget_variance_eur"],
            summary["budget_variance_pct"],
            summary["target_achievement_pct"],
            summary["cogs_eur"],
            summary["gross_profit_eur"],
            summary["gross_margin_pct"],
            summary["asp_eur"],
            trend["yoy_growth_pct"],
        ]
    })


def build_performance_table(monthly, group_by):
    """Aggregate commercial performance by business dimension."""

    performance = summarize_financials(
        monthly,
        group_by=group_by
    )

    columns = group_by + [
        "actual_packs",
        "budget_packs",
        "net_sales_eur",
        "budget_revenue_eur",
        "budget_variance_eur",
        "budget_variance_pct",
        "target_achievement_pct",
        "gross_profit_eur",
        "gross_margin_pct",
        "asp_eur",
        "volume_effect_eur",
        "price_effect_eur",
    ]

    return (
        performance[columns]
        .sort_values("budget_variance_eur")
        .reset_index(drop=True)
    )


def build_forecast_tables():
    """Prepare monthly and country-level sales forecasts."""

    forecast = pd.read_csv(
        PROCESSED_DIR / "sales_forecast.csv",
        parse_dates=["month", "forecast_origin"]
    )

    monthly_outlook = pd.read_csv(
        PROCESSED_DIR / "forecast_monthly_outlook.csv",
        parse_dates=["month"]
    )

    country_outlook = summarize_forecast_outlook(
        forecast,
        group_by=["country"]
    ).sort_values("forecast_variance_eur")

    return monthly_outlook, country_outlook


def load_quality_reports():
    """Load data quality and forecast evaluation reports."""

    accuracy = pd.read_csv(
        REPORTS_DIR / "forecast_accuracy.csv"
    )

    accuracy_by_country = pd.read_csv(
        REPORTS_DIR / "forecast_accuracy_by_country.csv"
    ).sort_values("wape_pct", ascending=False)

    accuracy_by_horizon = pd.read_csv(
        REPORTS_DIR / "forecast_accuracy_by_horizon.csv"
    )

    data_quality = pd.read_csv(
        REPORTS_DIR / "data_quality_report.csv"
    )

    return (
        accuracy,
        accuracy_by_country,
        accuracy_by_horizon,
        data_quality
    )


def write_table_section(
    writer,
    sheet_name,
    title,
    dataframe,
    startrow=0
):
    """Write a titled table section to an Excel worksheet."""

    dataframe.to_excel(
        writer,
        sheet_name=sheet_name,
        startrow=startrow + 1,
        index=False
    )

    worksheet = writer.sheets[sheet_name]

    worksheet.cell(
        row=startrow + 1,
        column=1,
        value=title
    )

    return startrow + len(dataframe) + 4

def build_management_insights(
    executive_summary,
    country_performance,
    monthly_outlook,
    accuracy_by_country
):
    """Generate management insights from reporting data."""

    kpis = executive_summary.set_index("KPI")["Value"]

    main_risk = country_performance.loc[
        country_performance["budget_variance_eur"].idxmin()
    ]

    volume_effect = country_performance[
        "volume_effect_eur"
    ].sum()

    price_effect = country_performance[
        "price_effect_eur"
    ].sum()

    forecast_revenue = monthly_outlook[
        "forecast_revenue_eur"
    ].sum()

    budget_revenue = monthly_outlook[
        "budget_revenue_eur"
    ].sum()

    forecast_variance = forecast_revenue - budget_revenue

    highest_error = accuracy_by_country.loc[
        accuracy_by_country["wape_pct"].idxmax()
    ]

    return [
        (
            "Regional Performance",
            f"CEE achieved {kpis['Target Achievement']:.2%} "
            f"of its revenue budget. Year-over-year sales "
            f"growth was {kpis['YoY Growth']:+.2%}. "
            f"Revenue variance was EUR "
            f"{kpis['Budget Variance']:+,.0f}."
        ),
        (
            "Variance Drivers",
            f"{main_risk['country']} recorded the lowest "
            f"budget variance "
            f"(EUR {main_risk['budget_variance_eur']:+,.0f}). "
            f"The regional volume effect was EUR "
            f"{volume_effect:+,.0f}, compared with a price "
            f"effect of EUR {price_effect:+,.0f}."
        ),
        (
            "Revenue Outlook",
            f"The three-month baseline forecast indicates "
            f"revenue of EUR {forecast_revenue:,.0f}, "
            f"with an expected budget variance of EUR "
            f"{forecast_variance:+,.0f}. "
            f"The forecast should be treated as a baseline, "
            f"not a guaranteed outcome."
        ),
        (
            "Recommended Actions",
            f"Review commercial performance in "
            f"{main_risk['country']}, including order demand, "
            f"product availability and fulfilment. "
            f"Investigate forecast uncertainty in "
            f"{highest_error['country']}, which recorded "
            f"the highest holdout WAPE "
            f"({highest_error['wape_pct']:.2%})."
        )
    ]


def main():
    """Generate the monthly Excel management report."""

    # Load reporting data

    financials, monthly_performance = load_reporting_data()

    report_month = financials["month"].max()

    monthly = financials.loc[
        financials["month"] == report_month
    ].copy()

    # Build commercial performance tables

    executive_summary = build_executive_summary(
        monthly,
        monthly_performance
    )

    country_performance = build_performance_table(
        monthly,
        ["country"]
    )

    product_performance = build_performance_table(
        monthly,
        ["product_id", "product_name"]
    )

    segment_performance = build_performance_table(
        monthly,
        ["customer_segment"]
    )

    # Build forecasting and quality tables

    monthly_outlook, country_outlook = build_forecast_tables()

    (
        accuracy,
        accuracy_by_country,
        accuracy_by_horizon,
        data_quality
    ) = load_quality_reports()

    # Export report to Excel

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(
        REPORT_PATH,
        engine="openpyxl"
    ) as writer:

        # Executive Summary

        executive_summary.to_excel(
            writer,
            sheet_name="Executive Summary",
            index=False
        )

        # Country Performance

        country_performance.to_excel(
            writer,
            sheet_name="Country Performance",
            index=False
        )

        # Product Performance

        product_performance.to_excel(
            writer,
            sheet_name="Product Performance",
            index=False
        )

        # Customer Segment

        segment_performance.to_excel(
            writer,
            sheet_name="Customer Segment",
            index=False
        )

        # Sales Forecast

        next_row = write_table_section(
            writer,
            "Sales Forecast",
            "Monthly Revenue Outlook",
            monthly_outlook
        )

        write_table_section(
            writer,
            "Sales Forecast",
            "Three-Month Outlook by Country",
            country_outlook,
            startrow=next_row
        )

        # Forecast Accuracy

        next_row = write_table_section(
            writer,
            "Forecast Accuracy",
            "Model Selection and Independent Holdout",
            accuracy
        )

        next_row = write_table_section(
            writer,
            "Forecast Accuracy",
            "Independent Holdout by Country",
            accuracy_by_country,
            startrow=next_row
        )

        write_table_section(
            writer,
            "Forecast Accuracy",
            "Model Selection Accuracy by Horizon",
            accuracy_by_horizon,
            startrow=next_row
        )

        # Data Quality

        data_quality.to_excel(
            writer,
            sheet_name="Data Quality",
            index=False
        )
        
        # Apply workbook formatting

        format_workbook(writer.book)

        # Add management charts

        add_report_charts(
            writer.book,
            monthly_outlook
        )

        # Generate management insights

        insights = build_management_insights(
            executive_summary,
            country_performance,
            monthly_outlook,
            accuracy_by_country
        )

        add_management_insights(
            writer.book,
            insights
        )

    print(f"Reporting month: {report_month:%B %Y}")
    print(f"Historical monthly records: {len(monthly)}")
    print(f"Report generated: {REPORT_PATH.name}")
    print("Excel reporting completed successfully.")

    print(f"Reporting month: {report_month:%B %Y}")
    print(f"Historical monthly records: {len(monthly)}")
    print(f"Report generated: {REPORT_PATH.name}")
    print("Excel reporting completed successfully.")


if __name__ == "__main__":
    main()