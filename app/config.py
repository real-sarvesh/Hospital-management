import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration loaded from environment with local defaults."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-hospital-secret-key-change-in-prod")
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "medicare_hospital")
    MONGO_TIMEOUT_MS = int(os.getenv("MONGO_TIMEOUT_MS", "2500"))
