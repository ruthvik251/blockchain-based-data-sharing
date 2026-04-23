#!/usr/bin/env python3
# roundtrip_perf_harness.py  –  upload → download benchmark
import argparse, csv, io, json, os, random, time
from datetime import datetime
from pathlib import Path

import requests
from tqdm import tqdm

# ───────── config via env or CLI ──────────────────────────────────
BACKEND   = os.getenv("BACKEND"  , "http://127.0.0.1:8000/api/ipfs/encrypt-upload")
UPLOAD_EP = f"{BACKEND}/upload/full"
DL_EP     = f"{BACKEND}/ipfs/download"          # + /{id}?user=<addr>
USER_ADDR = os.getenv("ADDR"     , "").lower()  # wallet that owns the file
OUTCSV    = "perf_full_roundtrip.csv"

DEFAULT_SIZES = [
     50 * 1024,               # 50 KB
    200 * 1024,               # 200 KB
      1 * 1024**2,            #   1 MB
      5 * 1024**2,            #   5 MB
     20 * 1024**2,            #  20 MB
     50 * 1024**2,            #  50 MB
    100 * 1024**2,            # 100 MB
    250 * 1024**2,            # 250 MB
    500 * 1024**2,            # 500 MB
   1024 * 1024**2,            #   1 GB
  2*1024 * 1024**2            #   2 GB
]

# ───────── helpers ───────────────────────────────────────────────
def rand_bytes(n):            # no disk I/O
    return os.urandom(n)

def now():                    # nice UTC stamp
    return datetime.utcnow().isoformat(timespec="seconds")

def append_csv(row: dict):
    """create file on first write, preserve order of columns"""
    new = not Path(OUTCSV).exists()
    with Path(OUTCSV).open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=row.keys())
        if new: w.writeheader()
        w.writerow(row)

# ───────── single upload + download ──────────────────────────────
def bench_one(size: int) -> dict:
    blob = rand_bytes(size)
    buf  = io.BytesIO(blob)

    # 1️⃣  UPLOAD
    up_form = {
        "description"    : f"{size//1024}-KB auto-test" if size < 1024**2
                             else f"{size//1024//1024}-MB auto-test"
    }
    up_files = {
        "file": ("blob.bin", buf, "application/octet-stream")
    }
    up_t0  = time.perf_counter_ns()
    up_res = requests.post(UPLOAD_EP, data=up_form, files=up_files, timeout=900)
    up_http_ms = (time.perf_counter_ns() - up_t0) / 1e6
    up_res.raise_for_status()
    up_j = up_res.json()

    fid         = up_j["file_id"]      # backend echoes DB / array index
    cid         = up_j["cid"]
    ipfs_ms     = up_j.get("ipfs_ms",     None)
    encrypt_ms  = up_j.get("encrypt_ms",  None)
    tx_ms       = up_j.get("tx_ms",       None)
    gas_used    = up_j.get("gas_used",    None)

    # 2️⃣  DOWNLOAD
    dl_url  = f"{DL_EP}/{fid}?user={USER_ADDR}"
    dl_t0   = time.perf_counter_ns()
    dl_res  = requests.get(dl_url, timeout=900)
    dl_http_ms = (time.perf_counter_ns() - dl_t0) / 1e6
    dl_res.raise_for_status()

    # If headers missing, fall back to -1
    dl_ipfs_ms    = float(dl_res.headers.get("X-IPFS-MS"   , -1))
    dl_decrypt_ms = float(dl_res.headers.get("X-DECRYPT-MS", -1))

    # integrity sanity-check
    if len(dl_res.content) != size:
        raise RuntimeError(f"size mismatch: expected {size}, got {len(dl_res.content)}")

    return {
        "ts_utc"          : now(),
        "size_bytes"      : size,
        "cid"             : cid,
        "encrypt_ms"      : encrypt_ms,
        "ipfs_ms"         : ipfs_ms,
        "tx_ms"           : tx_ms,
        "gas_used"        : gas_used,
        "upload_http_ms"  : round(up_http_ms , 2),
        "dl_ipfs_ms"      : dl_ipfs_ms,
        "dl_decrypt_ms"   : dl_decrypt_ms,
        "download_http_ms": round(dl_http_ms , 2)
    }

# ───────── entry-point ───────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser(description="Headless IPFS round-trip benchmark")
    ap.add_argument("--sizes",
            help="comma list e.g. 50k,1m,2g  (defaults to built-in ladder)")
    args = ap.parse_args()

    if args.sizes:
        ladder = []
        for token in args.sizes.split(","):
            token = token.strip().lower()
            mult  = 1024 if token.endswith("k") else 1024**2
            if token.endswith(("k","m","g")):
                num = float(token[:-1])
            else:
                num = float(token)
            ladder.append(int(num*mult))
    else:
        ladder = DEFAULT_SIZES

    print(f"🚀  {len(ladder)} round-trips → {UPLOAD_EP}")
    for sz in tqdm(ladder, unit="file"):
        try:
            row = bench_one(sz)
            append_csv(row)
        except Exception as e:
            print(f"\n❌  {sz} bytes failed – {e}")
            append_csv({
                "ts_utc": now(), "size_bytes": sz, "cid":"ERR",
                "encrypt_ms":"ERR","ipfs_ms":"ERR","tx_ms":"ERR","gas_used":"ERR",
                "upload_http_ms":"ERR","dl_ipfs_ms":"ERR",
                "dl_decrypt_ms":"ERR","download_http_ms":"ERR"
            })

    print(f"\n✅  Results saved → {OUTCSV}")

if __name__ == "__main__":
    main()
