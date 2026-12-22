from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from .config import DATABASE_URL, DB_SCHEMA

IS_SQLITE = DATABASE_URL.startswith("sqlite")
kw = {"connect_args": {"check_same_thread": False}} if IS_SQLITE else {
    "pool_pre_ping": True, "connect_args": {"options": f"-csearch_path={DB_SCHEMA}"}}
engine = create_engine(DATABASE_URL, **kw)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
