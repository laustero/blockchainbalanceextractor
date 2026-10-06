import requests
import csv
import os
from datetime import datetime

# =============================
# CONFIG
# =============================

HELIUS_API_KEY = "d8826430-1b6d-4825-9072-eb467344118d"

RPC_URL = f"https://mainnet.helius-rpc.com/?api-key={HELIUS_API_KEY}"

INPUT_CSV = "solana_addresses.csv"

# =============================
# RPC HELPER
# =============================

def rpc_call(payload):

    response = requests.post(
        RPC_URL,
        json=payload,
        timeout=30
    )

    response.raise_for_status()

    return response.json()

# =============================
# GET SOL BALANCE
# =============================

def get_sol_balance(wallet_address):

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getBalance",
        "params": [wallet_address]
    }

    result = rpc_call(payload)

    lamports = result["result"]["value"]

    return lamports / 1_000_000_000

# =============================
# GET SPL TOKENS
# =============================

def get_spl_token_balances(wallet_address):

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getTokenAccountsByOwner",
        "params": [
            wallet_address,
            {
                "programId":
                "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
            },
            {
                "encoding": "jsonParsed"
            }
        ]
    }

    result = rpc_call(payload)

    tokens = []

    for item in result["result"]["value"]:

        try:

            info = item["account"]["data"]["parsed"]["info"]

            token_amount = info["tokenAmount"]

            amount = token_amount["uiAmount"]

            if amount and amount > 0:

                tokens.append({
                    "mint": info["mint"],
                    "amount": amount,
                    "decimals": token_amount["decimals"]
                })

        except Exception:
            pass

    return tokens

# =============================
# GET STAKE ACCOUNTS
# =============================

def get_stake_accounts(wallet_address):

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getProgramAccounts",
        "params": [
            "Stake11111111111111111111111111111111111111",
            {
                "encoding": "jsonParsed",
                "filters": [
                    {
                        "memcmp": {
                            "offset": 44,
                            "bytes": wallet_address
                        }
                    }
                ]
            }
        ]
    }

    result = rpc_call(payload)

    stake_accounts = []

    for account in result.get("result", []):

        try:

            pubkey = account["pubkey"]

            parsed_data = account["account"]["data"]["parsed"]

            info = parsed_data["info"]

            delegation = (
                info
                .get("stake", {})
                .get("delegation", {})
            )

            delegated_lamports = delegation.get(
                "stake",
                0
            )

            delegated_sol = (
                delegated_lamports / 1_000_000_000
            )

            validator = delegation.get(
                "voter",
                ""
            )

            activation_epoch = delegation.get(
                "activationEpoch",
                ""
            )

            stake_accounts.append({
                "stake_account": pubkey,
                "delegated_sol": delegated_sol,
                "validator": validator,
                "activation_epoch": activation_epoch
            })

        except Exception:
            pass

    return stake_accounts

# =============================
# MAIN
# =============================

def main():

    script_folder = os.path.dirname(
        os.path.abspath(__file__)
    )

    input_file = os.path.join(
        script_folder,
        INPUT_CSV
    )

    output_file = os.path.join(
        script_folder,
        f"solana_balances_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
    )

    if not os.path.exists(input_file):

        raise FileNotFoundError(
            f"Input file not found:\n{input_file}"
        )

    snapshot_time = datetime.utcnow().strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )

    with open(
        input_file,
        "r",
        encoding="utf-8"
    ) as infile:

        reader = csv.DictReader(infile)

        rows = []

        for row in reader:

            wallet = row["Address"].strip()

            print(f"Processing {wallet}")

            # -------------------------
            # SOL
            # -------------------------

            try:

                sol_balance = get_sol_balance(wallet)

                rows.append([
                    snapshot_time,
                    wallet,
                    "SOL",
                    "SOL",
                    sol_balance,
                    "",
                    ""
                ])

            except Exception as e:

                rows.append([
                    snapshot_time,
                    wallet,
                    "ERROR",
                    "SOL",
                    "",
                    "",
                    str(e)
                ])

            # -------------------------
            # SPL TOKENS
            # -------------------------

            try:

                tokens = get_spl_token_balances(wallet)

                for token in tokens:

                    rows.append([
                        snapshot_time,
                        wallet,
                        "SPL",
                        token["mint"],
                        token["amount"],
                        "",
                        ""
                    ])

            except Exception as e:

                rows.append([
                    snapshot_time,
                    wallet,
                    "ERROR",
                    "SPL",
                    "",
                    "",
                    str(e)
                ])

            # -------------------------
            # STAKED / DELEGATED SOL
            # -------------------------

            try:

                stake_accounts = get_stake_accounts(
                    wallet
                )

                total_delegated = 0

                for stake in stake_accounts:

                    total_delegated += stake[
                        "delegated_sol"
                    ]

                    rows.append([
                        snapshot_time,
                        wallet,
                        "STAKED_SOL",
                        stake["stake_account"],
                        stake["delegated_sol"],
                        stake["validator"],
                        stake["activation_epoch"]
                    ])

                rows.append([
                    snapshot_time,
                    wallet,
                    "SUMMARY",
                    "TOTAL_DELEGATED_SOL",
                    total_delegated,
                    "",
                    ""
                ])

            except Exception as e:

                rows.append([
                    snapshot_time,
                    wallet,
                    "ERROR",
                    "STAKE",
                    "",
                    "",
                    str(e)
                ])

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as outfile:

        writer = csv.writer(outfile)

        writer.writerow([
            "snapshot_time",
            "wallet",
            "asset_type",
            "asset",
            "balance",
            "validator",
            "activation_epoch"
        ])

        writer.writerows(rows)

    print()
    print("=" * 60)
    print("EXPORT COMPLETE")
    print(output_file)
    print("=" * 60)

# =============================
# RUN
# =============================

if __name__ == "__main__":

    main()