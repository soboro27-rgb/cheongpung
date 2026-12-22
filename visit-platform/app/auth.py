import bcrypt
from fastapi import Request, HTTPException
from sqlalchemy.orm import Session
from .models import User


def hash_pw(pw: str) -> str:
    return bcrypt.hashpw(pw.encode()[:72], bcrypt.gensalt()).decode()


def check_pw(pw: str, h: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode()[:72], h.encode())
    except ValueError:
        return False


def current_user(request: Request, db: Session):
    uid = request.session.get("uid")
    return db.get(User, uid) if uid else None


def is_staff(u):
    return bool(u and u.role == "staff")


def require_staff(request: Request, db: Session):
    u = current_user(request, db)
    if not is_staff(u):
        raise HTTPException(status_code=303, headers={"Location": "/login"})
    return u
