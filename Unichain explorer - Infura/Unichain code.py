from web3 import Web3
import csv
import os

# =============================
# CONFIGURATION
# =============================

UNICHAIN_RPC = "https://unichain-mainnet.infura.io/v3/8404787cab6e440396f0f1a2cc49fd69"

# =============================
# CONNECT
# =============================

w3 = Web3(Web3.HTTPProvider(UNICHAIN_RPC))

if not w3.is_connected():
    raise RuntimeError("Could not connect to Unichain RPC")

print("Connected to Unichain")

# =============================
# FILES
# =============================

SCRIPT_FOLDER = os.path.dirname(os.path.abspath(__file__))

WALLETS_FILE = os.path.join(SCRIPT_FOLDER, "wallets.csv")
CONTRACTS_FILE = os.path.join(SCRIPT_FOLDER, "contracts.csv")
BLOCKS_FILE = os.path.join(SCRIPT_FOLDER, "blocks.csv")

# =============================
# LOAD WALLETS
# =============================

wallets = []

with open(WALLETS_FILE, newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    for row in reader:
        wallets.append(
            w3.to_checksum_address(
                row["wallet"].strip()
            )
        )

# =============================
# LOAD CONTRACTS
# =============================

contracts = []

with open(CONTRACTS_FILE, newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    for row in reader:
        contracts.append(
            {
                "token": row["token"].strip(),
                "contract": w3.to_checksum_address(
                    row["contract"].strip()
                )
            }
        )

# =============================
# LOAD BLOCKS
# =============================

blocks = []

with open(BLOCKS_FILE, newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    for row in reader:
        blocks.append(int(row["block"]))

print(f"Loaded {len(wallets)} wallet(s)")
print(f"Loaded {len(contracts)} contract(s)")
print(f"Loaded {len(blocks)} block(s)")

# =============================
# ERC20 ABI
# =============================

ERC20_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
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

# =============================
# OUTPUT FILE
# =============================

OUTPUT_FILE = os.path.join(
    SCRIPT_FOLDER,
    "unichain_balances.csv"
)

results = []

# =============================
# PROCESS
# =============================

for block_number in blocks:

    print(f"\nProcessing Block {block_number}")

    for wallet in wallets:

        print(f"Wallet: {wallet}")

        # Native balance

        try:
            native_balance = w3.eth.get_balance(
                wallet,
                block_identifier=block_number
            )

            results.append(
                {
                    "block": block_number,
                    "wallet": wallet,
                    "token": "UNICHAIN_NATIVE",
                    "contract": "",
                    "balance": float(
                        w3.from_wei(
                            native_balance,
                            "ether"
                        )
                    )
                }
            )

        except Exception as e:

            print(
                f"Native balance error: {e}"
            )

        # ERC20 balances

        for token_info in contracts:

            try:

                contract = w3.eth.contract(
                    address=token_info["contract"],
                    abi=ERC20_ABI
                )

                raw_balance = (
                    contract.functions
                    .balanceOf(wallet)
                    .call(
                        block_identifier=block_number
                    )
                )

                try:
                    decimals = (
                        contract.functions
                        .decimals()
                        .call()
                    )
                except:
                    decimals = 18

                try:
                    symbol = (
                        contract.functions
                        .symbol()
                        .call()
                    )
                except:
                    symbol = token_info["token"]

                balance = (
                    raw_balance /
                    (10 ** decimals)
                )

                results.append(
                    {
                        "block": block_number,
                        "wallet": wallet,
                        "token": symbol,
                        "contract": token_info["contract"],
                        "balance": balance
                    }
                )

            except Exception as e:

                print(
                    f"{token_info['token']} "
                    f"Wallet {wallet} "
                    f"Block {block_number} "
                    f"Error: {e}"
                )

# =============================
# SAVE CSV
# =============================

with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=[
            "block",
            "wallet",
            "token",
            "contract",
            "balance"
        ]
    )

    writer.writeheader()
    writer.writerows(results)

print("\nFinished")
print(f"Output saved to: {OUTPUT_FILE}")