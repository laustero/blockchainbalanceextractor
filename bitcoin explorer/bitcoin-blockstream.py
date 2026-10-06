import requests
import csv
import os
from datetime import datetime

# ==================================================
# CONFIG
# ==================================================

INPUT_FILE = "bitcoin_addresses.csv"

BASE_URL = "https://blockstream.info/api/address"

# ==================================================
# GET ADDRESS INFO
# ==================================================

def get_btc_balance(address):

    url = f"{BASE_URL}/{address}"

    response = requests.get(url, timeout=30)

    response.raise_for_status()

    data = response.json()

    chain_stats = data.get("chain_stats", {})
    mempool_stats = data.get("mempool_stats", {})

    funded = (
        chain_stats.get("funded_txo_sum", 0)
        + mempool_stats.get("funded_txo_sum", 0)
    )

    spent = (
        chain_stats.get("spent_txo_sum", 0)
        + mempool_stats.get("spent_txo_sum", 0)
    )

    balance_sat = funded - spent

    balance_btc = balance_sat / 100_000_000

    total_received_btc = funded / 100_000_000

    total_sent_btc = spent / 100_000_000

    tx_count = (
        chain_stats.get("tx_count", 0)
        + mempool_stats.get("tx_count", 0)
    )

    return {
        "balance_btc": balance_btc,
        "total_received_btc": total_received_btc,
        "total_sent_btc": total_sent_btc,
        "tx_count": tx_count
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

            print(f"Processing: {address}")

            try:

                result = get_btc_balance(address)

                rows.append([
                    snapshot_time,
                    address,
                    result["balance_btc"],
                    result["total_received_btc"],
                    result["total_sent_btc"],
                    result["tx_count"],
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
            "total_received_btc",
            "total_sent_btc",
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