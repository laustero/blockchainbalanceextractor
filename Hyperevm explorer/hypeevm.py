from web3 import Web3
import csv
import os

# =============================
# CONFIGURATION
# =============================

RPC_URL = "https://rpc.hyperliquid.xyz/evm"

DEFAULT_ERC20_DECIMALS = 18

# =============================
# CONNECT
# =============================

w3 = Web3(Web3.HTTPProvider(RPC_URL))

if not w3.is_connected():
    raise RuntimeError("Could not connect to HyperEVM RPC")

print("Connected to HyperEVM")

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
            w3.to_checksum_address(row["wallet"].strip())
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
        "name": "balanceOf",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "owner", "type": "address"}],
        "outputs": [{"name": "balance", "type": "uint256"},
        ],
    }
]

# =============================
# OUTPUT
# =============================

output_file = os.path.join(
    SCRIPT_FOLDER,
    "hyperliquid_balances.csv"
)

results = []

for block_number in blocks:

    print(f"\nProcessing Block {block_number}")

    for wallet in wallets:

        # Native HYPE
        try:
            native_balance = w3.eth.get_balance(
                wallet,
                block_identifier=block_number
            )

            results.append(
                {
                    "block": block_number,
                    "wallet": wallet,
                    "token": "HYPE",
                    "contract": "",
                    "balance": float(
                        w3.from_wei(native_balance, "ether")
                    )
                }
            )

        except Exception as e:
            print(
                f"Error fetching HYPE balance "
                f"for {wallet}: {e}"
            )

        # ERC20s
        for token_info in contracts:

            try:
                token_contract = w3.eth.contract(
                    address=token_info["contract"],
                    abi=ERC20_ABI
                )

                raw_balance = (
                    token_contract
                    .functions
                    .balanceOf(wallet)
                    .call(
                        block_identifier=block_number
                    )
                )

                balance = (
                    raw_balance /
                    (10 ** DEFAULT_ERC20_DECIMALS)
                )

                results.append(
                    {
                        "block": block_number,
                        "wallet": wallet,
                        "token": token_info["token"],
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
    output_file,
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

print(f"\nFinished")
print(f"Output saved to: {output_file}")