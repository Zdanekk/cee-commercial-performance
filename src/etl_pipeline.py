from pathlib import Path

import pandas as pd
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORT_DIR = PROJECT_ROOT / "reports"

SALES_KEY = [
    "month",
    "country",
    "product_id",
    "customer_segment",
]

ACTUAL_REQUIRED_COLUMNS = SALES_KEY + [
    "actual_packs",
    "actual_net_price_eur",
    "unit_cost_eur",
]

BUDGET_REQUIRED_COLUMNS = SALES_KEY + [
    "budget_packs",
    "budget_net_price_eur",
]

PRODUCT_REQUIRED_COLUMNS = [
    "product_id",
    "product_name",
    "pack_size",
]

START_MONTH = "2024-12-01"
HISTORY_MONTHS = 24
FORECAST_MONTHS = 3

EXPECTED_COUNTRIES = [
    "Poland",
    "Czechia",
    "Slovakia",
    "Hungary",
    "Slovenia",
]

EXPECTED_SEGMENTS = [
    "Independent Opticians",
    "Optical Chains",
    "Online Retailers",
]



def read_source_data():
    actuals = pd.read_excel(
        RAW_DIR / "sales_actuals.xlsx",
        engine="openpyxl"
    )

    budget = pd.read_excel(
        RAW_DIR / "sales_budget.xlsx",
        engine="openpyxl"
    )

    product_master = pd.read_csv(
        RAW_DIR / "product_master.csv"
    )

    return actuals, budget, product_master



def inspect_dataset(name, df):
    print(f"\n--- {name} ---")

    print(f"Rows: {df.shape[0]}")
    print(f"Columns: {df.shape[1]}")

    print("\nData types:")
    print(df.dtypes)

    print("\nPreview:")
    print(df.head(3).to_string(index=False))

def add_quality_check(results, dataset, check, passed, details):
    results.append({
        "dataset": dataset,
        "check": check,
        "status": "PASS" if passed else "FAIL",
        "details": details,
    })

def validate_structure(name, df, required_columns, key_columns):
    results = []

    missing_columns = sorted(
        set(required_columns) - set(df.columns)
    )

    add_quality_check(
        results, name, "Required columns",
        not missing_columns,
        f"Missing columns: {missing_columns}"
    )

    add_quality_check(
        results, name, "Dataset not empty",
        not df.empty,
        f"Rows: {len(df)}"
    )

    if missing_columns:
        return results

    missing_values = df[required_columns].isna().sum().sum()

    add_quality_check(
        results, name, "Missing values",
        missing_values == 0,
        f"Missing values: {missing_values}"
    )

    duplicates = df.duplicated(
        subset=key_columns,
        keep=False
    ).sum()

    add_quality_check(
        results, name, "Duplicate keys",
        duplicates == 0,
        f"Rows with duplicate keys: {duplicates}"
    )

    return results

def validate_numeric_column(
    results, name, df, column,
    whole_number=False, allow_zero=False
):
    values = df[column]

    if whole_number:
        valid_type = pd.api.types.is_integer_dtype(values)
    else:
        valid_type = (
            pd.api.types.is_numeric_dtype(values)
            and not pd.api.types.is_bool_dtype(values)
        )

    valid_values = False

    if valid_type:
        valid_range = (
            values.ge(0).all()
            if allow_zero
            else values.gt(0).all()
        )

        valid_values = (
            np.isfinite(values).all()
            and valid_range
        )

    add_quality_check(
        results, name, f"Valid {column}",
        valid_type and valid_values,
        f"Data type: {values.dtype}"
    )

def validate_sales_values(
    name, df, product_master,
    volume_column, price_column, cost_column=None
):
    results = []

    months = df["month"]

    valid_months = (
        pd.api.types.is_datetime64_any_dtype(months)
        and months.dt.is_month_start.all()
        and months.eq(months.dt.normalize()).all()
    )

    add_quality_check(
        results, name, "Valid reporting months",
        valid_months,
        f"Data type: {months.dtype}"
    )

    validate_numeric_column(
        results, name, df, volume_column,
        whole_number=True, allow_zero=True
    )

    validate_numeric_column(
        results, name, df, price_column
    )

    if cost_column is not None:
        validate_numeric_column(
            results, name, df, cost_column
        )

    unknown_products = (
        set(df["product_id"])
        - set(product_master["product_id"])
    )

    add_quality_check(
        results, name, "Product master consistency",
        not unknown_products,
        f"Unknown products: {list(unknown_products)}"
    )

    return results

def validate_coverage(name, df, product_master, month_count):
    results = []

    expected_months = pd.date_range(
        start=START_MONTH,
        periods=month_count,
        freq="MS"
    )

    expected_keys = pd.MultiIndex.from_product(
        [
            expected_months,
            EXPECTED_COUNTRIES,
            product_master["product_id"],
            EXPECTED_SEGMENTS,
        ],
        names=SALES_KEY
    )

    observed_keys = pd.MultiIndex.from_frame(
        df[SALES_KEY]
    )

    missing_keys = expected_keys.difference(observed_keys)
    unexpected_keys = observed_keys.difference(expected_keys)

    add_quality_check(
        results, name, "Data coverage",
        len(missing_keys) == 0 and len(unexpected_keys) == 0,
        (
            f"Expected: {len(expected_keys)}, "
            f"Missing: {len(missing_keys)}, "
            f"Unexpected: {len(unexpected_keys)}"
        )
    )

    return results

