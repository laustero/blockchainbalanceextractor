import requests

# =============================
# CONFIG
# =============================
HELIUS_API_KEY = "d8826430-1b6d-4825-9072-eb467344118d"
WALLET_ADDRESS = "6GTYrwStnattq8hE1XyWmNxQq731MoxzYFPmEKz68QHe"

RPC_URL = f"https://mainnet.helius-rpc.com/?api-key=d8826430-1b6d-4825-9072-eb467344118d"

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
    return lamports / 1_000_000_000  # Convert to SOL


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
# MAIN
# =============================
if __name__ == "__main__":
    sol_balance = get_sol_balance()
    spl_tokens = get_spl_token_balances()

    print(f"\n✅ SOL Balance: {sol_balance:.9f} SOL")

    if spl_tokens:
        print("\n✅ SPL Token Balances:")
        for t in spl_tokens:
            print(f"- Mint: {t['mint']} | Amount: {t['amount']}")
    else:
        print("\n⚠️ No SPL tokens found.")
