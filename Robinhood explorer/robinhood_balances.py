from web3 import Web3
from decimal import Decimal
from datetime import datetime, timezone
from pathlib import Path
import csv
import os

# =====================================================
# 1. FILE LOCATIONS
# =====================================================

# Automatically use the folder containing this script

BASE_DIR = Path(__file__).resolve().parent

ADDRESSES_FILE = BASE_DIR / "addresses.csv"
BLOCKS_FILE = BASE_DIR / "blocks.csv"
CONTRACTS_FILE = BASE_DIR / "smart_contracts.csv"

OUTPUT_FILE = BASE_DIR / "robinhood_balances_output.csv"


# =====================================================
# 2. CONNECT TO ROBINHOOD CHAIN
# =====================================================

RPC_URL = os.environ.get(
    "ROBINHOOD_RPC_URL",
    "https://rpc.mainnet.chain.robinhood.com"
)

w3 = Web3(
    Web3.HTTPProvider(
        RPC_URL,
        request_kwargs={"timeout": 60}
    )
)

if not w3.is_connected():
    raise ConnectionError(
        "Unable to connect to Robinhood Chain"
    )

CHAIN_ID = w3.eth.chain_id

if CHAIN_ID != 4663:
    raise ValueError(
        f"Incorrect network. Expected 4663, got {CHAIN_ID}"
    )

print("\nConnected to Robinhood Chain")
print("Chain ID:", CHAIN_ID)


# =====================================================
# 3. READ CSV INPUT FILES
# =====================================================

