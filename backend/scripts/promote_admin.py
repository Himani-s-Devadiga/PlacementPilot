
import sys
from pathlib import Path

# Add the backend directory to Python's import path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import SessionLocal
from app.models.user import User


def main():
    email = input(
        "Enter the verified account email to promote: "
    ).strip().lower()

    confirmation = input(
        f"Promote {email} to admin? Type YES to confirm: "
    ).strip()

    if confirmation != "YES":
        print("Operation cancelled.")
        return

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.email == email
        ).first()

        if user is None:
            print("Account not found.")
            return

        if not user.is_verified:
            print("Account must be email-verified first.")
            return

        if not user.is_active:
            print("Account must be active first.")
            return

        if user.role == "admin":
            print("This account is already an admin.")
            return

        user.role = "admin"
        db.commit()

        print("Admin role assigned successfully!")
        print(f"Account: {user.email}")
        print(f"Role: {user.role}")

    except Exception:
        db.rollback()
        print("Admin setup failed. No changes were committed.")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
