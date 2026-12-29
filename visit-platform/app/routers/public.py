import re
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, Product, Wish, Thread, Photo, ThreadPhoto, LANGS, CATEGORIES
from ..auth import current_user, hash_pw, check_pw, read_invite_token
from ..web import render, flash
from .. import config
from ..ranking import sort_servers, sort_memory

router = APIRouter()
VISIBLE = ("published", "negotiating", "agreed", "soldout")   # soldout = 품절 표시(취소선, 가격 없음)
PAGE = 50


@router.get("/")
def home(request: Request, cat: str = "", q: str = "", page: int = 1, db: Session = Depends(get_db)):
    user = current_user(request, db)
    stmt = select(Product).where(Product.status.in_(VISIBLE))
    if cat in CATEGORIES:
        stmt = stmt.where(Product.category == cat)
    terms = [x.lower() for x in re.split(r"[\s,]+", q.strip()) if x]
    if terms:
        stmt = stmt.where(or_(*[Product.search.like(f"%{x}%") for x in terms]))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    pages = (total + PAGE - 1) // PAGE
    grouped = cat in ("server", "memory")
    if grouped:   # 서버 본체·메모리: 브랜드별 묶음 (전부 읽어 파이썬에서 정렬)
        items = (sort_servers if cat == "server" else sort_memory)(db.scalars(stmt).all())
        per = 300   # 브랜드 묶음이 한 화면에 이어서 보이도록 크게
        out, grp = [], []                      # 브랜드 묶음 안에서 품절 표시는 맨 뒤로
        for p in items + [None]:
            if p is None or (grp and p._brand != grp[0]._brand):
                out += [x for x in grp if x.status != "soldout"] + [x for x in grp if x.status == "soldout"]
                grp = []
            if p is not None:
                grp.append(p)
        items = out[(max(page, 1) - 1) * per:max(page, 1) * per]
        pages = (total + per - 1) // per
    else:
        items = db.scalars(stmt.order_by(Product.category, Product.title_ko).limit(PAGE).offset((max(page, 1) - 1) * PAGE)).all()
    counts = dict(db.execute(select(Product.category, func.count()).where(Product.status.in_(VISIBLE), Product.status != "soldout").group_by(Product.category)).all())
    offered = set()
    if user:
        offered = set(db.scalars(select(Thread.product_id).where(Thread.buyer_id == user.id, Thread.kind == "offer")))
    return render(request, "list.html", user, items=items, cat=cat, q=q, page=page, total=total, pages=pages, offered=offered, grouped=grouped, counts=counts)


@router.get("/p/{pid}")
def detail(pid: int, request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    p = db.get(Product, pid)
    if not p or p.status not in VISIBLE:
        return RedirectResponse("/", 303)
    wished = threads = None
    if user:
        wished = db.scalar(select(Wish).where(Wish.user_id == user.id, Wish.product_id == pid)) is not None
        threads = db.scalars(select(Thread).where(Thread.buyer_id == user.id, Thread.product_id == pid).order_by(Thread.id.desc())).all()
    return render(request, "detail.html", user, p=p, wished=wished, threads=threads or [])


@router.get("/lang/{code}")
def set_lang(code: str, request: Request, db: Session = Depends(get_db)):
    resp = RedirectResponse(request.headers.get("referer") or "/", 303)
    if code in LANGS:
        resp.set_cookie("lang", code, max_age=3600 * 24 * 365, samesite="lax")
        u = current_user(request, db)
        if u:
            u.lang = code
            db.commit()
    return resp


@router.get("/signup")
def signup_form(request: Request, db: Session = Depends(get_db)):
    return render(request, "signup.html", current_user(request, db), err=None, form={})


@router.post("/signup")
def signup(request: Request, email: str = Form(...), password: str = Form(...), company: str = Form(...),
           country: str = Form(""), lang: str = Form("ko"), db: Session = Depends(get_db)):
    email = email.strip().lower()
    form = dict(email=email, company=company.strip(), country=country.strip(), lang=lang)
    err = None
    if "@" not in email or not company.strip():
        err = "bad_input"
    elif len(password) < 8:
        err = "short_pw"
    elif db.scalar(select(User).where(User.email == email)):
        err = "dup_email"
    if err:
        return render(request, "signup.html", None, err=err, form=form)
    u = User(email=email, pw_hash=hash_pw(password), company=company.strip()[:200], country=country.strip()[:100],
             lang=lang if lang in LANGS else "ko")
    db.add(u)
    db.commit()
    request.session["uid"] = u.id
    flash(request, "signup_done")
    resp = RedirectResponse("/", 303)
    resp.set_cookie("lang", u.lang, max_age=3600 * 24 * 365, samesite="lax")
    return resp


@router.get("/login")
def login_form(request: Request, db: Session = Depends(get_db)):
    return render(request, "login.html", current_user(request, db), err=None)


@router.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == email.strip().lower()))
    if not u or not check_pw(password, u.pw_hash):
        return render(request, "login.html", None, err="bad_login")
    request.session["uid"] = u.id
    nxt = request.session.pop("next", None)
    if nxt and nxt.startswith("/") and not nxt.startswith("//") and u.role != "staff":
        return RedirectResponse(nxt, 303)
    return RedirectResponse("/staff" if u.role == "staff" else "/", 303)


@router.get("/invite/{token}")
def invite_login(token: str, request: Request, db: Session = Depends(get_db)):
    """직원이 보낸 접속 링크. 14일 안에 누르면 바로 로그인."""
    uid = read_invite_token(token)
    u = db.get(User, uid) if uid else None
    if not u or u.role != "buyer" or u.status != "approved":
        return RedirectResponse("/login", 303)
    request.session.clear()
    request.session["uid"] = u.id
    resp = RedirectResponse("/", 303)
    resp.set_cookie("lang", u.lang, max_age=3600 * 24 * 365, samesite="lax")
    return resp


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", 303)


@router.get("/img/{photo_id}")
def img(photo_id: int, request: Request, t: int = 0, db: Session = Depends(get_db)):
    ph = db.get(Photo, photo_id)
    prod = db.get(Product, ph.product_id) if ph else None
    if not prod:
        return Response(status_code=404)
    if prod.status not in VISIBLE:  # 비공개·판매완료 상품 사진은 직원만
        u = current_user(request, db)
        if not (u and u.role == "staff"):
            return Response(status_code=404)
    return Response(ph.thumb if t else ph.data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


@router.get("/tphoto/{photo_id}")
def tphoto(photo_id: int, request: Request, t: int = 0, db: Session = Depends(get_db)):
    """직원이 고객 요청에 올려준 실물사진: 요청한 고객 본인과 직원만."""
    ph = db.get(ThreadPhoto, photo_id)
    u = current_user(request, db)
    th = db.get(Thread, ph.thread_id) if ph else None
    if not (th and u and (u.role == "staff" or th.buyer_id == u.id)):
        return Response(status_code=404)
    return Response(ph.thumb if t else ph.data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


@router.get("/healthz")
def healthz():
    return {"ok": True}
