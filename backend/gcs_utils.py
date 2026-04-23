# gcs_utils.py
# Tiny wrapper around google-cloud-storage

import os, io
from google.cloud import storage

BUCKET = os.getenv("GCS_BUCKET", "rsa-user-keys")   # ← put in .env
_client: storage.Client | None = None


def _client_lazy() -> storage.Client:
    global _client
    if _client is None:
        # GOOGLE_APPLICATION_CREDENTIALS must be set (.json key file)
        _client = storage.Client()
    return _client


def blob(address: str, suffix: str) -> storage.Blob:
    """
    address = 0xAbc…
    suffix  = "public.pem" | "private.pem"
    """
    addr = address.lower()
    return _client_lazy().bucket(BUCKET).blob(f"{addr}/{suffix}")


# ---------- high-level helpers ----------

def write_keypair(addr: str, pub_pem: str, priv_pem: str) -> None:
    blob(addr, "public.pem").upload_from_string(pub_pem, content_type="text/plain")
    blob(addr, "private.pem").upload_from_string(priv_pem, content_type="text/plain")


def fetch_public(addr: str) -> str | None:
    b = blob(addr, "public.pem")
    if not b.exists():     # inexpensive metadata HEAD
        return None
    return b.download_as_text()

def fetch_private(addr: str) -> bytes:
    return blob(addr, "private.pem").download_as_bytes()
