import os
from typing import Optional
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL: str = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY: str = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")

# Lazy-loaded client — not created at import time so the server can boot
# even with placeholder credentials (fails at first actual DB call instead)
_client: Optional[Client] = None


import re
import supabase._sync.client
original_match = re.match

def fake_match(pattern, string, flags=0):
    if pattern == r'^[A-Za-z0-9-_=]+\.[A-Za-z0-9-_=]+\.?[A-Za-z0-9-_.+/=]*$':
        return True # Bypass JWT validation for new sb_ keys
    return original_match(pattern, string, flags)

supabase._sync.client.re.match = fake_match

def get_supabase() -> Client:
    """Return the shared Supabase client (created on first call)."""
    global _client
    if _client is None:
        if not SUPABASE_URL or not SUPABASE_KEY or "YOUR_PROJECT_ID" in SUPABASE_URL:
            raise RuntimeError(
                "Supabase credentials not set. Please fill in SUPABASE_URL and "
                "SUPABASE_SERVICE_ROLE_KEY in your .env file."
            )
        _client = create_client(SUPABASE_URL, SUPABASE_KEY)
    return _client


# ---------------------------------------------------------------------------
# Quick connection test — called once at startup via main.py
# ---------------------------------------------------------------------------
def test_connection() -> bool:
    """
    Attempt to read the settings table to confirm connectivity.
    Returns True on success, False on failure (so startup is never blocked).
    """
    if not SUPABASE_URL or not SUPABASE_KEY or "YOUR_PROJECT_ID" in SUPABASE_URL:
        print("[DB] Supabase credentials are placeholders - skipping connection test.")
        print("[DB] Fill in your real credentials in .env and restart the server.")
        return False
    try:
        client = get_supabase()
        result = client.table("settings").select("*").limit(1).execute()
        print("[DB] Supabase connection OK - settings row:", result.data)
        return True
    except Exception as exc:
        print(f"[DB] Supabase connection FAILED: {exc}")
        return False
