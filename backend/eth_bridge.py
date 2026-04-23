import os
import json
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from web3 import Web3
from dotenv import load_dotenv

# ---------- ENV & Web3 ---------- #
load_dotenv()                                     # loads .env
RPC_URL          = os.getenv("RPC_URL")
PRIVATE_KEY      = os.getenv("PRIVATE_KEY")       # never commit this!
CONTRACT_ADDRESS = Web3.to_checksum_address(
                     os.getenv("CONTRACT_ADDRESS")
                  )

w3 = Web3(Web3.HTTPProvider(RPC_URL))
if not w3.is_connected():
    raise RuntimeError("Web3 provider not reachable")

# load ABI file
with open(os.path.join(os.path.dirname(__file__), "contract_abi.json")) as f:
    abi = json.load(f)

contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=abi)
account  = w3.eth.account.from_key(PRIVATE_KEY)

# ---------- Data models ---------- #
class UploadRequest(BaseModel):
    ipfs_cid: str          # e.g., "Qm..."
    
class GrantRequest(BaseModel):
    file_id: int
    grantee: str           # Ethereum address

class GetRequest(BaseModel):
    file_id: int

# ---------- Helper: build & send tx ---------- #
def send_tx(fn, *args):
    txn = fn(*args).build_transaction({
        "from": account.address,
        "nonce": w3.eth.get_transaction_count(account.address),
        "gas": 300_000,
        "gasPrice": w3.eth.gas_price
    })
    signed = account.sign_transaction(txn)
    tx_hash = w3.eth.send_raw_transaction(signed.rawTransaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    if receipt.status != 1:
        raise HTTPException(status_code=500, detail="Tx failed")
    return receipt

# ---------- API router ---------- #
router = APIRouter(prefix="/eth", tags=["EthereumBridge"])

@router.post("/upload")
async def upload_file(req: UploadRequest):
    try:
        receipt = send_tx(contract.functions.uploadFile, req.ipfs_cid)
        return {"status": "uploaded", "tx_hash": receipt.transactionHash.hex()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/grant")
async def grant_access(req: GrantRequest):
    try:
        receipt = send_tx(
            contract.functions.grantAccess,
            req.file_id,
            Web3.to_checksum_address(req.grantee)
        )
        return {"status": "granted", "tx_hash": receipt.transactionHash.hex()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/file/{file_id}")
async def get_file(file_id: int):
    try:
        ipfs_hash = contract.functions.getFile(file_id).call(
            {"from": account.address}
        )
        return {"ipfs_cid": ipfs_hash}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
