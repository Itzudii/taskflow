import os
from sqlalchemy import select
from database import Base, engine, SessionLocal
from models import User, Role
from security import hash_password

def main():
    email = os.getenv("ADMIN_EMAIL","aditya2004@gmail.com")
    password = os.getenv("ADMIN_PASSWORD","adityapatel@2004")
    name = os.getenv("ADMIN_NAME", "System Admin")
    if not email or not password:
        raise SystemExit("Set ADMIN_EMAIL and ADMIN_PASSWORD environment variables first.")
    if len(password) < 12:
        raise SystemExit("Use an admin password with at least 12 characters.")
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.email == email.lower()))
        if existing:
            raise SystemExit("That email already exists; no admin was created.")
        admin = User(name=name, email=email.lower(), password_hash=hash_password(password), role=Role.ADMIN)
        db.add(admin)
        db.commit()
        print(f"Admin created: {email.lower()}")

if __name__ == "__main__":
    main()
