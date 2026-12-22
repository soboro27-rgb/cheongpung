import logging, secrets
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import select
from . import config
from sqlalchemy import text
from .database import Base, engine, SessionLocal, IS_SQLITE
from .models import User
from .auth import hash_pw
from .routers import public, buyer, staff

logging.basicConfig(level=logging.INFO)
app = FastAPI(title=config.SITE_NAME)
app.add_middleware(SessionMiddleware, secret_key=config.SECRET_KEY, same_site="lax",
                   https_only=config.COOKIE_SECURE, max_age=60 * 60 * 24 * 30)
app.mount("/static", StaticFiles(directory=str(config.BASE / "static")), name="static")
app.include_router(public.router)
app.include_router(buyer.router)
app.include_router(staff.router)


@app.on_event("startup")
def startup():
    if not IS_SQLITE:
        with engine.begin() as c:
            c.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{config.DB_SCHEMA}"'))
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if config.STAFF_EMAIL and config.STAFF_PASSWORD:
            u = db.scalar(select(User).where(User.email == config.STAFF_EMAIL.lower()))
            if not u:
                db.add(User(email=config.STAFF_EMAIL.lower(), pw_hash=hash_pw(config.STAFF_PASSWORD), company="Staff",
                            role="staff", status="approved", lang="ko"))
                db.commit()
        elif not db.scalar(select(User).where(User.role == "staff")):
            pw = secrets.token_urlsafe(9)
            db.add(User(email="admin@local.test", pw_hash=hash_pw(pw), company="Staff", role="staff", status="approved"))
            db.commit()
            logging.warning("개발용 직원 계정 생성: admin@local.test / %s  (운영에서는 STAFF_EMAIL, STAFF_PASSWORD 환경변수를 설정할 것)", pw)
