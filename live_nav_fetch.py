import os
import requests
import pandas as pd

OUTPUT_DIR = os.path.join("data", "raw")
os.makedirs(OUTPUT_DIR, exist_ok=True)

SCHEMES = {
    "hdfc_top_100_direct": "125497",
    "sbi_bluechip": "119551",
    "icici_bluechip": "120503",
    "nippon_large_cap": "118632",
    "axis_bluechip": "119092",
    "kotak_bluechip": "120841",
}

def fetch_and_save_nav(name: str, scheme_code: str) -> None:
    url = f"https://api.mfapi.in/mf/{scheme_code}"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    payload = response.json()

    meta = payload.get("meta", {})
    data = payload.get("data", [])

    if not data:
        print(f"[WARN] No NAV data returned for {name} ({scheme_code})")
        return

    df = pd.DataFrame(data)
    df["scheme_code"] = scheme_code
    df["scheme_name"] = meta.get("scheme_name", name)
    df["fund_house"] = meta.get("fund_house", "")

    out_path = os.path.join(OUTPUT_DIR, f"nav_{scheme_code}_{name}.csv")
    df.to_csv(out_path, index=False)
    print(f"[OK] Saved {len(df)} rows -> {out_path}")

if __name__ == "__main__":
    for name, code in SCHEMES.items():
        try:
            fetch_and_save_nav(name, code)
        except Exception as e:
            print(f"[ERROR] Failed for {name} ({code}): {e}")