def merge_actuals_and_budget(actuals, budget):
    merged = actuals[ACTUAL_REQUIRED_COLUMNS].merge(
        budget[BUDGET_REQUIRED_COLUMNS],
        on=SALES_KEY,
        how="left",
        validate="one_to_one",
        indicator=True
    )

    if len(merged) != len(actuals):
        raise ValueError("Unexpected row count after sales merge.")

    if not merged["_merge"].eq("both").all():
        raise ValueError("Actuals without matching budget records.")

    print(f"Sales merge: {len(actuals)} -> {len(merged)} rows")

    return merged.drop(columns="_merge")


def add_product_attributes(sales, product_master):
    enriched = sales.merge(
        product_master[PRODUCT_REQUIRED_COLUMNS],
        on="product_id",
        how="left",
        validate="many_to_one",
        indicator=True
    )

    if len(enriched) != len(sales):
        raise ValueError("Unexpected row count after product merge.")

    if not enriched["_merge"].eq("both").all():
        raise ValueError("Missing product master records.")

    print(f"Product merge: {len(sales)} -> {len(enriched)} rows")

    return enriched.drop(columns="_merge")

def extract_future_budget(budget):
    future_start = (
        pd.Timestamp(START_MONTH)
        + pd.DateOffset(months=HISTORY_MONTHS)
    )

    return budget.loc[
        budget["month"] >= future_start,
        BUDGET_REQUIRED_COLUMNS
    ].copy()

def main():
    actuals, budget, product_master = read_source_data()

    inspect_dataset("Sales Actuals", actuals)
    inspect_dataset("Sales Budget", budget)
    inspect_dataset("Product Master", product_master)

    quality_results = []

    # 1. Structure validation

    quality_results.extend(
        validate_structure(
            "Sales Actuals",
            actuals,
            ACTUAL_REQUIRED_COLUMNS,
            SALES_KEY
        )
    )

    quality_results.extend(
        validate_structure(
            "Sales Budget",
            budget,
            BUDGET_REQUIRED_COLUMNS,
            SALES_KEY
        )
    )

    quality_results.extend(
        validate_structure(
            "Product Master",
            product_master,
            PRODUCT_REQUIRED_COLUMNS,
            ["product_id"]
        )
    )

    # 2. Business validation

    if not any(
        result["status"] == "FAIL"
        for result in quality_results
    ):
        quality_results.extend(
            validate_sales_values(
                "Sales Actuals",
                actuals,
                product_master,
                "actual_packs",
                "actual_net_price_eur",
                "unit_cost_eur"
            )
        )

        quality_results.extend(
            validate_sales_values(
                "Sales Budget",
                budget,
                product_master,
                "budget_packs",
                "budget_net_price_eur"
            )
        )

        validate_numeric_column(
            quality_results,
            "Product Master",
            product_master,
            "pack_size",
            whole_number=True
        )

    # 3. Coverage validation

    if not any(
        result["status"] == "FAIL"
        for result in quality_results
    ):
        quality_results.extend(
            validate_coverage(
                "Sales Actuals",
                actuals,
                product_master,
                HISTORY_MONTHS
            )
        )

        quality_results.extend(
            validate_coverage(
                "Sales Budget",
                budget,
                product_master,
                HISTORY_MONTHS + FORECAST_MONTHS
            )
        )

    # 4. Generate final quality report

    quality_report = pd.DataFrame(quality_results)

    print("\n--- Data Quality Report ---")
    print(quality_report.to_string(index=False))

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    quality_report.to_csv(
        REPORT_DIR / "data_quality_report.csv",
        index=False
    )

    # 5. Stop pipeline if validation fails

    if quality_report["status"].eq("FAIL").any():
        raise ValueError("Data quality checks failed.")
    
    # 6. Merge validated data

    historical_sales = merge_actuals_and_budget(actuals, budget)

    historical_sales = add_product_attributes(
        historical_sales, product_master
    )

    future_budget = extract_future_budget(budget)

    future_budget = add_product_attributes(
        future_budget, product_master
    )

    inspect_dataset("Historical Sales", historical_sales)
    inspect_dataset("Future Budget", future_budget)

    # 7. Save processed datasets

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    historical_sales.to_csv(
        PROCESSED_DIR / "historical_sales.csv",
        index=False,
        date_format="%Y-%m-%d"
    )

    future_budget.to_csv(
        PROCESSED_DIR / "future_budget.csv",
        index=False,
        date_format="%Y-%m-%d"
    )

    print("\nETL pipeline completed successfully.")




if __name__ == "__main__":
    main()