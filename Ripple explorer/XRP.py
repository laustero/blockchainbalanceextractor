from xrpl.clients import JsonRpcClient
from xrpl.models.requests import AccountInfo, Ledger
from datetime import datetime, timezone
import csv
import os

# =====================================================
# CONFIGURATION
# =====================================================

XRPL_RPC = "https://s1.ripple.com:51234"

SCRIPT_FOLDER = os.path.dirname(os.path.abspath(__file__))

WALLETS_FILE = os.path.join(
    SCRIPT_FOLDER,
    "wallets.csv"
)

TIMESTAMPS_FILE = os.path.join(
    SCRIPT_FOLDER,
    "timestamps.csv"
)

OUTPUT_FILE = os.path.join(
    SCRIPT_FOLDER,
    "xrp_balance_results.csv"
)

# =====================================================
# CONNECT
# =====================================================

client = JsonRpcClient(XRPL_RPC)

print("Connected to XRP Ledger")

# =====================================================
# LOAD WALLETS
# =====================================================

wallets = []

with open(
    WALLETS_FILE,
    "r",
    newline="",
    encoding="utf-8-sig"
) as f:

    reader = csv.DictReader(f)

    for row in reader:

        wallet = row["wallet"].strip()

        if wallet:
            wallets.append(wallet)

print(f"Loaded {len(wallets)} wallet(s)")

# =====================================================
# LOAD TIMESTAMPS
# =====================================================

timestamps = []

with open(
    TIMESTAMPS_FILE,
    "r",
    newline="",
    encoding="utf-8-sig"
) as f:

    reader = csv.DictReader(f)

    for row in reader:

        ts = row["timestamp"].strip()

        if ts:

            dt = datetime.strptime(
                ts,
                "%Y-%m-%d %H:%M:%S"
            ).replace(
                tzinfo=timezone.utc
            )

            timestamps.append(dt)

print(f"Loaded {len(timestamps)} timestamp(s)")

# =====================================================
# GET LEDGER CLOSE TO TIMESTAMP
# =====================================================

def get_latest_ledger():

    response = client.request(
        Ledger(
            ledger_index="validated"
        )
    )

    return response.result["ledger"]["ledger_index"]


def get_ledger_timestamp(ledger_index):

    response = client.request(
        Ledger(
            ledger_index=ledger_index
        )
    )

    ripple_epoch = 946684800

    close_time = (
        response.result["ledger"]["close_time"]
        + ripple_epoch
    )

    return close_time


def find_nearest_ledger(target_datetime):

    target_ts = int(
        target_datetime.timestamp()
    )

    latest = int(
        get_latest_ledger()
    )

    low = 1
    high = latest

    best_ledger = latest
    best_diff = 999999999999

    while low <= high:

        mid = (low + high) // 2

        try:

            ledger_ts = get_ledger_timestamp(
                mid
            )

        except:

            break

        diff = abs(
            ledger_ts - target_ts
        )

        if diff < best_diff:

            best_diff = diff
            best_ledger = mid

        if ledger_ts < target_ts:

            low = mid + 1

        else:

            high = mid - 1

    return best_ledger

# =====================================================
# GET XRP BALANCE
# =====================================================

def get_balance(wallet, ledger_index):

    try:

        response = client.request(
            AccountInfo(
                account=wallet,
                ledger_index=ledger_index
            )
        )

        drops = int(
            response.result["account_data"]
            ["Balance"]
        )

        return drops / 1_000_000

    except Exception:

        return "ERROR"

# =====================================================
# PROCESS
# =====================================================

results = []

total_jobs = len(wallets) * len(timestamps)
job_counter = 0

for timestamp in timestamps:

    print("")
    print(
        f"Resolving ledger for "
        f"{timestamp}"
    )

    ledger = find_nearest_ledger(
        timestamp
    )

    print(
        f"Nearest Ledger: {ledger}"
    )

    for wallet in wallets:

        job_counter += 1

        print(
            f"[{job_counter}/{total_jobs}] "
            f"{wallet}"
        )

        balance = get_balance(
            wallet,
            ledger
        )

        results.append({
            "wallet": wallet,
            "timestamp": timestamp.strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "ledger": ledger,
            "balance_xrp": balance
        })

# =====================================================
# SAVE OUTPUT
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
            "wallet",
            "timestamp",
            "ledger",
            "balance_xrp"
        ]
    )

    writer.writeheader()
    writer.writerows(results)

print("")
print("Completed")
print(f"Output: {OUTPUT_FILE}")
