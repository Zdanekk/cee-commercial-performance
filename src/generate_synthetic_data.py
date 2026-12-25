from pathlib import Path

import pandas as pd

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

BUDGET_VOLUME_UPLIFT = 0.03
BUDGET_PRICE_UPLIFT = 0.01

ACTUAL_VOLUME_UPLIFT = 0.02
ACTUAL_PRICE_UPLIFT = 0.005

SCENARIO_MONTH = pd.Timestamp("2026-11-01")

SCENARIO_VOLUME_FACTORS = {
    "Hungary": 0.72,
    "Czechia": 1.10,
}

START_MONTH = "2024-12-01"
HISTORY_MONTHS = 24
FORECAST_MONTHS = 3
RANDOM_SEED = 42

MONTHLY_GROWTH = 0.0035

COUNTRY_FACTORS = {
    "Poland": 1.00,
    "Czechia": 0.56,
    "Slovakia": 0.27,
    "Hungary": 0.42,
    "Slovenia": 0.18,
}
PRODUCT_ASSUMPTIONS = {
    "DCL30": {
        "base_packs": 5500,
        "base_price_eur": 25,
        "base_cost_eur": 12,
    },
    "MCL03": {
        "base_packs": 3000,
        "base_price_eur": 29,
        "base_cost_eur": 14,
    },
    "MCL06": {
        "base_packs": 1700,
        "base_price_eur": 52,
        "base_cost_eur": 26,
    },
    "MML30": {
        "base_packs": 1000,
        "base_price_eur": 44,
        "base_cost_eur": 22,
    },
}
SEGMENT_ASSUMPTIONS = {
    "Independent Opticians": {
        "volume_share": 0.35,
        "price_factor": 1.00,
    },
    "Optical Chains": {
        "volume_share": 0.50,
        "price_factor": 0.95,
    },
    "Online Retailers": {
        "volume_share": 0.15,
        "price_factor": 0.90,
    },
}
SEASONALITY = {
    1: 0.94,
    2: 0.91,
    3: 1.00,
    4: 1.02,
    5: 1.04,
    6: 1.08,
    7: 1.06,
    8: 0.97,
    9: 1.06,
    10: 1.02,
    11: 1.08,
    12: 1.02,
}



def generate_product_master():
    products = [
        ("DCL30", "Daily Contact Lenses", 30),
        ("MCL03", "Monthly Contact Lenses - 3 Pack", 3),
        ("MCL06", "Monthly Contact Lenses - 6 Pack", 6),
        ("MML30", "Myopia Management Lenses", 30),
    ]

    return pd.DataFrame(
        products,
        columns=["product_id", "product_name", "pack_size"]
    )

def generate_sales_baseline(product_master):
    months = pd.date_range(
        start=START_MONTH,
        periods=HISTORY_MONTHS + FORECAST_MONTHS,
        freq="MS"
    )

    records = []

    for month_index, month in enumerate(months):
        growth_factor = (1 + MONTHLY_GROWTH) ** month_index
        seasonal_factor = SEASONALITY[month.month]

        for country, country_factor in COUNTRY_FACTORS.items():
            for product in product_master.itertuples(index=False):
                product_params = PRODUCT_ASSUMPTIONS[product.product_id]

                for segment, segment_params in SEGMENT_ASSUMPTIONS.items():

                    expected_packs = (
                        product_params["base_packs"]
                        * country_factor
                        * segment_params["volume_share"]
                        * growth_factor
                        * seasonal_factor
                    )

                    expected_price = (
                        product_params["base_price_eur"]
                        * segment_params["price_factor"]
                    )

                    records.append({
                        "month": month,
                        "country": country,
                        "product_id": product.product_id,
                        "customer_segment": segment,
                        "expected_packs": expected_packs,
                        "expected_net_price_eur": expected_price,
                        "expected_unit_cost_eur": product_params["base_cost_eur"],
                    })

    return pd.DataFrame(records)

def generate_sales_budget(sales_baseline):
    rng = np.random.default_rng(RANDOM_SEED)

    budget = sales_baseline[
        [
            "month",
            "country",
            "product_id",
            "customer_segment",
        ]
    ].copy()

    planning_factor = rng.uniform(
        0.98,
        1.02,
        size=len(budget)
    )

    budget["budget_packs"] = (
        sales_baseline["expected_packs"]
        * (1 + BUDGET_VOLUME_UPLIFT)
        * planning_factor
    ).round().astype(int)

    budget["budget_net_price_eur"] = (
        sales_baseline["expected_net_price_eur"]
        * (1 + BUDGET_PRICE_UPLIFT)
    ).round(2)

    return budget

def generate_sales_actuals(sales_baseline):
    rng = np.random.default_rng(RANDOM_SEED + 1)

    history_end = (
        pd.Timestamp(START_MONTH)
        + pd.DateOffset(months=HISTORY_MONTHS)
    )

    history = sales_baseline.loc[
        sales_baseline["month"] < history_end
    ].copy()

    actuals = history[
        [
            "month",
            "country",
            "product_id",
            "customer_segment",
        ]
    ].copy()

    volume_factors = pd.Series(1.0, index=history.index)

    for country, factor in SCENARIO_VOLUME_FACTORS.items():
        mask = (
            (history["month"] == SCENARIO_MONTH)
            & (history["country"] == country)
        )

        volume_factors.loc[mask] = factor

    actuals["actual_packs"] = (
        history["expected_packs"]
        * (1 + ACTUAL_VOLUME_UPLIFT)
        * rng.uniform(0.94, 1.06, size=len(history))
        * volume_factors
    ).round().astype(int)

    actuals["actual_net_price_eur"] = (
        history["expected_net_price_eur"]
        * (1 + ACTUAL_PRICE_UPLIFT)
        * rng.uniform(0.985, 1.015, size=len(history))
    ).round(2)

    actuals["unit_cost_eur"] = (
        history["expected_unit_cost_eur"]
        * rng.uniform(0.97, 1.03, size=len(history))
    ).round(2)

    return actuals

def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
   
    product_master = generate_product_master()

    product_master.to_csv(
        RAW_DIR / "product_master.csv",
        index=False
    )

    print(product_master)
    print("Product master generated successfully.")
    
    sales_baseline = generate_sales_baseline(product_master)

    print(sales_baseline.head().to_string(index=False))
    print(f"Baseline rows: {len(sales_baseline)}")

    sales_budget = generate_sales_budget(sales_baseline)

    sales_budget.to_excel(
        RAW_DIR / "sales_budget.xlsx",
        index=False,
        engine="openpyxl"
    )

    print(sales_budget.head().to_string(index=False))
    print(f"Budget rows: {len(sales_budget)}")
    print("Sales budget generated successfully.")

    sales_actuals = generate_sales_actuals(sales_baseline)

    sales_actuals.to_excel(
        RAW_DIR / "sales_actuals.xlsx",
        index=False,
        engine="openpyxl"
    )

    print(sales_actuals.head().to_string(index=False))
    print(f"Actuals rows: {len(sales_actuals)}")
    print("Sales actuals generated successfully.")

if __name__ == "__main__":
    main()