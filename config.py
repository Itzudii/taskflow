import os

DATABASE_URL = "sqlite:///./task_manager.db"
JWT_SECRET_KEY = "dev-only-change-this-secret"
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
