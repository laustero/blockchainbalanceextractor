from web3 import Web3
from datetime import datetime
import csv
import os

# =====================================================
# CONFIG
# =====================================================

INFURA_URL = "https://arbitrum-mainnet.infura.io/v3/8404787cab6e440396f0f1a2cc49fd69"

# =====================================================
# CONNECT
# =====================================================

w3 = Web3(Web3.HTTPProvider(INFURA_URL))

if not w3.is_connected():
    raise Exception("Unable to connect to Arbitrum")

print("Connected to Arbitrum")
print(f"Latest Arbitrum Block: {w3.eth.block_number}")

# =====================================================
# SCRIPT FOLDER
# =====================================================

SCRIPT_FOLDER = os.path.dirname(os.path.abspath(__file__))

print(f"\nScript Folder:")
print(SCRIPT_FOLDER)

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
    "arbitrum_balances.csv"
)

print("\nFile Check:")
print(f"Wallets CSV:   {os.path.exists(WALLETS_FILE)}")
print(f"Contracts CSV: {os.path.exists(CONTRACTS_FILE)}")
print(f"Blocks CSV:    {os.path.exists(BLOCKS_FILE)}")

if not os.path.exists(WALLETS_FILE):
    raise FileNotFoundError(WALLETS_FILE)

if not os.path.exists(CONTRACTS_FILE):
    raise FileNotFoundError(CONTRACTS_FILE)

if not os.path.exists(BLOCKS_FILE):
    raise FileNotFoundError(BLOCKS_FILE)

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

        address = row["wallet_address"].strip()

        if address:

            wallets.append(
                Web3.to_checksum_address(address)
            )

print(f"\nLoaded {len(wallets)} wallet(s)")

# =====================================================
# LOAD CONTRACTS
# =====================================================

contracts = []

with open(CONTRACTS_FILE, "r", encoding="utf-8-sig") as f:

    reader = csv.DictReader(f)

    for row in reader:

        symbol = row["symbol"].strip()
        address = row["contract_address"].strip()

        if address:

            contracts.append({
                "symbol": symbol,
                "address": address
            })

print(f"Loaded {len(contracts)} contract(s)")

# =====================================================
# LOAD BLOCKS
# =====================================================

blocks = []

with open(BLOCKS_FILE, "r", encoding="utf-8-sig") as f:

    reader = csv.DictReader(f)

    for row in reader:

        block_number = row["block_number"].strip()

        if block_number:
            blocks.append(int(block_number))

print(f"Loaded {len(blocks)} block(s)")

# =====================================================
# PROCESS
# =====================================================

results = []

snapshot_time = datetime.utcnow().strftime(
    "%Y-%m-%d %H:%M:%S UTC"
)

for block_number in blocks:

    print(f"\nProcessing Block {block_number}")

    try:

        block = w3.eth.get_block(block_number)
        print(f"Block Found: {block.number}")

    except Exception as e:

        print(f"Block Error: {e}")
        continue

    for wallet in wallets:

        print(f"\nWallet: {wallet}")

        # =======================================
        # ETH
        # =======================================

        try:

            raw_eth = w3.eth.get_balance(
                wallet,
                block_identifier=block_number
            )

            eth_balance = float(
                w3.from_wei(raw_eth, "ether")
            )

            results.append({
                "snapshot_time": snapshot_time,
                "block_number": block_number,
                "wallet_address": wallet,
                "asset": "ETH",
                "contract_address": "",
                "balance": eth_balance
            })

            print(f"ETH: {eth_balance}")

        except Exception as e:

            print(f"ETH Error: {e}")

        # =======================================
        # TOKENS
        # =======================================

        for token in contracts:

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
                    decimals = contract.functions.decimals().call()
                except:
                    decimals = 18

                balance = raw_balance / (
                    10 ** decimals
                )

                if balance > 0:

                    print(
                        f"{token['symbol']}: {balance}"
                    )

                    results.append({
                        "snapshot_time": snapshot_time,
                        "block_number": block_number,
                        "wallet_address": wallet,
                        "asset": token["symbol"],
                        "contract_address": token["address"],
                        "balance": balance
                    })

            except Exception as e:

                print(
                    f"{token['symbol']} Error: {e}"
                )

# =====================================================
# SAVE CSV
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
    writer.writerows(results)

print("\n================================================")
print("COMPLETE")
print(f"Records Written: {len(results)}")
print(f"CSV Saved To:")
print(OUTPUT_FILE)
print("================================================")