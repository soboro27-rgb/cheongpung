import os
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE.parent / 'kss.db'}")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

# Postgres 를 다른 서비스와 같이 쓸 때 우리 테이블만 이 스키마 안에 만든다 (SQLite 에서는 무시)
DB_SCHEMA = os.getenv("DB_SCHEMA", "kss")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")

# 직원 계정 시드 (없으면 첫 실행 때 한 번 만든다)
STAFF_EMAIL = os.getenv("STAFF_EMAIL", "")
STAFF_PASSWORD = os.getenv("STAFF_PASSWORD", "")
SITE_URL = os.getenv("SITE_URL", "http://localhost:8000").rstrip("/")
SITE_NAME = "Korea Server Stock"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"
