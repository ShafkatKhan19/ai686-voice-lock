"""Optional access code, for when the app is reachable from the internet.

Locally there is no code and the app opens straight away. On a public host,
set one and every visitor must type it before anything else is shown:

    Streamlit Community Cloud   App settings > Secrets:   ACCESS_CODE = "your-code"
    anywhere else               environment variable      VOICELOCK_ACCESS_CODE=your-code

Without a code, anyone with the link could delete the enrolled voice or add
their own, so always set one before sharing a public link.
"""
from __future__ import annotations

import hmac
import os
import time

MAX_TRIES = 8            # wrong codes allowed (across all visitors) per window
WINDOW_SECONDS = 300
_failures: list = []     # times of recent wrong attempts; shared by every session


def required_code() -> str:
    """The access code in force, or "" when the app is open."""
    code = os.environ.get("VOICELOCK_ACCESS_CODE", "").strip()
    if code:
        return code
    try:
        import streamlit as st
        return str(st.secrets.get("ACCESS_CODE", "")).strip()
    except Exception:      # no secrets file at all: the normal local case
        return ""


def seconds_locked() -> int:
    """How long new attempts are refused after too many wrong codes (0 = not locked)."""
    now = time.time()
    _failures[:] = [t for t in _failures if now - t < WINDOW_SECONDS]
    if len(_failures) < MAX_TRIES:
        return 0
    return int(WINDOW_SECONDS - (now - _failures[0])) + 1


def check(entered: str, code: str) -> bool:
    """Compare in constant time; count wrong attempts to slow down guessing."""
    if seconds_locked():
        return False
    ok = hmac.compare_digest(entered.strip().encode("utf-8"), code.encode("utf-8"))
    if not ok:
        _failures.append(time.time())
        time.sleep(0.6)
    return ok
