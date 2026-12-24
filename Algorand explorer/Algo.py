import csv
import requests
import os

SCRIPT_FOLDER = os.path.dirname(
    os.path.abspath(__file__)
)

INPUT_FILE = os.path.join(
    SCRIPT_FOLDER,
    "wallets.csv"
)

OUTPUT_FILE = os.path.join(
    SCRIPT_FOLDER,
    "algorand_current_balances.csv"
)

results = []

with open(
    INPUT_FILE,
    "r",
    encoding="utf-8-sig"
) as f:

    reader = csv.DictReader(f)

    for row in reader:

        wallet = row["wallet"].strip()

        url = (
            "https://mainnet-idx.algonode.cloud"
            f"/v2/accounts/{wallet}"
        )

        try:

            r = requests.get(
                url,
                timeout=30
            )

            data = r.json()

            balance = (
                data["account"]["amount"]
                / 1_000_000
            )

            results.append({
                "wallet": wallet,
                "balance_algo": balance
            })

            print(
                wallet,
                balance
            )

        except Exception:

            results.append({
                "wallet": wallet,
                "balance_algo": "ERROR"
            })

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
            "balance_algo"
        ]
    )

    writer.writeheader()
    writer.writerows(results)

print(
    f"Output: {OUTPUT_FILE}"
)