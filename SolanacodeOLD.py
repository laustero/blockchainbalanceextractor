import requests
import csv
import os
from datetime import datetime

# =============================
# CONFIG
# =============================
HELIUS_API_KEY = "d8826430-1b6d-4825-9072-eb467344118d"
WALLET_ADDRESS = "6GTYrwStnattq8hE1XyWmNxQq731MoxzYFPmEKz68QHe"

RPC_URL = f"https://mainnet.helius-rpc.com/?api-key={HELIUS_API_KEY}"


# =============================
# GET SOL BALANCE
# =============================
def get_sol_balance():
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getBalance",
        "params": [WALLET_ADDRESS]
    }

    response = requests.post(RPC_URL, json=payload)
    response.raise_for_status()

    result = response.json()
    lamports = result["result"]["value"]

    return lamports / 1_000_000_000


# =============================
# GET SPL TOKEN BALANCES
# =============================
def get_spl_token_balances():
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getTokenAccountsByOwner",
        "params": [
            WALLET_ADDRESS,
            {"programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"},
            {"encoding": "jsonParsed"}
        ]
    }

    response = requests.post(RPC_URL, json=payload)
    response.raise_for_status()

    result = response.json()

    tokens = []

    for item in result["result"]["value"]:
        info = item["account"]["data"]["parsed"]["info"]
        token_amount = info["tokenAmount"]

        ui_amount = token_amount["uiAmount"]

        if ui_amount and ui_amount > 0:
            tokens.append({
                "mint": info["mint"],
                "amount": ui_amount,
                "decimals": token_amount["decimals"]
            })

    return tokens


# =============================
# EXPORT TO CSV
# =============================
def export_to_csv(sol_balance, spl_tokens):

    snapshot_time = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

    script_folder = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_folder, "solana_balances.csv")

    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "snapshot_time",
            "asset_type",
            "asset",
            "balance"
        ])

        # SOL balance
        writer.writerow([
            snapshot_time,
            "SOL",
            "SOL",
            sol_balance
        ])

        # SPL token balances
        for token in spl_tokens:
            writer.writerow([
                snapshot_time,
                "SPL",
                token["mint"],
                token["amount"]
            ])

    print(f"CSV saved successfully:")
    print(csv_path)


# =============================
# MAIN
# =============================
if __name__ == "__main__":

    try:
        sol_balance = get_sol_balance()
        spl_tokens = get_spl_token_balances()

        export_to_csv(sol_balance, spl_tokens)

        print(f"\nSOL Balance: {sol_balance:.9f} SOL")
        print(f"Tokens Found: {len(spl_tokens)}")

    except Exception as e:
        print(f"Error: {e}")
