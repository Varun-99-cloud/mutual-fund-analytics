# Data Dictionary — Mutual Fund Analytics (`bluestock_mf.db`)

## Pipeline Lineage
- **Raw:** `data/raw/` (10 provided AMFI/capstone CSVs + 6 `mfapi.in` NAV extracts)
- **Processed:** `data/processed/` (standardized column names, deduplicated, ISO dates, NAV forward-fill per scheme, expense-ratio flags)
- **Warehouse:** `bluestock_mf.db` (SQLite star schema loaded via SQLAlchemy)

## Star Schema Tables
| Table | Grain | Key Columns | Purpose |
| :--- | :--- | :--- | :--- |
| `dim_fund` | 1 row per scheme | `amfi_code` (PK), `fund_house`, `scheme_name`, `category`, `sub_category`, `expense_ratio_pct` | Fund master metadata |
| `dim_date` | 1 row per calendar date | `date_key` (PK), `year`, `month`, `day`, `quarter`, `month_name` | Time-intelligence dimension |
| `fact_nav` | 1 row per scheme-date | `amfi_code` (FK), `date_key` (FK), `nav` | Daily Net Asset Value series |
| `fact_transactions` | 1 row per transaction | `txn_id` (PK), `amfi_code` (FK), `txn_date`, `transaction_type`, `amount`, `kyc_status`, `investor_state` | Investor SIP, lumpsum, and redemption events |
| `fact_performance` | 1 row per scheme | `amfi_code` (PK/FK), `return_1yr_pct`, `return_3yr_pct`, `sharpe_ratio`, `aum_crore`, `expense_ratio_flag` | Risk, return, and AUM metrics |
| `fact_aum` | 1 row per fund house-date | `date_key`, `fund_house`, `aum_crore`, `num_schemes` | Fund-house AUM snapshots |
