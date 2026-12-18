"""Put the lock online for a demo, straight from this computer.

    python share.py        (or share.bat on Windows)

What it does
    1. Starts a second copy of the app that asks every visitor for an access
       code. Your normal local copy (run.bat) keeps working without a code.
    2. Opens a Cloudflare "quick tunnel" to that copy and prints the public
       https link. The microphone works on that link from any phone or laptop.

The link works for as long as this window stays open and the computer stays
awake. Each run makes a new link and, unless you set your own, a new code.

Needs cloudflared (free, no account needed for quick tunnels):
https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/

To use your own code instead of a random one, set the environment variable
VOICELOCK_ACCESS_CODE before running this.
"""
from __future__ import annotations

import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LINK_FILE = ROOT / "data" / "share-link.txt"
LINK_PATTERN = re.compile(r"https://[-a-z0-9]+\.trycloudflare\.com")
WINDOWS_PATHS = [r"C:\Program Files (x86)\cloudflared\cloudflared.exe",
                 r"C:\Program Files\cloudflared\cloudflared.exe"]


def find_cloudflared() -> str:
    found = shutil.which("cloudflared")
    if found:
        return found
    for candidate in WINDOWS_PATHS:
        if Path(candidate).exists():
            return candidate
    raise SystemExit(
        "cloudflared was not found. Install it (free) from\n"
        "  https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/\n"
        "then run this again.")


def is_listening(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def free_port(first: int = 8601, tries: int = 20) -> int:
    for port in range(first, first + tries):
        if not is_listening(port):
            return port
    raise SystemExit("No free port found between 8601 and 8620.")


def keep_awake() -> None:
    """On Windows, stop the PC from going to sleep while the link is live.

    The setting lasts only as long as this program runs.
    """
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
        except Exception:
            pass


def stop(process) -> None:
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()


def main() -> int:
    cloudflared = find_cloudflared()
    keep_awake()
    digits = f"{secrets.randbelow(10 ** 8):08d}"                    # 8 random digits, easy to type on a phone
    code = os.environ.get("VOICELOCK_ACCESS_CODE", "").strip() or f"{digits[:4]}-{digits[4:]}"
    port = free_port()
    env = dict(os.environ, VOICELOCK_ACCESS_CODE=code, VOICELOCK_COMPACT="0")   # this is a PC: full models

    print("Starting the public copy of the app ...", flush=True)
    app = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"),
         "--server.port", str(port), "--server.headless", "true",
         "--server.address", "localhost", "--browser.gatherUsageStats", "false"],
        cwd=str(ROOT), env=env)
    tunnel = None
    try:
        deadline = time.time() + 90
        while time.time() < deadline and app.poll() is None and not is_listening(port):
            time.sleep(0.5)
        if app.poll() is not None or not is_listening(port):
            print("The app did not start. Scroll up for the error message.")
            return 1

        print("Opening the tunnel ...", flush=True)
        tunnel = subprocess.Popen(
            [cloudflared, "tunnel", "--url", f"http://localhost:{port}", "--no-autoupdate"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        link = {"url": ""}

        def watch() -> None:        # cloudflared prints the link among its log lines
            for line in tunnel.stdout:
                match = LINK_PATTERN.search(line)
                if match and not link["url"]:
                    link["url"] = match.group()

        threading.Thread(target=watch, daemon=True).start()
        deadline = time.time() + 60
        while time.time() < deadline and not link["url"] and tunnel.poll() is None:
            time.sleep(0.5)
        if not link["url"]:
            print("The tunnel did not give a link. Check the internet connection and try again.")
            return 1

        LINK_FILE.parent.mkdir(parents=True, exist_ok=True)
        LINK_FILE.write_text(f"link: {link['url']}\naccess code: {code}\n"
                             f"started: {time.strftime('%Y-%m-%d %H:%M')}\n", encoding="utf-8")
        print("\n" + "=" * 62)
        print(f"  Public link:   {link['url']}")
        print(f"  Access code:   {code}")
        print("=" * 62)
        print("Open the link on any device and type the code. Allow the microphone.")
        print("Keep this window open and the computer awake. Press Ctrl+C to stop.\n", flush=True)

        while app.poll() is None and tunnel.poll() is None:
            time.sleep(1)
        print("The app or the tunnel stopped.")
        return 1
    except KeyboardInterrupt:
        print("\nStopping ...")
        return 0
    finally:
        stop(tunnel)
        stop(app)
        LINK_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
