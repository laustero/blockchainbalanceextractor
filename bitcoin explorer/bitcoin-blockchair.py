import requests
import csv
import os
from datetime import datetime

# ==================================================
# CONFIG
# ==================================================

INPUT_FILE = "bitcoin_addresses.csv"

BASE_URL = "https://api.blockchair.com/bitcoin/dashboards/address"

# ==================================================
# GET ADDRESS DATA
# ==================================================

def get_address_data(address):

    url = f"{BASE_URL}/{address}"

    response = requests.get(
        url,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    address_data = data["data"][address]["address"]

    sat_balance = address_data["balance"]

    balance_btc = sat_balance / 100_000_000

    received_btc = (
        address_data["received"]
        / 100_000_000
    )

    spent_btc = (
        address_data["spent"]
        / 100_000_000
    )

    transaction_count = (
        address_data["transaction_count"]
    )

    return {
        "balance_btc": balance_btc,
        "received_btc": received_btc,
        "spent_btc": spent_btc,
        "transaction_count": transaction_count
    }

# ==================================================
# MAIN
# ==================================================

def main():

    script_folder = os.path.dirname(
        os.path.abspath(__file__)
    )

    input_path = os.path.join(
        script_folder,
        INPUT_FILE
    )

    output_path = os.path.join(
        script_folder,
        f"bitcoin_balances_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    )

    if not os.path.exists(input_path):

        raise FileNotFoundError(
            f"Input file not found:\n{input_path}"
        )

    rows = []

    snapshot_time = datetime.utcnow().strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )

    with open(
        input_path,
        "r",
        encoding="utf-8"
    ) as infile:

        reader = csv.DictReader(infile)

        for row in reader:

            address = row["Address"].strip()

            print(f"Processing {address}")

            try:

                result = get_address_data(address)

                rows.append([
                    snapshot_time,
                    address,
                    result["balance_btc"],
                    result["received_btc"],
                    result["spent_btc"],
                    result["transaction_count"],
                    "Success"
                ])

            except Exception as e:

                rows.append([
                    snapshot_time,
                    address,
                    "",
                    "",
                    "",
                    "",
                    str(e)
                ])

    with open(
        output_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as outfile:

        writer = csv.writer(outfile)

        writer.writerow([
            "snapshot_time",
            "address",
            "balance_btc",
            "received_btc",
            "spent_btc",
            "transaction_count",
            "status"
        ])

        writer.writerows(rows)

    print()
    print("=" * 60)
    print("EXPORT COMPLETE")
    print(output_path)
    print("=" * 60)

# ==================================================
# RUN
# ==================================================

if __name__ == "__main__":
    main()