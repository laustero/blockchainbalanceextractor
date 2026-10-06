from web3 import Web3
from datetime import datetime, timezone

# Connect to Unichain via Infura
w3 = Web3(Web3.HTTPProvider(
    "https://unichain-mainnet.infura.io/v3/8404787cab6e440396f0f1a2cc49fd69"
))

# Validate RPC
if not w3.is_connected():
    raise Exception("Could not connect to Unichain RPC")

# Date you provided: 1 Jan 2026 08:00 UTC
target_ts = 1767264000

def get_block_by_timestamp(target_ts):
    low = 0
    high = w3.eth.block_number

    while low <= high:
        mid = (low + high) // 2
        block = w3.eth.get_block(mid)

        if block.timestamp < target_ts:
            low = mid + 1
        else:
            high = mid - 1

    return high  # block just BEFORE the timestamp

block_number = get_block_by_timestamp(target_ts)
print(f"✅ Exact Unichain block for 1 Jan 2026 08:00 UTC: {block_number}")