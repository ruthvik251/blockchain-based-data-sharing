from fastapi import FastAPI, HTTPException, Query,APIRouter
from pydantic import BaseModel
from firebase_admin import credentials, auth, initialize_app
from web3 import Web3
import os
import firebase_admin
from google.cloud import firestore
from fastapi.middleware.cors import CORSMiddleware
from eth_account.messages import encode_defunct
from eth_bridge import router as eth_router
from dotenv import load_dotenv
from perf_router import router as perf_router  # ✅ import

load_dotenv()

app = FastAPI()
app.include_router(eth_router)

app.include_router(perf_router, prefix="/api")  # ✅ register route with /api prefix
from ipfs_router import router as ipfs_router
app.include_router(ipfs_router, prefix="/api")
from ipfs_router_hybrid import router as ipfs_router_hybrid
app.include_router(ipfs_router_hybrid)

@app.on_event("startup")
def show_routes():
    print("🚀 FastAPI startup — registered routes:")
    for r in app.routes:
        print(f"  • {r.name:20s} -> {r.path}")
# -----------------------------------------------------
# Initialize Firebase Admin & Firestore
# -----------------------------------------------------
if not firebase_admin._apps:
    firebase_admin.initialize_app()

db = firestore.Client()

# -----------------------------------------------------
# FastAPI Setup
# -----------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------------------------------
# Models
# -----------------------------------------------------
class WalletVerifyRequest(BaseModel):
    id_token: str
    wallet_address: str
    signed_message: str
    original_message: str

# -----------------------------------------------------
# Signature Verification
# -----------------------------------------------------
def verify_signature(message: str, signature: str, expected_address: str) -> bool:
    eth_message = encode_defunct(text=message)
    recovered_address = Web3().eth.account.recover_message(eth_message, signature=signature)
    return recovered_address.lower() == expected_address.lower()

# -----------------------------------------------------
# 1) GET /wallet-status
# -----------------------------------------------------
@app.get("/wallet-status")
def wallet_status(
    id_token: str = Query(...),
    wallet_address: str = Query(...)
):
    
    try:
        # Step 1: Verify user
        decoded = auth.verify_id_token(id_token)
        uid = decoded["uid"]

        # Step 2: Check DB for wallet
        doc_ref = db.collection("wallet_links").document(wallet_address.lower())
        doc = doc_ref.get()

        if doc.exists:
            linked_uid = doc.to_dict().get("uid")
            if linked_uid == uid:
                return {"status": "linked_to_you"}
            else:
                return {"status": "linked_to_other"}
        else:
            return {"status": "not_linked"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -----------------------------------------------------
# 2) POST /link-wallet
# -----------------------------------------------------
@app.post("/link-wallet")
async def link_wallet(req: WalletVerifyRequest):
   
    try:
        # Step 1: Verify Firebase Token
        decoded = auth.verify_id_token(req.id_token)
        uid = decoded["uid"]
        email = decoded.get("email", "")

        # Step 2: Verify Signature
        if not verify_signature(req.original_message, req.signed_message, req.wallet_address):
            raise HTTPException(status_code=400, detail="Signature verification failed")

        # Step 3: Check if wallet already linked
        doc_ref = db.collection("wallet_links").document(req.wallet_address.lower())
        doc = doc_ref.get()

        if doc.exists:
            existing_uid = doc.to_dict().get("uid")
            if existing_uid != uid:
                raise HTTPException(status_code=409, detail="Wallet already linked to another user")
            else:
                return {"status": "already_linked", "wallet_address": req.wallet_address}

        # Step 4: Store wallet ↔ UID mapping
        doc_ref.set({
            "uid": uid,
            "email": email,
            "linked_on": firestore.SERVER_TIMESTAMP
        })

        return {
            "status": "linked_successfully",
            "uid": uid,
            "wallet_address": req.wallet_address
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


