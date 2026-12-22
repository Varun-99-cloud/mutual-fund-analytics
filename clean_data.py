import glob
import os
import re
import pandas as pd

RAW_DIR = "data/raw"
OUT_DIR = "data/processed"
os.makedirs(OUT_DIR, exist_ok=True)


def find_dataset(suffix: str) -> str | None:
    matches = sorted(glob.glob(os.path.join(RAW_DIR, f"*{suffix}")))
    return matches[0] if matches else None


def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [re.sub(r"\s+", "_", c.strip().lower()) for c in df.columns]
    return df


def save_clean(df: pd.DataFrame, name: str) -> None:
    out_path = os.path.join(OUT_DIR, name)
    df.to_csv(out_path, index=False)
    print(f"[OK] {name}: {df.shape[0]} rows, {df.shape[1]} cols -> {out_path}")


def main() -> None:
    nav_path = find_dataset("02_nav_history.csv")
    if nav_path:
        nav = clean_columns(pd.read_csv(nav_path))
        before = len(nav)
        nav["date"] = pd.to_datetime(nav["date"], errors="coerce")
        nav["nav"] = pd.to_numeric(nav["nav"], errors="coerce")
        nav = nav.dropna(subset=["amfi_code", "date", "nav"]).drop_duplicates()
        nav = nav.sort_values(["amfi_code", "date"]).reset_index(drop=True)
        nav["nav"] = nav.groupby("amfi_code")["nav"].ffill()
        bad_nav = int((nav["nav"] <= 0).sum())
        nav = nav[nav["nav"] > 0].copy()
        nav["date"] = nav["date"].dt.strftime("%Y-%m-%d")
        print(f"[NAV] dropped/deduped: {before - len(nav)} | nav<=0 removed: {bad_nav}")
        save_clean(nav, "clean_nav_history.csv")

    tx_path = find_dataset("08_investor_transactions*.csv")
    if tx_path:
        tx = clean_columns(pd.read_csv(tx_path))
        before = len(tx)
        tx = tx.drop_duplicates()
        for c in [col for col in tx.columns if "date" in col]:
            tx[c] = pd.to_datetime(tx[c], errors="coerce").dt.strftime("%Y-%m-%d")
        if "transaction_type" in tx.columns:
            tx["transaction_type"] = (
                tx["transaction_type"]
                .astype(str)
                .str.strip()
                .str.title()
                .replace({"Sip": "SIP", "Lumpsum": "Lumpsum", "Redemption": "Redemption"})
            )
        if "kyc_status" in tx.columns:
            tx["kyc_status"] = tx["kyc_status"].astype(str).str.strip().str.title()
        for c in [col for col in tx.columns if "amount" in col]:
            tx[c] = pd.to_numeric(tx[c], errors="coerce")
            tx = tx[tx[c] > 0]
        print(f"[TX] source: {os.path.basename(tx_path)} | deduped: {before - len(tx)}")
        save_clean(tx, "clean_investor_transactions.csv")

    perf_path = find_dataset("07_scheme_performance.csv")
    if perf_path:
        perf = clean_columns(pd.read_csv(perf_path))
        numeric_cols = [
            c for c in perf.columns
            if any(k in c for k in ("return_", "alpha", "beta", "sharpe", "sortino", "std_dev", "drawdown", "aum", "expense_ratio"))
        ]
        for c in numeric_cols:
            perf[c] = pd.to_numeric(perf[c], errors="coerce")
        if "expense_ratio_pct" in perf.columns:
            out_of_range = perf[
                (perf["expense_ratio_pct"] < 0.1) | (perf["expense_ratio_pct"] > 2.5)
            ]
            perf["expense_ratio_flag"] = (
                (perf["expense_ratio_pct"] < 0.1) | (perf["expense_ratio_pct"] > 2.5)
            )
            print(f"[PERF] expense_ratio outside 0.1%-2.5%: {len(out_of_range)} rows flagged")
        save_clean(perf, "clean_scheme_performance.csv")

    handled = {p for p in (nav_path, tx_path, perf_path) if p}
    all_provided = sorted(
        p for p in glob.glob(os.path.join(RAW_DIR, "*.csv"))
        if re.match(r".*_[0-9]{2}_.*\.csv$", os.path.basename(p))
    )
    for path in all_provided:
        if path in handled:
            continue
        df = clean_columns(pd.read_csv(path)).drop_duplicates()
        for c in [col for col in df.columns if col == "date" or col.endswith("_date")]:
            df[c] = pd.to_datetime(df[c], errors="coerce").dt.strftime("%Y-%m-%d")
        clean_name = "clean_" + re.sub(r"^.*?_[0-9]{2}_", "", os.path.basename(path))
        save_clean(df, clean_name)


if __name__ == "__main__":
    main()
