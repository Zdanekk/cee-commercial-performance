
# CEE Commercial Performance & Sales Forecasting

An end-to-end commercial analytics and FP&A portfolio project focused on sales performance, budget variance analysis, profitability, and sales forecasting across five Central and Eastern European markets.

## Interactive Dashboard

[View the interactive dashboard on Tableau Public](https://public.tableau.com/app/profile/jan.zdaniewicz/viz/CEECommercialPerformance/CEECommercialPerformance)

![CEE Commercial Performance Dashboard](screenshots/cee_commercial_performance.png)

## Business Objectives

The project simulates the responsibilities of a Commercial Business Analyst supporting regional sales and finance teams:

- Monitor commercial performance against budget.
- Identify revenue variance drivers across markets, products, and customer segments.
- Evaluate profitability and year-over-year growth.
- Forecast future sales volumes and revenue.
- Identify potential commercial risks and recommend management actions.
- Automate recurring management reporting.

## Dataset

| Dimension | Scope |
|---|---|
| Markets | Poland, Czechia, Slovakia, Hungary, Slovenia |
| Products | 4 contact lens products |
| Customer segments | 3 |
| Historical period | December 2024 – November 2026 |
| Forecast period | December 2026 – February 2027 |
| Historical sales records | 1,440 |
| Currency | EUR |

All data was generated synthetically using Python.

## Commercial Performance — November 2026

| KPI | Result |
|---|---:|
| Net Sales | €976,755.79 |
| Budget Revenue | €1,013,170.57 |
| Budget Variance | -€36,414.78 |
| Target Achievement | 96.41% |
| Gross Profit | €484,939.47 |
| Gross Margin | 49.65% |
| Year-over-Year Growth | +2.24% |

### Key Business Findings

- Hungary recorded the largest negative budget variance of €51,778.67.
- Czechia partially offset the regional shortfall, exceeding its budget by €18,587.86.
- Volume effects accounted for approximately 91.7% of the regional revenue shortfall.
- Optical Chains represented the largest negative variance among customer segments.
- Regional sales increased year over year despite underperforming against budget.

### Management Recommendations

- Prioritize investigation of the Hungarian market.
- Review product availability, order fulfillment, and customer demand.
- Assess performance within the Optical Chains segment.
- Monitor whether the November sales decline is temporary or structural.

These recommendations represent investigation priorities rather than confirmed root causes.

## Sales Forecasting

Two forecasting methods were evaluated at country-product level:

- Three-month Moving Average
- Seasonal Naive

The evaluation used rolling-origin backtesting with a separate holdout period to reduce the risk of future data leakage.

### Forecast Accuracy

| Model | Model Selection WAPE |
|---|---:|
| Moving Average | 8.03% |
| Seasonal Naive | 4.41% |

The Seasonal Naive model was selected based on its lower WAPE.

Independent holdout results:

| Metric | Result |
|---|---:|
| WAPE | 6.08% |
| Forecast Bias | -3.14% |

Negative bias indicates historical underforecasting.

### Revenue Forecast

| Month | Forecast Revenue | Budget Revenue | Variance |
|---|---:|---:|---:|
| December 2026 | €911,230.49 | €959,528.05 | -€48,297.56 |
| January 2027 | €841,374.24 | €889,760.44 | -€48,386.20 |
| February 2027 | €809,800.28 | €865,545.38 | -€55,745.10 |
| **Total** | **€2,562,405.01** | **€2,714,833.87** | **-€152,428.86** |

The forecast indicates a potential three-month revenue shortfall of approximately 5.61% against budget.

The forecast should be treated as a baseline for commercial planning rather than a guaranteed outcome.

## Project Workflow

1. Synthetic data generation
2. ETL and data quality validation
3. Commercial financial calculations
4. Exploratory analysis and variance decomposition
5. Sales forecasting and backtesting
6. Automated Excel management reporting
7. Interactive Tableau dashboard

## Technologies & Tools

| Technology | Application |
|---|---|
| Python | Data processing, financial analysis, forecasting |
| pandas | Data transformation and aggregation |
| NumPy | Numerical calculations |
| Matplotlib | Analytical visualizations |
| Jupyter Notebook | Exploratory analysis and documentation |
| openpyxl | Automated Excel reporting |
| Tableau Public | Interactive business intelligence dashboard |
| unittest | Automated testing |
| Git & GitHub | Version control |

## Project Structure

```text
cee-commercial-performance/
├── data/
│   ├── raw/
│   ├── processed/
│   └── data_dictionary.md
├── src/
│   ├── generate_synthetic_data.py
│   ├── etl_pipeline.py
│   ├── commercial_finance.py
│   ├── sales_forecasting.py
│   ├── excel_reporting.py
│   ├── excel_formatting.py
│   └── excel_charts.py
├── notebooks/
│   ├── 01_commercial_performance.ipynb
│   └── 02_sales_forecasting.ipynb
├── reports/
├── tableau/
├── screenshots/
├── tests/
├── requirements.txt
└── README.md
```

## Project Deliverables

- [Commercial Performance Analysis](notebooks/01_commercial_performance.ipynb)
- [Sales Forecasting Analysis](notebooks/02_sales_forecasting.ipynb)
- [Excel Management Report](reports/monthly_management_report.xlsx)
- [Data Quality Report](reports/data_quality_report.csv)
- [Data Dictionary](data/data_dictionary.md)
- [Tableau Packaged Workbook](tableau/cee_commercial_performance.twbx)
- [Executive Summary](reports/executive_summary.md)

## Getting Started

Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run the pipeline from the project root:

```powershell
python -m src.generate_synthetic_data
python -m src.etl_pipeline
python -m src.commercial_finance
python -m src.sales_forecasting
python -m src.excel_reporting
```

## Testing & Data Quality

The project includes 22 automated tests covering:

- Data validation and merge integrity
- Commercial financial calculations
- Weighted gross margin
- Price-volume reconciliation
- Forecast accuracy metrics
- Future data leakage prevention
- Excel report generation

Run all tests:

```powershell
python -m unittest discover -s tests -v
```

## Limitations

- All data is synthetic and does not reflect real market conditions.
- Forecasting is based on historical sales patterns without external commercial drivers.
- Price-volume analysis uses an additive two-factor decomposition without a separate mix effect.
- Potential business root causes require additional operational evidence.

## Author

**Jan Zdaniewicz**

Commercial Analytics | Business Intelligence | FP&A | Data Analysis

## Disclaimer

This is an independent educational portfolio project based entirely on synthetic data. It does not represent actual CooperVision financial or commercial results and is not affiliated with the company.
