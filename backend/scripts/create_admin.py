"""Create the first FarmTwin administrator from an explicit setup step.

No default account or hard-coded password exists (SEC-307).
Usage (from backend/):
    set FT_SECRET_KEY before running.
    python scripts/create_admin.py --username admin
The password is read with getpass, or from FT_ADMIN_PASSWORD for test setup.
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.database.session import get_session_factory  # noqa: E402
from app.services.bootstrap_service import create_initial_admin  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Create the first FarmTwin administrator")
    parser.add_argument("--username", required=True)
    parser.add_argument("--email", default=None)
    parser.add_argument("--full-name", default=None)
    args = parser.parse_args()

    get_settings()
    password = os.environ.get("FT_ADMIN_PASSWORD")
    if not password:
        password = getpass.getpass("Administrator password: ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords do not match", file=sys.stderr)
            return 2

    db = get_session_factory()()
    try:
        user = create_initial_admin(
            db,
            username=args.username.strip(),
            password=password,
            email=args.email,
            full_name=args.full_name,
        )
        print(f"Administrator created: id={user.id} username={user.username}")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
