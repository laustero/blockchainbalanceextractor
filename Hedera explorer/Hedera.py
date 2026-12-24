import csv
import os
import requests
import pandas as pd
from time import sleep

# Get the folder where this script is located
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Input and output files
INPUT_FILE = os.path.join(SCRIPT_DIR, "wallets.csv")
OUTPUT_FILE = os.path.join(SCRIPT_DIR, "hedera_balances.csv")

# Hedera Mirror Node
MIRROR_NODE = "https://mainnet-public.mirrornode.hedera.com"

results = []

print(f"Reading: {INPUT_FILE}")

with open(INPUT_FILE, newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    for row in reader:
        account = row["wallet"].strip()

        try:
            url = f"{MIRROR_NODE}/api/v1/accounts/{account}"

            response = requests.get(url, timeout=30)
            response.raise_for_status()

            data = response.json()

            # Balance returned in tinybars
            balance_tinybars = data.get("balance", {}).get("balance", 0)
            balance_hbar = balance_tinybars / 100_000_000

            results.append({
                "wallet": account,
                "balance_hbar": balance_hbar
            })

            print(f"{account} -> {balance_hbar:,.8f} HBAR")

        except Exception as e:
            print(f"ERROR: {account} -> {e}")

            results.append({
                "wallet": account,
                "balance_hbar": "ERROR"
            })

        sleep(0.1)

# Save results
df = pd.DataFrame(results)
df.to_csv(OUTPUT_FILE, index=False)

print("\nDone.")
print(f"Results saved to:")
print(OUTPUT_FILE)