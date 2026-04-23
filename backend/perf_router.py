"""
perf_router.py – FastAPI router for upload & download performance tests
---------------------------------------------------------------------
Features
========
1. **/upload/full**  – Stream‑uploads a file to IPFS, then stores the CID + description on‑chain.
2. **/download/timed**  – Measures gateway download latency for every CID in the contract.
3. **/download/timed/csv**  – Persists those timings to *perf_download.csv*.
4. Helper: `send_tx` (legacy gas, Ganache friendly).

Environment (.env)
------------------
ETH_RPC_URL       – JSON‑RPC endpoint (Ganache / Anvil / Hardhat  etc.)
PRIVATE_KEY       – Private key with test ETH
CONTRACT_ADDRESS  – Deployed *DataShare* contract address

Works up to 1 GB files without loading the whole payload into RAM.
"""

import os, json, time, csv, requests
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from web3 import Web3
from dotenv import load_dotenv

load_dotenv()
router = APIRouter()

# ───────────────────────────────────────── Web3 setup
RPC_URL        = os.getenv("ETH_RPC_URL") or os.getenv("RPC_URL")
PRIVATE_KEY    = os.getenv("PRIVATE_KEY")
CONTRACT_HEX   = os.getenv("CONTRACT_ADDRESS")
if not (RPC_URL and PRIVATE_KEY and CONTRACT_HEX):
    raise RuntimeError("ETH_RPC_URL, PRIVATE_KEY, CONTRACT_ADDRESS must be defined in .env")

w3       = Web3(Web3.HTTPProvider(RPC_URL))
account  = w3.eth.account.from_key(PRIVATE_KEY)
contract = w3.eth.contract(
    address=Web3.to_checksum_address(CONTRACT_HEX),
    abi=json.load(open("contract_abi.json", "r"))
)

# ───────────────────────────────────────── Tx helper
def send_tx(func, *args):
    tx = func(*args).build_transaction({
        "from"    : account.address,
        "nonce"   : w3.eth.get_transaction_count(account.address),
        "gasPrice": w3.to_wei("1", "gwei"),  # legacy gas for Ganache
    })
    tx["gas"] = w3.eth.estimate_gas(tx)
    signed    = w3.eth.account.sign_transaction(tx, PRIVATE_KEY)
    raw_tx    = getattr(signed, "rawTransaction", getattr(signed, "raw_transaction", signed))
    return w3.eth.wait_for_transaction_receipt(w3.eth.send_raw_transaction(raw_tx))

# ───────────────────────────────────────── POST /upload/full
@router.post("/upload/full")
async def upload_and_store(description: str = Form(...), file: UploadFile = File(...)):
    """Stream a file to IPFS, store its CID on‑chain, and return timing data."""

    # 1️⃣ Determine size & rewind (works for SpooledTemporaryFile)
    file.file.seek(0, 2)          # jump to end
    size_bytes = file.file.tell()
    file.file.seek(0)             # back to start

    chunker = "size-1048576" if size_bytes > 2*1024*1024 else "size-262144"
    params  = {
        "cid-version"      : "1",
        "raw-leaves"       : "true",
        "chunker"          : chunker,
        "pin"              : "false",
        "upload-concurrency": "8",
    }

    t0 = time.perf_counter_ns()
    ipfs_res = requests.post(
        "http://127.0.0.1:5001/api/v0/add",
        params=params,
        files={"file": (file.filename, file.file)},   # stream, no double‑read
        timeout=300
    )
    t1 = time.perf_counter_ns()
    if ipfs_res.status_code != 200:
        raise HTTPException(500, f"IPFS error: {ipfs_res.text}")

    cid      = ipfs_res.json()["Hash"]
    ipfs_ms  = round((t1 - t0) / 1e6, 2)

    # 2️⃣ Write CID on‑chain
    try:
        t2 = time.perf_counter_ns()
        receipt = send_tx(contract.functions.uploadFile, cid, description)
        t3 = time.perf_counter_ns()
    except Exception as e:
        raise HTTPException(500, f"Blockchain tx failed: {e}")

    tx_ms = round((t3 - t2) / 1e6, 2)

    return JSONResponse({
        "cid"      : cid,
        "size_bytes": size_bytes,
        "ipfs_ms"  : ipfs_ms,
        "tx_ms"    : tx_ms,
        "gas_used" : receipt.gasUsed,
        "tx_hash"  : receipt.transactionHash.hex()
    })

# ───────────────────────────────────────── GET /download/timed
@router.get("/download/timed")
def download_all_files():
    """Return download latency & size for every CID stored in the contract."""
    import time
    out   = []
    total = contract.functions.fileCount().call()

    for fid in range(total):
        try:
            cid, desc, _ = contract.functions.getFileMeta(fid).call()
            start = time.perf_counter_ns()
            r     = requests.get(f"http://127.0.0.1:8080/ipfs/{cid}", timeout=120)
            end   = time.perf_counter_ns()

            if r.status_code != 200 or not r.content:
                raise Exception(f"Invalid CID or empty content (status={r.status_code})")

            out.append({
                "id"         : fid,
                "cid"        : cid,
                "desc"       : desc,
                "size_kb"    : round(len(r.content) / 1024, 2),
                "download_ms": round((end - start) / 1e6, 2)
            })
        except Exception as e:
            out.append({
                "id": fid, "cid": "ERROR", "desc": str(e),
                "size_kb": 0, "download_ms": -1
            })
    return out

# ───────────────────────────────────────── GET /download/timed/csv
@router.get("/download/timed/csv")
def download_to_csv():
    data = download_all_files()
    path = Path("perf_download.csv")
    write_header = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id","cid","desc","size_kb","download_ms"])
        if write_header:
            w.writeheader()
        w.writerows(data)
    return {"written": len(data), "file": str(path)}
