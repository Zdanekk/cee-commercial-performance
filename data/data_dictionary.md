# Data Dictionary

All datasets are synthetic. Monetary values are expressed in EUR.

## Common Sales Fields

| Column | Type | Description |
|---|---|---|
| month | Date | First day of the reporting month |
| country | String | CEE market |
| product_id | String | Unique product identifier |
| customer_segment | String | Customer segment |

## Sales Actuals

File: `data/raw/sales_actuals.xlsx`

| Column | Type | Description |
|---|---|---|
| actual_packs | Integer | Number of packs sold |
| actual_net_price_eur | Decimal | Actual net selling price per pack |
| unit_cost_eur | Decimal | Cost per pack |

Period: December 2024 – November 2026.

## Sales Budget

File: `data/raw/sales_budget.xlsx`

| Column | Type | Description |
|---|---|---|
| budget_packs | Integer | Planned number of packs |
| budget_net_price_eur | Decimal | Planned net selling price per pack |

Period: December 2024 – February 2027.

## Product Master

File: `data/raw/product_master.csv`

| Column | Type | Description |
|---|---|---|
| product_id | String | Unique product identifier |
| product_name | String | Product description |
| pack_size | Integer | Number of lenses per pack |

## Data Granularity

Month × Country × Product × Customer Segment.

The combination of these four fields uniquely identifies
each record within a sales dataset.

## Data Generation

Sales actuals and budget are independently generated
from shared synthetic business assumptions.

The simulation includes market size differences,
seasonality, growth, pricing, costs and volume deviations.