def read_column(file_path, column_name):

    if not file_path.exists():
        raise FileNotFoundError(
            f"Input file not found: {file_path}"
        )

    with open(
        file_path,
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        if column_name not in (reader.fieldnames or []):
            raise ValueError(
                f"{file_path.name} must contain "
                f"the column '{column_name}'"
            )

        return [
            row[column_name].strip()
            for row in reader
            if row.get(column_name, "").strip()
        ]


def read_contracts(file_path):

    if not file_path.exists():
        raise FileNotFoundError(
            f"Input file not found: {file_path}"
        )

    contracts = []

    with open(
        file_path,
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        required = {"token", "contract_address"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError(
                "smart_contracts.csv must contain "
                "'token' and 'contract_address'"
            )

        for row in reader:

            token = row["token"].strip()
            contract = row["contract_address"].strip()

            if token:
                contracts.append((token, contract))

    return contracts


# =====================================================
# 4. LOAD INPUTS
# =====================================================

ADDRESSES = read_column(
    ADDRESSES_FILE,
    "wallet_address"
)

BLOCK_NUMBERS = read_column(
    BLOCKS_FILE,
    "block_number"
)

TOKENS = read_contracts(
    CONTRACTS_FILE
)

if not ADDRESSES:
    raise ValueError("addresses.csv is empty")

if not BLOCK_NUMBERS:
    raise ValueError("blocks.csv is empty")

if not TOKENS:
    raise ValueError("smart_contracts.csv is empty")


print("\nInput files loaded successfully")

print("Wallet addresses:", len(ADDRESSES))
print("Block numbers:", len(BLOCK_NUMBERS))
print("Tokens:", len(TOKENS))


# =====================================================
# 5. ERC-20 ABI
# =====================================================

ERC20_ABI = [
    {
        "inputs": [
            {
                "name": "owner",
                "type": "address"
            }
        ],
        "name": "balanceOf",
        "outputs": [
            {
                "type": "uint256"
            }
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "decimals",
        "outputs": [
            {
                "type": "uint8"
            }
        ],
        "stateMutability": "view",
        "type": "function"
    }
]


# =====================================================
# 6. RESOLVE HISTORICAL BLOCKS
# =====================================================

RESOLVED_BLOCKS = []

for requested_block in BLOCK_NUMBERS:

    try:

        if requested_block.lower() == "latest":
            block_identifier = "latest"
        else:
            block_identifier = int(requested_block)

            if block_identifier < 0:
                raise ValueError(
                    "Block number cannot be negative"
                )

        block = w3.eth.get_block(
            block_identifier
        )

        actual_block = block["number"]

        block_timestamp = datetime.fromtimestamp(
            block["timestamp"],
            tz=timezone.utc
        ).isoformat()

        RESOLVED_BLOCKS.append({
            "requested": requested_block,
            "actual": actual_block,
            "timestamp": block_timestamp
        })

        print(
            f"Block {requested_block} "
            f"resolved to {actual_block}"
        )

    except Exception as e:

        print(
            f"ERROR resolving block "
            f"{requested_block}: {e}"
        )

        raise


# =====================================================
# 7. BALANCE VERIFICATION
# =====================================================

RESULTS = []

print("\nStarting balance verification...\n")

for wallet_address in ADDRESSES:

    for block_info in RESOLVED_BLOCKS:

        requested_block = block_info["requested"]
        actual_block = block_info["actual"]
        block_timestamp = block_info["timestamp"]

        for token_name, contract_address in TOKENS:

            balance = ""
            status = "Success"

            try:

                wallet = Web3.to_checksum_address(
                    wallet_address
                )

                # ---------------------------------
                # NATIVE ETH
                # ---------------------------------

                if token_name.upper() == "ETH":

                    if contract_address:
                        raise ValueError(
                            "Native ETH must have a blank "
                            "contract address"
                        )

                    raw_balance = w3.eth.get_balance(
                        wallet,
                        block_identifier=actual_block
                    )

                    decimals = 18

                # ---------------------------------
                # ERC-20 TOKENS
                # ---------------------------------

                else:

                    token_address = (
                        Web3.to_checksum_address(
                            contract_address
                        )
                    )

                    code = w3.eth.get_code(
                        token_address,
                        block_identifier=actual_block
                    )

                    if not code:
                        raise ValueError(
                            "No contract code at the "
                            "requested block"
                        )

                    token_contract = w3.eth.contract(
                        address=token_address,
                        abi=ERC20_ABI
                    )

                    raw_balance = (
                        token_contract.functions
                        .balanceOf(wallet)
                        .call(
                            block_identifier=actual_block
                        )
                    )

                    decimals = (
                        token_contract.functions
                        .decimals()
                        .call(
                            block_identifier=actual_block
                        )
                    )

                    if not 0 <= decimals <= 255:
                        raise ValueError(
                            "Invalid token decimals"
                        )

                # ---------------------------------
                # CONVERT TO TOKEN UNITS
                # ---------------------------------

                balance = (
                    Decimal(raw_balance)
                    / (Decimal(10) ** decimals)
                )

                balance = format(balance, "f")

            except Exception as e:

                status = (
                    f"ERROR: {type(e).__name__}: {e}"
                )

            # ---------------------------------
            # SAVE RESULT
            # ---------------------------------

            RESULTS.append({

                "Network": "Robinhood Chain",

                "Chain ID": CHAIN_ID,

                "Wallet Address": wallet_address,

                "Token": token_name,

                "Contract Address": contract_address,

                "Requested Block": requested_block,

                "Actual Block": actual_block,

                "Block Timestamp UTC": block_timestamp,

                "Balance": balance,

                "Status": status

            })

            print(
                f"Wallet: {wallet_address} | "
                f"Token: {token_name} | "
                f"Block: {actual_block} | "
                f"Balance: {balance} | "
                f"Status: {status}"
            )


# =====================================================
# 8. EXPORT RESULTS TO CSV
# =====================================================

OUTPUT_COLUMNS = [

    "Network",
    "Chain ID",
    "Wallet Address",
    "Token",
    "Contract Address",
    "Requested Block",
    "Actual Block",
    "Block Timestamp UTC",
    "Balance",
    "Status"

]

with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8-sig"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=OUTPUT_COLUMNS
    )

    writer.writeheader()

    writer.writerows(RESULTS)


# =====================================================
# 9. COMPLETION SUMMARY
# =====================================================

successful = sum(
    1 for row in RESULTS
    if row["Status"] == "Success"
)

failed = len(RESULTS) - successful

print("\n======================================")
print("ROBINHOOD CHAIN VERIFICATION COMPLETED")
print("======================================")

print("Total results:", len(RESULTS))
print("Successful:", successful)
print("Failed:", failed)

print("\nOutput saved to:")
print(OUTPUT_FILE)

print("\nCompleted.")