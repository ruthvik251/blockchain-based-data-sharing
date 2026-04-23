# Blockchain-Based Data Sharing

A hybrid decentralized data-sharing platform that combines Ethereum smart contracts, IPFS, AES encryption, and RSA key exchange to support secure file sharing with on-chain access control and off-chain storage.

This repository contains the implementation behind the MSc thesis _A Blockchain-Based Data Sharing_ by Ruthvik Reddy Todupunuri.

## Highlights

- React frontend with Firebase authentication and MetaMask wallet connection
- FastAPI backend for encrypted upload, key wrapping, download, and wallet-link flows
- Solidity smart contract for file metadata, ownership, and per-user access permissions
- IPFS-based off-chain file storage to avoid large on-chain storage costs
- AES file encryption with RSA-based per-recipient key sharing
- Performance scripts and thesis report included for evaluation and documentation

## Architecture

```mermaid
flowchart LR
  U["User"] --> FE["React Frontend"]
  FE --> FB["Firebase Auth"]
  FE --> MM["MetaMask / Ethers.js"]
  FE --> BE["FastAPI Backend"]
  BE --> IPFS["IPFS Node"]
  FE --> SC["Ethereum Smart Contract"]
  BE --> SC
  BE --> GC["Firestore / Google Cloud"]
```

## Repository Structure

```text
.
|-- frontend/    React application
|-- backend/     FastAPI services, crypto flows, benchmarking scripts
|-- blockchain/  Hardhat workspace and Solidity contracts
`-- docs/        Thesis report
```

## Tech Stack

- Frontend: React, Material UI, Ethers.js, Firebase Auth, React Router
- Backend: FastAPI, Web3.py, Firebase Admin SDK, Firestore, Google Cloud Storage
- Blockchain: Solidity, Hardhat, Ganache
- Storage and Security: IPFS, AES-GCM, RSA-OAEP

## How The System Works

1. A user signs in through Firebase and connects MetaMask.
2. The backend generates or reuses an RSA key pair for the wallet address.
3. The frontend uploads a file to the backend.
4. The backend encrypts the file with AES, stores the encrypted payload in IPFS, and RSA-wraps the AES key for authorized users.
5. The smart contract stores the IPFS CID, metadata, uploader address, and encrypted key blobs.
6. When access is granted, the uploader re-wraps the AES key for another wallet.
7. Authorized users download the encrypted content from IPFS and decrypt it through the backend flow.

## Local Setup

### 1. Prerequisites

- Node.js and npm
- Python 3.10+
- Ganache running locally on `http://127.0.0.1:7545`
- IPFS daemon running locally
- Firebase project and service account credentials

### 2. Configure Environment Files

Create local environment files from the provided examples:

- `frontend/.env.example` -> `frontend/.env`
- `backend/.env.example` -> `backend/.env`
- `blockchain/.env.example` -> `blockchain/.env`

Files intentionally excluded from GitHub:

- Firebase service-account JSON files
- RSA private key material under `backend/rsa_keys/`
- local `.env` files
- generated performance CSV files
- local `node_modules`, Python virtual environments, and Hardhat artifacts

### 3. Install Dependencies

```bash
cd blockchain
npm install

cd ../frontend
npm install

cd ../backend
python -m venv env
env\Scripts\activate
pip install -r requirements.txt
```

### 4. Deploy The Smart Contract

```bash
cd blockchain
npx hardhat run scripts/deploy.js --network ganache
```

After deployment:

- copy the deployed contract address into `frontend/.env`
- copy the same address into `backend/.env`
- if the ABI changes, update the `contract_abi.json` copies used by the frontend and backend

### 5. Start The Backend

```bash
cd backend
env\Scripts\activate
uvicorn main:app --reload
```

### 6. Start The Frontend

```bash
cd frontend
npm start
```

The frontend runs on `http://localhost:3000` and expects the backend on `http://127.0.0.1:8000`.

## Thesis Report

The project report is included at [docs/A Blockchain-Based Data Sharing.pdf](docs/A%20Blockchain-Based%20Data%20Sharing.pdf).

## Notes

- The current implementation is designed for local development with Ganache and a locally running IPFS node.
- Firebase web config is exposed through environment variables in the frontend because it is part of the client-side configuration model.
- Sensitive credentials and generated cryptographic material are not committed in this repository.
