"""Grant or revoke the Firebase Auth `admin: true` custom claim by user email or UID.

Usage (from backend/):
    .venv/bin/python scripts/set_admin_claim.py --email you@example.com
"""

import argparse
import sys
from pathlib import Path

from firebase_admin import auth as firebase_auth

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.firebase_app import get_firebase_app  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Set or clear the Firebase Auth admin custom claim."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--email", help="Google account email signed into Firebase Auth")
    group.add_argument("--uid", help="Firebase Auth UID")
    parser.add_argument(
        "--revoke",
        action="store_true",
        help="Remove admin claim instead of granting it",
    )
    args = parser.parse_args()

    app = get_firebase_app()
    user = (
        firebase_auth.get_user_by_email(args.email, app=app)
        if args.email
        else firebase_auth.get_user(args.uid, app=app)
    )

    claims = dict(user.custom_claims or {})
    if args.revoke:
        claims.pop("admin", None)
    else:
        claims["admin"] = True

    firebase_auth.set_custom_user_claims(user.uid, claims, app=app)
    state = "revoked" if args.revoke else "granted"
    print(f"Admin claim {state} for uid={user.uid} (email={user.email}).")
    print("Sign out and sign back in to the Admin dashboard to refresh the ID token.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
