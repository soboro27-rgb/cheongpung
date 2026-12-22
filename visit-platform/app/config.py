import os
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE.parent / 'kss.db'}")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
TRANSLATE_MODEL = os.getenv("TRANSLATE_MODEL", "claude-haiku-5-5")
VISION_MODEL = os.getenv("VISION_MODEL", "claude-sonnet-5-5")

# 직원 계정 시드 (없으면 첫 실행 때 한 번 만든다)
STAFF_EMAIL = os.getenv("STAFF_EMAIL", "")
STAFF_PASSWORD = os.getenv("STAFF_PASSWORD", "")
# 새 제안·문의 알림을 받을 주소 (없으면 STAFF_EMAIL)
NOTIFY_EMAIL = os.getenv("NOTIFY_EMAIL", "") or STAFF_EMAIL

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)
SITE_URL = os.getenv("SITE_URL", "http://localhost:8000")
SITE_NAME = "Korea Server Stock"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"
