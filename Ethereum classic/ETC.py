from web3 import Web3
import csv
import os

# =====================================================
# CONFIGURATION
# =====================================================

RPC_URL = "https://shared.eu-central-1.getblock.io/23ba9865bd6d4005bdde562156adfe6a"

SCRIPT_FOLDER = os.path.dirname(
    os.path.abspath(__file__)
)

INPUT_FILE = os.path.join(
    SCRIPT_FOLDER,
    "wallets.csv"
)

OUTPUT_FILE = os.path.join(
    SCRIPT_FOLDER,
    "etc_current_balances.csv"
)

# =====================================================
# CONNECT
# =====================================================

w3 = Web3(
    Web3.HTTPProvider(RPC_URL)
)

if not w3.is_connected():
    raise Exception(
        "Unable to connect to ETC RPC"
    )

print("Connected to Ethereum Classic")

# =====================================================
# PROCESS
# =====================================================

results = []

with open(
    INPUT_FILE,
    "r",
    encoding="utf-8-sig"
) as f:

    reader = csv.DictReader(f)

    for row in reader:

        wallet = row["wallet"].strip()

        try:

            balance_wei = w3.eth.get_balance(
                wallet
            )

            balance_etc = float(
                w3.from_wei(
                    balance_wei,
                    "ether"
                )
            )

            print(
                f"{wallet}: "
                f"{balance_etc:,.6f} ETC"
            )

            results.append({
                "wallet": wallet,
                "balance_etc": balance_etc
            })

        except Exception as e:

            print(
                f"Error: {wallet}"
            )

            results.append({
                "wallet": wallet,
                "balance_etc": "ERROR"
            })

# =====================================================
# SAVE
# =====================================================

with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=[
            "wallet",
            "balance_etc"
        ]
    )

    writer.writeheader()
    writer.writerows(results)

print("")
print("Completed")
print(f"Output: {OUTPUT_FILE}")