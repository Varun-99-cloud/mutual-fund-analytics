import os
import glob
import pandas as pd

RAW_DIR = os.path.join("data", "raw")

def inspect_all_csvs():
    csv_files = sorted(glob.glob(os.path.join(RAW_DIR, "*.csv")))
    if not csv_files:
        print(f"No CSV files found in {RAW_DIR}.")
        return {}

    tables = {}
    for path in csv_files:
        name = os.path.basename(path)
        df = pd.read_csv(path)
        tables[name] = df

        print("=" * 60)
        print(f"FILE: {name}")
        print(f"Shape: {df.shape}")
        print("\nData Types:")
        print(df.dtypes)
        print("\nMissing Values:")
        print(df.isna().sum())
        print("\nHead (first 3 rows):")
        print(df.head(3))
        print()

    return tables

def validate_fund_master_and_nav(tables: dict):
    master_key = next((k for k in tables if "fund_master" in k.lower()), None)
    nav_key = next((k for k in tables if "nav_history" in k.lower()), None)

    if not master_key or not nav_key:
        print("[INFO] fund_master or nav_history CSV not detected by name. Check filenames in data/raw.")
        return

    fund_master = tables[master_key]
    nav_history = tables[nav_key]

    print("=" * 60)
    print("FUND MASTER SUMMARY")
    for col in ["fund_house", "category", "sub_category", "risk_grade"]:
        if col in fund_master.columns:
            print(f"Unique {col} ({fund_master[col].nunique()}): {fund_master[col].dropna().unique()[:10]}")

    code_col_master = next((c for c in fund_master.columns if "amfi" in c.lower() or "scheme_code" in c.lower()), None)
    code_col_nav = next((c for c in nav_history.columns if "amfi" in c.lower() or "scheme_code" in c.lower()), None)

    if code_col_master and code_col_nav:
        master_codes = set(fund_master[code_col_master].dropna().astype(str))
        nav_codes = set(nav_history[code_col_nav].dropna().astype(str))
        missing = master_codes - nav_codes
        print(f"\nAMFI Validation: {len(master_codes)} in fund_master | {len(missing)} missing in nav_history")
        if missing:
            print("Missing codes sample:", list(missing)[:10])
    else:
        print("[WARN] Could not auto-detect AMFI/scheme_code columns. Share column names to adjust.")

if __name__ == "__main__":
    loaded_tables = inspect_all_csvs()
    validate_fund_master_and_nav(loaded_tables)
