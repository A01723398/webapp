import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    APPLESEED_CHAT_ID = os.getenv("APPLESEED_CHAT_ID")

BASE_DIR = Path(__file__).resolve().parent
EVIDENCIAS_DIR = BASE_DIR / "evidencias"
UPLOADS_DIR = BASE_DIR / "static" / "uploads"
EVIDENCIAS_DIR.mkdir(exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_NAME = os.getenv("DB_NAME", "sat_db")
    DB_USER = os.getenv("DB_USER", "sat_user")
    DB_PASS = os.getenv("DB_PASS", "sat_password")
    SQL_ECHO = os.getenv("SQL_ECHO", "0") == "1"

    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    APPLESEED_CHAT_ID = os.getenv("APPLESEED_CHAT_ID", "")
    APP_BASE_URL = os.getenv("APP_BASE_URL", "http://127.0.0.1:5000")

    UMA_API_URL = "https://valoresuma.com.mx/api/v1/uma"
    FX_API_URL = "https://api.frankfurter.app/latest"
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_UPLOAD_EXTENSIONS = {"png", "jpg", "jpeg", "pdf", "html", "htm"}