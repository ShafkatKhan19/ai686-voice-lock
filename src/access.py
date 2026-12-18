"""Access code, for when the app is reachable from the internet.

A public link means anyone who finds it could open the app, so a visitor must
type a code before anything else is shown. Three situations:

    On your own computer (run.bat / run.py)
        No code. run.py marks the app as local.

    Shared from your computer (share.bat / share.py)
        A fresh random code for each run, printed next to the link.

    On a cloud host (Streamlit Community Cloud, ...)
        The code whose hash is stored in .streamlit/access_hash.txt. Only the
        hash is in the repository: it lets the app check a code without the
        code itself ever being published. Set a new one with
            python scripts/set_access_code.py
        and push the change.

A code given through the environment variable VOICELOCK_ACCESS_CODE or the
Streamlit secret ACCESS_CODE takes priority over the stored hash.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
from pathlib import Path
from typing import Optional, Tuple

HASH_FILE = Path(__file__).resolve().parent.parent / ".streamlit" / "access_hash.txt"
ITERATIONS = 200_000     # PBKDF2 rounds: slow enough to make guessing the hash impractical
ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"   # no look-alikes (i, l, o, 0, 1)

MAX_TRIES = 8            # wrong codes allowed (across all visitors) per window
WINDOW_SECONDS = 300
_failures: list = []     # times of recent wrong attempts; shared by every session


def normalize(code: str) -> str:
    """Codes are compared without case, spaces or dashes."""
    return "".join(ch for ch in code.lower() if ch.isalnum())


def new_code() -> str:
    """A random code like 'k7qm4-txp9d' (about 50 bits)."""
    raw = "".join(secrets.choice(ALPHABET) for _ in range(10))
    return f"{raw[:5]}-{raw[5:]}"


def make_hash(code: str, salt: Optional[bytes] = None) -> str:
    """'pbkdf2_sha256$rounds$salt$digest' for the given code."""
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", normalize(code).encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def _plain_code() -> str:
    code = os.environ.get("VOICELOCK_ACCESS_CODE", "").strip()
    if code:
        return code
    try:
        import streamlit as st
        return str(st.secrets.get("ACCESS_CODE", "")).strip()
    except Exception:      # no secrets file at all: the normal case
        return ""


def _stored_hash() -> Optional[Tuple[int, bytes, bytes]]:
    try:
        scheme, rounds, salt, digest = HASH_FILE.read_text(encoding="utf-8").strip().split("$")
        if scheme != "pbkdf2_sha256":
            return None
        return int(rounds), bytes.fromhex(salt), bytes.fromhex(digest)
    except (OSError, ValueError):
        return None


def enabled() -> bool:
    """True when visitors must type a code."""
    if _plain_code():
        return True
    if os.environ.get("VOICELOCK_LOCAL") == "1":
        return False
    return _stored_hash() is not None


def seconds_locked() -> int:
    """How long new attempts are refused after too many wrong codes (0 = not locked)."""
    now = time.time()
    _failures[:] = [t for t in _failures if now - t < WINDOW_SECONDS]
    if len(_failures) < MAX_TRIES:
        return 0
    return int(WINDOW_SECONDS - (now - _failures[0])) + 1


def check(entered: str) -> bool:
    """Is this the right code? Wrong attempts are counted to slow down guessing."""
    if seconds_locked():
        return False
    plain = _plain_code()
    if plain:
        ok = hmac.compare_digest(normalize(entered).encode("utf-8"), normalize(plain).encode("utf-8"))
    else:
        stored = _stored_hash()
        if stored is None:
            return False
        rounds, salt, digest = stored
        attempt = hashlib.pbkdf2_hmac("sha256", normalize(entered).encode("utf-8"), salt, rounds)
        ok = hmac.compare_digest(attempt, digest)
    if not ok:
        _failures.append(time.time())
        time.sleep(0.6)
    return ok
