"""Provision an ESP32 device ID & key directly in Firestore (or Emulator).

Useful during development before the Admin Web Dashboard is built.

Usage (from backend/):
    .venv/bin/python scripts/provision_device.py --device-id esp32-mh-001
"""

import argparse
import secrets
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.auth.firebase_auth import hash_device_key  # noqa: E402
from app.db.firestore_repo import FirestoreRepository  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Provision an ESP32 device key in Firestore."
    )
    parser.add_argument(
        "--device-id",
        required=True,
        help="Unique device ID (e.g. esp32-mh-001)",
    )
    args = parser.parse_args()

    repo = FirestoreRepository()
    if repo.get_device(args.device_id) is not None:
        print(f"Error: device '{args.device_id}' already exists.", file=sys.stderr)
        return 1

    raw_key = secrets.token_urlsafe(24)
    repo.create_device(args.device_id, hash_device_key(raw_key))

    print(f"Provisioned deviceId: {args.device_id}")
    print(f"One-time deviceKey:   {raw_key}")
    print("Save both into firmware/cropguard_esp32/secrets.h and pair in the app.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
