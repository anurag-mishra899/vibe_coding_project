"""Initialize the local SQLite database with a default user."""

import sys
from getpass import getpass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.database import init_db, session_context  # noqa: E402
from app.services.auth import create_user, get_user_by_username  # noqa: E402


def main() -> None:
    init_db()
    username = input("Enter initial username [admin]: ") or "admin"
    while True:
        password = getpass("Enter password [change-me]: ") or "change-me"
        if len(password) <= 72:
            break
        print("Password must be 72 characters or fewer. Please try again.")
    full_name = input("Full name [Finance Assistant]: ") or "Finance Assistant"
    email = input("Email [finance@example.com]: ") or "finance@example.com"

    with session_context() as session:
        existing = get_user_by_username(session, username)
        if existing:
            existing.password_hash = password
            existing.full_name = full_name
            existing.email = email
            session.add(existing)
            session.commit()
            session.refresh(existing)
            print(f"Updated user '{existing.username}' (id={existing.id}).")
            return

        user = create_user(
            session,
            username=username,
            password=password,
            full_name=full_name,
            email=email,
        )
        print(f"Created user '{user.username}' (id={user.id}).")


if __name__ == "__main__":
    main()
