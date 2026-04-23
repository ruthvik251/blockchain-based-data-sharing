# ipfs_router_hybrid.py  –  no “server RSA”, no sentinel
from __future__ import annotations
import os, json, time, csv, mimetypes, requests, sys, traceback
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from fastapi import APIRouter, File, Form, UploadFile, HTTPException, Body, Query
from fastapi.responses import JSONResponse, StreamingResponse
from dotenv import load_dotenv
from Crypto.Cipher import AES, PKCS1_OAEP
from Crypto.PublicKey import RSA
from Crypto.Random  import get_random_bytes
from web3           import Web3

load_dotenv()

# ─── constants / paths ───────────────────────────────────────────
RSA_DIR        = Path("rsa_keys");               RSA_DIR.mkdir(exist_ok=True)
IPFS_API       = os.getenv("IPFS_API",     "http://127.0.0.1:5001/api/v0/add")
IPFS_GATEWAY   = os.getenv("IPFS_GATEWAY", "http://127.0.0.1:8080/ipfs/")
CSV_UP, CSV_DL = Path("perf_up2.csv"), Path("perf_dl1.csv")

# ─── contract handle ────────────────────────────────────────────
w3  = Web3(Web3.HTTPProvider(os.getenv("ETH_RPC_URL")))
ABI = json.load(Path(__file__).with_name("contract_abi.json").open())
CONTRACT = w3.eth.contract(
    address = Web3.to_checksum_address(os.getenv("CONTRACT_ADDRESS")),
    abi     = ABI)

router = APIRouter(prefix="/api")

# ─── helpers ────────────────────────────────────────────────────
def log_exc(): traceback.print_exc(file=sys.stderr)

def keyfile(addr:str)->Path: return RSA_DIR / f"{addr.lower()}.json"

def load_priv(addr:str)->RSA.RsaKey:
    p = keyfile(addr)
    if not p.exists(): raise HTTPException(404, f"no private key for {addr}")
    return RSA.import_key(json.load(p.open())["privPem"])

def fetch_pub(addr:str)->RSA.RsaKey:
    pem = CONTRACT.functions.userPubKey(addr).call()
    if not pem: raise HTTPException(404, f"{addr} has no key on-chain")
    return RSA.import_key(pem.encode())

# ── AES helpers  (put these near the top, remove the old lambdas) ─────────
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

def aes_encrypt(data: bytes, key: bytes) -> bytes:
    nonce  = get_random_bytes(12)                       # 12-byte nonce
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    ct, tag = cipher.encrypt_and_digest(data)
    return nonce + tag + ct                             # 12 | 16 | N

def aes_decrypt(blob: bytes, key: bytes) -> bytes:
    nonce, tag, ct = blob[:12], blob[12:28], blob[28:]
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)    # ⬅️  reuse nonce!
    return cipher.decrypt_and_verify(ct, tag)


wrap   = lambda k,pub: PKCS1_OAEP.new(pub ).encrypt(k)
unwrap = lambda b,pri: PKCS1_OAEP.new(pri ).decrypt(b)

# ─── 1. POST /rsa/gen/{addr} ────────────────────────────────────
@router.post("/rsa/gen/{addr}")
def gen(addr:str):
    addr = Web3.to_checksum_address(addr)
    p    = keyfile(addr)
    if p.exists():
        return {"pubPem": json.load(p.open())["pubPem"], "created": False}

    k  = RSA.generate(2048)
    js = {"privPem": k.export_key().decode(),
          "pubPem" : k.publickey().export_key().decode()}
    json.dump(js, p.open("w"))
    return {"pubPem": js["pubPem"], "created": True}

