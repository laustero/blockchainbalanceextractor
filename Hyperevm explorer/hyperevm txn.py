from web3 import Web3
from datetime import datetime
import pandas as pd

# =====================================================
# CONFIGURATION
# =====================================================

RPC_URL = "https://rpc.hyperliquid.xyz/evm"

ADDRESS = Web3.to_checksum_address(
    "0x21809E49931cb2Fa06675B65CE0Bad3A3A01007A"
)

START_DATE = "2025-01-01"   # YYYY-MM-DD
END_DATE   = "2026-01-01"   # YYYY-MM-DD

OUTPUT_FILE = "hyperevm_transactions.csv"

# =====================================================
# INITIALIZE WEB3
# =====================================================

w3 = Web3(Web3.HTTPProvider(RPC_URL))
if not w3.is_connected():
    raise RuntimeError("❌ Could not connect to HyperEVM RPC")

print("✅ Connected to HyperEVM")

start_ts = int(datetime.fromisoformat(START_DATE).timestamp())
end_ts   = int(datetime.fromisoformat(END_DATE).timestamp())

# =====================================================
# FIND BLOCK BY TIMESTAMP (HYPEREVM SAFE)
# NOTE: HyperEVM DOES NOT SUPPORT BLOCK 0
# =====================================================

def get_block_by_timestamp(target_ts, start_block=1, end_block=None):
    if end_block is None:
        end_block = w3.eth.block_number

    while start_block <= end_block:
        mid = (start_block + end_block) // 2
        block = w3.eth.get_block(mid)

        if block.timestamp < target_ts:
            start_block = mid + 1
        else:
            end_block = mid - 1

    return start_block

# =====================================================
# DETERMINE BLOCK RANGE
# =====================================================

latest_block = w3.eth.block_number
print(f"🔢 Latest block: {latest_block}")

start_block = get_block_by_timestamp(start_ts)
end_block   = get_block_by_timestamp(end_ts)

print(f"📌 Scanning blocks {start_block} → {end_block}")
print("⏳ This may take some time depending on range...")

# =====================================================
# SCAN TRANSACTIONS
# =====================================================

transactions = []

for block_number in range(start_block, end_block + 1):
    block = w3.eth.get_block(block_number, full_transactions=True)

    for tx in block.transactions:
        if tx["from"] == ADDRESS or tx["to"] == ADDRESS:
            transactions.append({
                "hash": tx.hash.hex(),
                "block": block_number,
                "timestamp": datetime.utcfromtimestamp(block.timestamp),
                "from": tx["from"],
                "to": tx["to"],
                "value_eth": float(w3.from_wei(tx["value"], "ether")),
                "gas": tx["gas"],
                "gas_price_wei": tx["gasPrice"],
                "nonce": tx["nonce"]
            })

# =====================================================
# SAVE RESULTS
# =====================================================

df = pd.DataFrame(transactions)
df.to_csv(OUTPUT_FILE, index=False)

print("======================================")
print(f"✅ Transactions found: {len(df)}")
print(f"✅ Saved to: {OUTPUT_FILE}")
print("======================================")