"""Set the access code for the cloud copy of the app.

    python scripts/set_access_code.py              # make a random code
    python scripts/set_access_code.py --ask        # type your own (not shown)

Only a hash of the code is written (to .streamlit/access_hash.txt), so the
file is safe to commit and push. The code itself is printed once: keep it.
"""
from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import access  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Set the access code for the cloud copy.")
    parser.add_argument("--ask", action="store_true", help="type your own code instead of a random one")
    args = parser.parse_args()

    if args.ask:
        code = getpass.getpass("New access code (at least 8 letters or digits): ")
        if len(access.normalize(code)) < 8:
            print("Too short. Use at least 8 letters or digits.")
            return 1
    else:
        code = access.new_code()
        print(f"Access code: {code}")
    access.HASH_FILE.parent.mkdir(parents=True, exist_ok=True)
    access.HASH_FILE.write_text(access.make_hash(code) + "\n", encoding="utf-8")
    print(f"Saved its hash to {access.HASH_FILE}. Commit and push that file to apply it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
