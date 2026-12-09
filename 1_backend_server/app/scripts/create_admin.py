"""Create an Admin account. Admins cannot register through the public API.

Run from the backend folder:   python -m app.scripts.create_admin
You will be asked for a name, phone number and password (the password is not shown).
"""
import getpass
import sys
from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError

from app.database import ensure_indexes, get_db
from app.security import hash_password
from app.validators import normalize_email, normalize_phone


def main() -> int:
    print("Create an Admin account for Krishak Sathi")
    name = " ".join(input("Full name: ").split())
    phone_raw = input("Mobile number (e.g. 98XXXXXXXX): ")
    email_raw = input("Email (optional, press Enter to skip): ").strip()
    password = getpass.getpass("Password (at least 8 characters): ")
    again = getpass.getpass("Type the password again: ")

    try:
        phone = normalize_phone(phone_raw)
        email = normalize_email(email_raw) if email_raw else None
    except ValueError as error:
        print(f"Problem: {error}")
        return 1
    if len(name) < 2:
        print("Problem: enter a name.")
        return 1
    if len(password) < 8 or len(password) > 128:
        print("Problem: the password must be 8 to 128 characters.")
        return 1
    if password != again:
        print("Problem: the two passwords are different.")
        return 1

    now = datetime.now(timezone.utc)
    doc = {
        "role": "admin",
        "full_name": name,
        "phone": phone,
        "password_hash": hash_password(password),
        "language": "en",
        "status": "active",
        "created_at": now,
        "updated_at": now,
    }
    if email:
        doc["email"] = email
    db = get_db()
    ensure_indexes(db)
    try:
        db.users.insert_one(doc)
    except DuplicateKeyError:
        print("Problem: that phone number or email is already registered.")
        return 1
    print(f"Admin account created for {phone}. You can now log in at /docs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
