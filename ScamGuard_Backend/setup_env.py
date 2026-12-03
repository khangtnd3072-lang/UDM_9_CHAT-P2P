"""Tạo cấu hình phát triển, giữ nguyên tệp .env đã có."""
import secrets
from pathlib import Path

root = Path(__file__).resolve().parent
env_file = root / ".env"
password = secrets.token_urlsafe(24)
content = (
    "POSTGRES_USER=scamguard\n"
    f"POSTGRES_PASSWORD={password}\n"
    "POSTGRES_DB=scamguard\n"
    f"DATABASE_URL=postgresql://scamguard:{password}@localhost:5432/scamguard\n"
    "ANALYZER_MODE=demo\n"
    "SMS_ANALYZER_URL=\n"
    "URL_ANALYZER_URL=\n"
    "CORS_ORIGINS=http://localhost:3000,http://localhost:5173\n"
)
try:
    with env_file.open("x", encoding="utf-8") as target:
        target.write(content)
    print("Đã tạo .env cho phát triển. Chế độ phân tích hiện tại là demo.")
except FileExistsError:
    print("Đã có .env. Giữ nguyên cấu hình hiện tại.")