# ─── 2. POST /ipfs/encrypt-upload ───────────────────────────────
# ─── 2. POST /ipfs/encrypt-upload ───────────────────────────────
@router.post("/ipfs/encrypt-upload")
async def encrypt_upload(
    description: str = Form(""),
    recipients_json: str = Form(...),
    file: UploadFile = File(...)
):
    try:
        t0 = time.perf_counter_ns()  # ⬅️ Start total timer

        recips: List[str] = json.loads(recipients_json)
        if not recips:
            raise HTTPException(400, "no recipients")

        raw, fname = await file.read(), file.filename

        k   = get_random_bytes(32)
        cip = aes_encrypt(raw, k)
        cid_response = requests.post(IPFS_API, files={"file": (fname, cip)}, timeout=300)
        if cid_response.status_code != 200:
            raise HTTPException(502, cid_response.text)
        
        cid = cid_response.json()["Hash"]

        # RSA wrap for each recipient
        enc_keys = {
            a.lower(): "0x" + wrap(k, fetch_pub(a)).hex()
            for a in recips
        }

        dt_ms = (time.perf_counter_ns() - t0) / 1e6  # ⬅️ Full time in milliseconds

        # Log CSV
        with CSV_UP.open("a+") as f:
            w = csv.writer(f)
            if f.tell() == 0:
                w.writerow(["timestamp_utc", "filename", "size_kb", "cid", "total_ms", "description", "recipients"])
            w.writerow([
                datetime.utcnow().isoformat(timespec="seconds"),
                fname,
                round(len(raw) / 1024, 2),
                cid,
                round(dt_ms, 2),
                description,
                len(recips)
            ])

        return JSONResponse({
            "cid": cid,
            "filename": fname,
            "enc_keys": enc_keys,
            "time_ms": round(dt_ms, 2)
        })
    except Exception:
        log_exc()
        raise HTTPException(500, "Upload failed")



# ─── 3. POST /ipfs/grant-key  (uploader only) ───────────────────
# ─────  grant key  (uploader signs on-chain, not the backend) ────────────
@router.post("/ipfs/grant-key")
def grant_key(p: dict = Body(...)):
    """
    Expects JSON:
      { "fileId": 3,
        "newAddr": "0xGrantee…",
        "uploaderAddr": "0xUploader…" }
    Returns:
      { "wrappedBlob": "0x…" }   # uploader must call grantEncryptedKey()
    """
    try:
        fid        = int(p["fileId"])
        new_addr   = Web3.to_checksum_address(p["newAddr"])
        uploader   = Web3.to_checksum_address(p["uploaderAddr"])

        # 1. pull uploader’s wrapped shard and unwrap with uploader’s RSA-priv
        raw_blob   = CONTRACT.functions.getMyEncryptedKey(fid).call({"from": uploader})
        wrapped    = raw_blob if isinstance(raw_blob, bytes) else bytes.fromhex(raw_blob[2:])
        aes_key    = unwrap(wrapped, load_priv(uploader))

        # 2. wrap for the new grantee
        new_blob   = wrap(aes_key, fetch_pub(new_addr))
        return {"wrappedBlob": "0x" + new_blob.hex()}

    except Exception:
        log_exc()
        raise HTTPException(500, "grant-key backend error")

# ─── 4. GET /ipfs/download/{id}?user=0x… ────────────────────────
@router.get("/ipfs/download/{fid}")
def download(fid: int, user: str = Query(...)):
    user = Web3.to_checksum_address(user)

    cid, desc, fname, _ = CONTRACT.functions.getFileMeta(fid).call()
    blob = CONTRACT.functions.getMyEncryptedKey(fid).call({"from": user})
    wrapped = blob if isinstance(blob, bytes) else bytes.fromhex(blob[2:])
    aes_key = unwrap(wrapped, load_priv(user))

    # 📥 Time IPFS download
    t0 = time.perf_counter_ns()
    ip = requests.get(f"{IPFS_GATEWAY}{cid}", timeout=120)
    ipfs_ms = (time.perf_counter_ns() - t0) / 1e6

    if ip.status_code != 200:
        raise HTTPException(502, "ipfs")

    # 🔓 Time AES decryption
    t_dec_start = time.perf_counter_ns()
    plain = aes_decrypt(ip.content, aes_key)
    dec_ms = (time.perf_counter_ns() - t_dec_start) / 1e6

    # unified CSV (download)
    with CSV_DL.open("a+", newline="") as f:
        w = csv.writer(f)
        if f.tell() == 0:
            w.writerow(["ts_utc", "filename", "size_kb",
                        "cid", "ipfs_ms", "dec_ms", "description"])
        w.writerow([
            datetime.utcnow().isoformat(timespec="seconds"),
            fname,
            round(len(plain) / 1024, 2),
            cid,
            round(ipfs_ms, 2),
            round(dec_ms, 2),
            desc.replace(",", " ")
        ])

    return StreamingResponse(
        iter([plain]),
        media_type=mimetypes.guess_type(fname)[0] or "application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename=\"{fname}\"'}
    )
