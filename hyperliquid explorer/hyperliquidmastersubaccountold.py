import requests
import pandas as pd
from pathlib import Path
from datetime import datetime

# ==================================================
# CONFIGURATION
# ==================================================

MASTER_ADDRESS = "0xd911e53d53b663972254e086450fd6198a25961e"

API_URL = "https://api.hyperliquid.xyz/info"

# ==================================================
# HELPER
# ==================================================

def hl_request(payload):
    r = requests.post(API_URL, json=payload)
    r.raise_for_status()
    return r.json()

# ==================================================
# TIMESTAMP
# ==================================================

run_time = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

rows = []

# ==================================================
# MASTER ACCOUNT - SPOT BALANCES
# ==================================================

try:
    spot_data = hl_request({
        "type": "spotClearinghouseState",
        "user": MASTER_ADDRESS
    })

    for bal in spot_data.get("balances", []):
        rows.append({
            "Run Timestamp": run_time,
            "Account Type": "Master",
            "Account Name": "Master Account",
            "Address": MASTER_ADDRESS,
            "Section": "Spot",
            "Asset": bal.get("coin"),
            "Balance": bal.get("total"),
            "Account Value": ""
        })

except Exception as e:
    print(f"Master Spot Error: {e}")

# ==================================================
# MASTER ACCOUNT - PERPS
# ==================================================

try:
    perp_data = hl_request({
        "type": "clearinghouseState",
        "user": MASTER_ADDRESS
    })

    account_value = perp_data.get(
        "marginSummary", {}
    ).get(
        "accountValue",
        ""
    )

    rows.append({
        "Run Timestamp": run_time,
        "Account Type": "Master",
        "Account Name": "Master Account",
        "Address": MASTER_ADDRESS,
        "Section": "Perp Summary",
        "Asset": "Account Value",
        "Balance": "",
        "Account Value": account_value
    })

except Exception as e:
    print(f"Master Perp Error: {e}")

# ==================================================
# SUBACCOUNTS
# ==================================================

try:

    subaccounts = hl_request({
        "type": "subAccounts",
        "user": MASTER_ADDRESS
    })

    if subaccounts:

        for acct in subaccounts:

            account_name = acct.get("name", "Unnamed")
            account_address = acct.get("address", "")

            # ------------------------------
            # Spot balances
            # ------------------------------

            spot_state = acct.get("spotState", {})
            balances = spot_state.get("balances", [])

            if balances:

                for bal in balances:

                    rows.append({
                        "Run Timestamp": run_time,
                        "Account Type": "Subaccount",
                        "Account Name": account_name,
                        "Address": account_address,
                        "Section": "Spot",
                        "Asset": bal.get("coin"),
                        "Balance": bal.get("total"),
                        "Account Value": ""
                    })

            # ------------------------------
            # Perp summary
            # ------------------------------

            perp_state = acct.get("clearinghouseState", {})

            account_value = (
                perp_state
                .get("marginSummary", {})
                .get("accountValue", "")
            )

            if account_value != "":

                rows.append({
                    "Run Timestamp": run_time,
                    "Account Type": "Subaccount",
                    "Account Name": account_name,
                    "Address": account_address,
                    "Section": "Perp Summary",
                    "Asset": "Account Value",
                    "Balance": "",
                    "Account Value": account_value
                })

except Exception as e:
    print(f"Subaccount Error: {e}")

# ==================================================
# SAVE CSV
# ==================================================

df = pd.DataFrame(rows)

output_file = Path(__file__).parent / "hyperliquid_balance_snapshot.csv"

df.to_csv(output_file, index=False)

print()
print("=" * 60)
print(f"Rows exported : {len(df)}")
print(f"Saved to      : {output_file}")
print("=" * 60)
print()

print(df.head())