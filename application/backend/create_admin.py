
from getpass import getpass

from database import SessionLocal
from user_models import User
from auth_utils import hash_password


def create_admin():
    db = SessionLocal()

    try:
        existing_admin = db.query(User).filter(
            User.role == "admin"
        ).first()

        if existing_admin:
            print("An Admin account already exists.")
            return

        name = input("Enter Admin name: ").strip()
        email = input("Enter Admin email: ").strip().lower()
        password = getpass("Enter Admin password: ")
        confirm_password = getpass("Confirm Admin password: ")

        if not name or not email:
            print("Name and email are required.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        if len(password) < 8:
            print("Password must contain at least 8 characters.")
            return

        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("This email is already registered.")
            return

        admin = User(
            name=name,
            email=email,
            hashed_password=hash_password(password),
            role="admin"
        )

        db.add(admin)
        db.commit()

        print("Admin account created successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
