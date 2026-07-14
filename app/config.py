import os

from dotenv import load_dotenv


load_dotenv()


class Config:
    """Central place for app settings.

    Reading from environment variables lets a real deployment use stronger
    secrets without changing the code students see in class.
    """

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "SQLALCHEMY_DATABASE_URI",
        "sqlite:///app.db",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "[EMAIL_ADDRESS]")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
    
