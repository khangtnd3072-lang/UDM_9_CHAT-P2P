import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


class Settings:
    def __init__(self):
        self.database_url = os.getenv("DATABASE_URL", "")
        if not self.database_url:
            raise ValueError("Thiếu DATABASE_URL. Hãy chạy python setup_env.py tại thư mục gốc.")
        self.analyzer_mode = os.getenv("ANALYZER_MODE", "pending")
        if self.analyzer_mode not in {"pending", "demo", "remote"}:
            raise ValueError("ANALYZER_MODE phải là pending, demo hoặc remote.")
        self.sms_analyzer_url = os.getenv("SMS_ANALYZER_URL", "")
        self.url_analyzer_url = os.getenv("URL_ANALYZER_URL", "")
        self.cors_origins = [
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "").split(",")
            if origin.strip()
        ]
