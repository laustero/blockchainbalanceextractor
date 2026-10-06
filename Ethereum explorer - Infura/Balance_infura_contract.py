from web3 import Web3
from datetime import datetime
import csv
import os

# =====================================================
# CONFIG
# =====================================================

INFURA_URL = "https://mainnet.infura.io/v3/8404787cab6e440396f0f1a2cc49fd69"

# =====================================================
# CONNECT
# =====================================================

w3 = Web3(Web3.HTTPProvider(INFURA_URL))

if not w3.is_connected():
    raise Exception("Unable to connect to Infura.")

print("Connected to Ethereum")

# =====================================================
# PATHS
# =====================================================

SCRIPT_FOLDER = os.path.dirname(os.path.abspath(__file__))

WALLETS_FILE = os.path.join(
    SCRIPT_FOLDER,
    "wallets.csv"
)

CONTRACTS_FILE = os.path.join(
    SCRIPT_FOLDER,
    "contracts.csv"
)

BLOCKS_FILE = os.path.join(
    SCRIPT_FOLDER,
    "blocks.csv"
)

OUTPUT_FILE = os.path.join(
    SCRIPT_FOLDER,
    "ethereum_balances.csv"
)

# =====================================================
# ERC20 ABI
# =====================================================

ERC20_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "", "type": "uint256"}],
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "symbol",
        "outputs": [{"name": "", "type": "string"}],
        "type": "function"
    }
]

# =====================================================
# LOAD WALLETS
# =====================================================

wallets = []

with open(WALLETS_FILE, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    for row in reader:
        wallet = row["wallet_address"].strip()

        if wallet:
            wallets.append(
                Web3.to_checksum_address(wallet)
            )

print(f"Loaded {len(wallets)} wallets")

# =====================================================
# LOAD CONTRACTS
# =====================================================

tokens = []

with open(CONTRACTS_FILE, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    for row in reader:

        symbol = row["symbol"].strip()
        contract_address = row["contract_address"].strip()

        tokens.append({
            "symbol": symbol,
            "address": contract_address
        })

print(f"Loaded {len(tokens)} token contracts")

# =====================================================
# LOAD BLOCKS
# =====================================================

blocks = []

with open(BLOCKS_FILE, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    for row in reader:

        block_number = int(row["block_number"])

        blocks.append(block_number)

print(f"Loaded {len(blocks)} blocks")

# =====================================================
# EXTRACT BALANCES
# =====================================================

snapshot_time = datetime.utcnow().strftime(
    "%Y-%m-%d %H:%M:%S UTC"
)

results = []

for block_number in blocks:

    print(f"\nProcessing Block {block_number}")

    for wallet in wallets:

        print(f"Wallet: {wallet}")

        # ==========================================
        # ETH BALANCE
        # ==========================================

        try:

            eth_balance = w3.eth.get_balance(
                wallet,
                block_identifier=block_number
            )

            eth_balance = float(
                w3.from_wei(
                    eth_balance,
                    "ether"
                )
            )

            results.append({
                "snapshot_time": snapshot_time,
                "block_number": block_number,
                "wallet_address": wallet,
                "asset": "ETH",
                "contract_address": "",
                "balance": eth_balance
            })

        except Exception as e:

            print(
                f"ETH Error ({wallet}): {e}"
            )

        # ==========================================
        # ERC20 TOKENS
        # ==========================================

        for token in tokens:

            try:

                contract = w3.eth.contract(
                    address=Web3.to_checksum_address(
                        token["address"]
                    ),
                    abi=ERC20_ABI
                )

                raw_balance = (
                    contract.functions.balanceOf(
                        wallet
                    ).call(
                        block_identifier=block_number
                    )
                )

                try:
                    decimals = (
                        contract.functions.decimals()
                        .call()
                    )
                except:
                    decimals = 18

                try:
                    symbol = (
                        contract.functions.symbol()
                        .call()
                    )
                except:
                    symbol = token["symbol"]

                balance = (
                    raw_balance /
                    (10 ** decimals)
                )

                if balance > 0:

                    results.append({
                        "snapshot_time": snapshot_time,
                        "block_number": block_number,
                        "wallet_address": wallet,
                        "asset": symbol,
                        "contract_address": token["address"],
                        "balance": balance
                    })

                    print(
                        f"{symbol}: {balance}"
                    )

            except Exception as e:

                print(
                    f"{token['symbol']} Error: {e}"
                )

# =====================================================
# SAVE RESULTS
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
            "snapshot_time",
            "block_number",
            "wallet_address",
            "asset",
            "contract_address",
            "balance"
        ]
    )

    writer.writeheader()

    for row in results:
        writer.writerow(row)

print("\n===================================")
print("Extraction Complete")
print(f"Output saved to:")
print(OUTPUT_FILE)
print("===================================")