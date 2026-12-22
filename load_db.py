import glob
import os
import sqlite3
import pandas as pd
from sqlalchemy import create_engine

PROCESSED_DIR = "data/processed"
DB_PATH = "bluestock_mf.db"
SCHEMA_PATH = "sql/schema.sql"


def find_processed(suffix: str) -> str | None:
    matches = sorted(glob.glob(os.path.join(PROCESSED_DIR, f"*{suffix}")))
    return matches[0] if matches else None


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()

    engine = create_engine(f"sqlite:///{DB_PATH}")
    counts = []

    fm_path = find_processed("fund_master.csv")
    if fm_path:
        fm = pd.read_csv(fm_path).drop_duplicates(subset=["amfi_code"])
        cols = [c for c in [
            "amfi_code", "fund_house", "scheme_name", "category", "sub_category",
            "plan", "launch_date", "benchmark", "expense_ratio_pct", "exit_load_pct",
            "min_sip_amount", "min_lumpsum_amount", "fund_manager", "risk_category",
            "sebi_category_code"
        ] if c in fm.columns]
        fm[cols].to_sql("dim_fund", engine, if_exists="replace", index=False)
        counts.append(("dim_fund", len(fm)))

    nav_path = find_processed("nav_history.csv")
    if nav_path:
        nav = pd.read_csv(nav_path)
        nav["date_key"] = pd.to_datetime(nav["date"]).dt.strftime("%Y-%m-%d")
        dates = pd.DataFrame({"dt": pd.to_datetime(nav["date_key"].unique())})
        dim_date = pd.DataFrame({
            "date_key": dates["dt"].dt.strftime("%Y-%m-%d"),
            "year": dates["dt"].dt.year,
            "month": dates["dt"].dt.month,
            "day": dates["dt"].dt.day,
            "quarter": dates["dt"].dt.quarter,
            "month_name": dates["dt"].dt.month_name(),
        }).sort_values("date_key")
        dim_date.to_sql("dim_date", engine, if_exists="replace", index=False)
        counts.append(("dim_date", len(dim_date)))

        fact_nav = nav[["amfi_code", "date_key", "nav"]].copy()
        fact_nav.to_sql("fact_nav", engine, if_exists="replace", index=False)
        counts.append(("fact_nav", len(fact_nav)))

    perf_path = find_processed("scheme_performance.csv")
    if perf_path:
        perf = pd.read_csv(perf_path).drop_duplicates(subset=["amfi_code"])
        cols = [c for c in [
            "amfi_code", "return_1yr_pct", "return_3yr_pct", "return_5yr_pct",
            "benchmark_3yr_pct", "alpha", "beta", "sharpe_ratio", "sortino_ratio",
            "std_dev_ann_pct", "max_drawdown_pct", "aum_crore", "expense_ratio_pct",
            "expense_ratio_flag", "morningstar_rating", "risk_grade"
        ] if c in perf.columns]
        perf[cols].to_sql("fact_performance", engine, if_exists="replace", index=False)
        counts.append(("fact_performance", len(perf)))

    tx_path = find_processed("investor_transactions.csv")
    if tx_path:
        tx = pd.read_csv(tx_path)
        rename_map = {}
        for cand, target in [
            ("transaction_id", "txn_id"),
            ("date", "txn_date"),
            ("transaction_date", "txn_date"),
            ("state", "investor_state"),
            ("nav", "nav_at_txn"),
        ]:
            if cand in tx.columns and target not in tx.columns:
                rename_map[cand] = target
        tx = tx.rename(columns=rename_map)
        keep = [c for c in [
            "txn_id", "amfi_code", "txn_date", "transaction_type",
            "amount", "units", "nav_at_txn", "kyc_status", "investor_state"
        ] if c in tx.columns]
        tx[keep].to_sql("fact_transactions", engine, if_exists="replace", index=False)
        counts.append(("fact_transactions", len(tx)))

    aum_path = find_processed("aum_by_fund_house.csv")
    if aum_path:
        aum = pd.read_csv(aum_path).rename(columns={"date": "date_key"})
        keep = [c for c in ["date_key", "fund_house", "aum_lakh_crore", "aum_crore", "num_schemes"] if c in aum.columns]
        aum[keep].to_sql("fact_aum", engine, if_exists="replace", index=False)
        counts.append(("fact_aum", len(aum)))

    for p in sorted(glob.glob(os.path.join(PROCESSED_DIR, "clean_*.csv"))):
        tname = os.path.basename(p).replace("clean_", "").replace(".csv", "")
        if tname in {"fund_master", "nav_history", "scheme_performance", "investor_transactions", "aum_by_fund_house"}:
            continue
        df = pd.read_csv(p)
        df.to_sql(tname, engine, if_exists="replace", index=False)
        counts.append((tname, len(df)))

    print("Table row counts in bluestock_mf.db:")
    for name, n in counts:
        print(f"  - {name}: {n}")


if __name__ == "__main__":
    main()
