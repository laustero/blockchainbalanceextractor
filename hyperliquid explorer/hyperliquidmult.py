import requests
import pandas as pd
from pathlib import Path
from datetime import datetime

# ==================================================
# CONFIGURATION
# ==================================================

SCRIPT_DIR = Path(__file__).parent

INPUT_CSV = SCRIPT_DIR / "hyperliquid_addresses.csv"

API_URL = "https://api.hyperliquid.xyz/info"

# ==================================================
# HELPER FUNCTION
# ==================================================

def hl_request(payload):
    response = requests.post(
        API_URL,
        json=payload,
        timeout=30
    )
    response.raise_for_status()
    return response.json()

# ==================================================
# CHECK INPUT FILE
# ==================================================

print(f"Looking for input file: {INPUT_CSV}")

if not INPUT_CSV.exists():
    raise FileNotFoundError(
        f"Input CSV not found:\n{INPUT_CSV}"
    )

# ==================================================
# LOAD INPUT CSV
# ==================================================

addresses_df = pd.read_csv(INPUT_CSV)

if "Address" not in addresses_df.columns:
    raise ValueError(
        "Input CSV must contain a column named 'Address'"
    )

# ==================================================
# TIMESTAMP
# ==================================================

run_timestamp = datetime.utcnow().strftime(
    "%Y-%m-%d %H:%M:%S UTC"
)

rows = []

# ==================================================
# PROCESS ADDRESSES
# ==================================================

for _, row in addresses_df.iterrows():

    address = str(row["Address"]).strip()

    print(f"Processing: {address}")

    # =============================================
    # SPOT BALANCES
    # =============================================

    try:

        spot_data = hl_request({
            "type": "spotClearinghouseState",
            "user": address
        })

        balances = spot_data.get("balances", [])

        for bal in balances:

            rows.append({
                "Run Timestamp": run_timestamp,
                "Address": address,
                "Section": "Spot",
                "Asset": bal.get("coin"),
                "Balance": bal.get("total"),
                "Additional Info": ""
            })

    except Exception as e:

        rows.append({
            "Run Timestamp": run_timestamp,
            "Address": address,
            "Section": "Error",
            "Asset": "Spot",
            "Balance": "",
            "Additional Info": str(e)
        })

    # =============================================
    # PERP ACCOUNT VALUE
    # =============================================

    try:

        perp_data = hl_request({
            "type": "clearinghouseState",
            "user": address
        })

        account_value = (
            perp_data
            .get("marginSummary", {})
            .get("accountValue", "")
        )

        rows.append({
            "Run Timestamp": run_timestamp,
            "Address": address,
            "Section": "Perp Summary",
            "Asset": "Account Value",
            "Balance": account_value,
            "Additional Info": ""
        })

    except Exception as e:

        rows.append({
            "Run Timestamp": run_timestamp,
            "Address": address,
            "Section": "Error",
            "Asset": "Perp",
            "Balance": "",
            "Additional Info": str(e)
        })

    # =============================================
    # STAKING SUMMARY
    # =============================================

    try:

        staking_data = hl_request({
            "type": "delegatorSummary",
            "user": address
        })

        rows.append({
            "Run Timestamp": run_timestamp,
            "Address": address,
            "Section": "Staking",
            "Asset": "Delegated",
            "Balance": staking_data.get("delegated", ""),
            "Additional Info": ""
        })

        rows.append({
            "Run Timestamp": run_timestamp,
            "Address": address,
            "Section": "Staking",
            "Asset": "Undelegated",
            "Balance": staking_data.get("undelegated", ""),
            "Additional Info": ""
        })

        rows.append({
            "Run Timestamp": run_timestamp,
            "Address": address,
            "Section": "Staking",
            "Asset": "Pending Withdrawal",
            "Balance": staking_data.get(
                "totalPendingWithdrawal",
                ""
            ),
            "Additional Info": (
                f"Pending Requests="
                f"{staking_data.get('nPendingWithdrawals', 0)}"
            )
        })

    except Exception as e:

        rows.append({
            "Run Timestamp": run_timestamp,
            "Address": address,
            "Section": "Error",
            "Asset": "Staking",
            "Balance": "",
            "Additional Info": str(e)
        })

    # =============================================
    # VALIDATOR DELEGATIONS
    # =============================================

    try:

        delegations = hl_request({
            "type": "delegations",
            "user": address
        })

        for delegation in delegations:

            validator = delegation.get(
                "validator",
                ""
            )

            amount = delegation.get(
                "amount",
                ""
            )

            locked_until = delegation.get(
                "lockedUntilTimestamp",
                ""
            )

            rows.append({
                "Run Timestamp": run_timestamp,
                "Address": address,
                "Section": "Delegation",
                "Asset": "Validator Stake",
                "Balance": amount,
                "Additional Info":
                    f"Validator={validator}; "
                    f"LockedUntil={locked_until}"
            })

    except Exception as e:

        rows.append({
            "Run Timestamp": run_timestamp,
            "Address": address,
            "Section": "Error",
            "Asset": "Delegations",
            "Balance": "",
            "Additional Info": str(e)
        })

# ==================================================
# EXPORT CSV
# ==================================================

output_file = (
    SCRIPT_DIR /
    f"hyperliquid_balances_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
)

df = pd.DataFrame(rows)

df.to_csv(output_file, index=False)

print()
print("=" * 60)
print("EXPORT COMPLETE")
print(f"Rows exported : {len(df)}")
print(f"Output file   : {output_file}")
print("=" * 60)