import argparse
import getpass
import sys

from app.core.security import hash_password
from app.db.database import Base, SessionLocal, engine
from app.models.db_models import User


def create_admin(email: str, password: str, full_name: str | None) -> int:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        normalized = email.strip().lower()
        existing = db.query(User).filter(User.email == normalized).first()
        if existing:
            existing.role = "admin"
            existing.is_active = True
            if password:
                existing.password_hash = hash_password(password)
            if full_name:
                existing.full_name = full_name
            db.commit()
            print(f"Updated existing user '{normalized}' to role='admin'.")
            return 0

        if len(password) < 8:
            print("Error: Password must be at least 8 characters.", file=sys.stderr)
            return 1

        user = User(
            email=normalized,
            full_name=full_name,
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
        )
        db.add(user)
        db.commit()
        print(f"Created admin user '{normalized}'.")
        return 0
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="SevaAI administrative CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    admin_cmd = sub.add_parser("create-admin", help="Create or promote an admin user")
    admin_cmd.add_argument("--email", required=True, help="Admin email address")
    admin_cmd.add_argument("--name", default="SevaAI Administrator", help="Full name")
    admin_cmd.add_argument("--password", default=None, help="Password (prompted if omitted)")

    args = parser.parse_args()
    if args.command == "create-admin":
        password = args.password or getpass.getpass("Admin password (min 8 chars): ")
        return create_admin(args.email, password, args.name)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
