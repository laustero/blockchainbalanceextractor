from web3 import Web3
import csv
import os

# =====================================
# BASE RPC
# =====================================

RPC_URL = "https://mainnet.base.org"

w3 = Web3(Web3.HTTPProvider(RPC_URL))

if not w3.is_connected():
    raise Exception("Failed to connect to Base")

print("Connected to Base")

# =====================================
# ERC20 ABI
# =====================================

ERC20_ABI = [
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "type": "function",
    },
]

# =====================================
# FILE PATHS
# =====================================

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
    "balances_output.csv"
)

# =====================================
# LOAD WALLETS
# =====================================

wallets = []

with open(
    WALLETS_FILE,
    mode="r",
    encoding="utf-8"
) as file:

    reader = csv.DictReader(file)

    for row in reader:

        wallets.append(
            Web3.to_checksum_address(
                row["wallet"].strip()
            )
        )

# =====================================
# LOAD CONTRACTS
# =====================================

contracts = []

with open(
    CONTRACTS_FILE,
    mode="r",
    encoding="utf-8"
) as file:

    reader = csv.DictReader(file)

    for row in reader:

        contracts.append(
            (
                row["token_symbol"].strip(),
                Web3.to_checksum_address(
                    row["contract_address"].strip()
                )
            )
        )

# =====================================
# LOAD BLOCKS
# =====================================

blocks = []

with open(
    BLOCKS_FILE,
    mode="r",
    encoding="utf-8"
) as file:

    reader = csv.DictReader(file)

    for row in reader:

        blocks.append(
            int(
                row["block_number"]
            )
        )

# =====================================
# PROCESS
# =====================================

results = []

for block_number in blocks:

    print(f"\nProcessing Block {block_number}")

    for wallet in wallets:

        print(f"Wallet: {wallet}")

        # ---------------------------
        # Native ETH Balance
        # ---------------------------

        try:

            eth_balance = (
                w3.eth.get_balance(
                    wallet,
                    block_identifier=block_number
                )
                / 10**18
            )

            results.append(
                {
                    "block_number": block_number,
                    "wallet": wallet,
                    "token": "ETH",
                    "balance": eth_balance
                }
            )

            print(
                f"ETH: {eth_balance}"
            )

        except Exception as e:

            print(
                f"ETH Error: {e}"
            )

        # ---------------------------
        # ERC20 Tokens
        # ---------------------------

        for symbol, contract_address in contracts:

            try:

                contract = w3.eth.contract(
                    address=contract_address,
                    abi=ERC20_ABI
                )

                decimals = (
                    contract.functions
                    .decimals()
                    .call()
                )

                raw_balance = (
                    contract.functions
                    .balanceOf(wallet)
                    .call(
                        block_identifier=block_number
                    )
                )

                balance = (
                    raw_balance /
                    (10 ** decimals)
                )

                results.append(
                    {
                        "block_number": block_number,
                        "wallet": wallet,
                        "token": symbol,
                        "balance": balance
                    }
                )

                print(
                    f"{symbol}: {balance}"
                )

            except Exception as e:

                print(
                    f"{symbol} Error: {e}"
                )

# =====================================
# SAVE OUTPUT
# =====================================

with open(
    OUTPUT_FILE,
    mode="w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "block_number",
            "wallet",
            "token",
            "balance"
        ]
    )

    writer.writeheader()
    writer.writerows(results)

print(
    f"\nOutput saved to:\n{OUTPUT_FILE}"
)