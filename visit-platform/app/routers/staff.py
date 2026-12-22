import re
from fastapi import APIRouter, Depends, Request, Form, UploadFile, File
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, Product, Photo, Thread, Message, now, CATEGORIES
from ..auth import require_staff
from ..web import render, flash, make_photo
from ..i18n import SPEC_FIELDS, tr
from ..translate import translate, spec_from_photo
from .. import notify, config
from .buyer import _add_message

router = APIRouter(prefix="/staff")
HANGUL = re.compile(r"[가-힣]")


# ---------- 받은 제안·문의함 ----------
@router.get("")
def inbox(request: Request, tab: str = "all", db: Session = Depends(get_db)):
    u = require_staff(request, db)
    stmt = select(Thread).order_by(Thread.staff_unread.desc(), Thread.updated_at.desc())
    if tab in ("offer", "inquiry"):
        stmt = stmt.where(Thread.kind == tab)
    threads = db.scalars(stmt.limit(300)).all()
    pending_users = db.scalar(select(func.count()).select_from(User).where(User.status == "pending", User.role == "buyer"))
    return render(request, "staff/inbox.html", u, threads=threads, tab=tab, pending_users=pending_users)


@router.get("/t/{tid}")
def thread(tid: int, request: Request, db: Session = Depends(get_db)):
    u = require_staff(request, db)
    th = db.get(Thread, tid)
    if not th:
        return RedirectResponse("/staff", 303)
    if th.staff_unread:
        th.staff_unread = False
        db.commit()
    others = db.scalars(select(Thread).where(Thread.product_id == th.product_id, Thread.id != tid, Thread.kind == "offer").order_by(Thread.id.desc())).all()
    return render(request, "staff/thread.html", u, th=th, others=others)


@router.post("/t/{tid}/reply")
def reply(tid: int, request: Request, message: str = Form(...), db: Session = Depends(get_db)):
    require_staff(request, db)
    th = db.get(Thread, tid)
    if th and message.strip():
        _add_message(db, th, "staff", message[:3000], "ko")
        if th.kind == "inquiry":
            th.status = "answered"
        th.buyer_unread = True
        th.updated_at = now()
        db.commit()
        _mail_buyer(th, message)
    return RedirectResponse(f"/staff/t/{tid}", 303)


def _mail_buyer(th, ko_text):
    lang = th.buyer.lang
    msg = th.messages[-1].texts.get(lang) if th.messages and th.messages[-1].texts else None
    body = (msg or ko_text) + f"\n\n{config.SITE_URL}/t/{th.id}"
    notify.send(th.buyer.email, f"[{config.SITE_NAME}] {th.product.title(lang)}", body)


@router.post("/t/{tid}/decide")
def decide(tid: int, request: Request, action: str = Form(...), counter_price: int | None = Form(None),
           message: str = Form(""), db: Session = Depends(get_db)):
    require_staff(request, db)
    th = db.get(Thread, tid)
    if not th or th.kind != "offer":
        return RedirectResponse("/staff", 303)
    p = th.product
    if action == "accept":
        th.status = "accepted"
        if p.status in ("published", "negotiating"):
            p.status = "agreed"
    elif action == "counter" and counter_price and counter_price > 0:
        th.status = "countered"
        th.counter_price = counter_price
    elif action == "reject":
        th.status = "rejected"
        still = db.scalar(select(func.count()).select_from(Thread).where(
            Thread.product_id == p.id, Thread.id != th.id, Thread.kind == "offer", Thread.status.in_(("pending", "countered"))))
        if p.status == "negotiating" and not still:
            p.status = "published"
    else:
        return RedirectResponse(f"/staff/t/{tid}", 303)
    if message.strip():
        _add_message(db, th, "staff", message[:3000], "ko")
    th.buyer_unread = True
    th.updated_at = now()
    db.commit()
    lang = th.buyer.lang
    label = {"accept": tr("st_accepted", lang), "counter": f"{tr('st_countered', lang)}: ₩{counter_price:,}" if counter_price else "", "reject": tr("st_rejected", lang)}[action]
    extra = th.messages[-1].texts.get(lang, "") if message.strip() and th.messages and th.messages[-1].texts else ""
    notify.send(th.buyer.email, f"[{config.SITE_NAME}] {th.product.title(lang)} — {label}", f"{label}\n{extra}\n\n{config.SITE_URL}/t/{th.id}")
    return RedirectResponse(f"/staff/t/{tid}", 303)


# ---------- 가입 승인 ----------
@router.get("/users")
def users(request: Request, db: Session = Depends(get_db)):
    u = require_staff(request, db)
    rows = db.scalars(select(User).where(User.role == "buyer").order_by(User.status.desc(), User.id.desc())).all()
    return render(request, "staff/users.html", u, rows=rows)


@router.post("/users/{uid}/{action}")
def user_action(uid: int, action: str, request: Request, db: Session = Depends(get_db)):
    require_staff(request, db)
    t = db.get(User, uid)
    if t and t.role == "buyer" and action in ("approve", "reject"):
        t.status = "approved" if action == "approve" else "rejected"
        db.commit()
        if action == "approve":
            notify.send(t.email, f"[{config.SITE_NAME}] " + tr("st_accepted", t.lang), f"{config.SITE_URL}/")
    return RedirectResponse("/staff/users", 303)


# ---------- 상품 ----------
@router.get("/products")
def products(request: Request, cat: str = "", db: Session = Depends(get_db)):
    u = require_staff(request, db)
    stmt = select(Product).order_by(Product.updated_at.desc())
    if cat in CATEGORIES:
        stmt = stmt.where(Product.category == cat)
    return render(request, "staff/products.html", u, items=db.scalars(stmt.limit(500)).all(), cat=cat)


@router.get("/products/new")
def product_new(request: Request, cat: str = "memory", db: Session = Depends(get_db)):
    u = require_staff(request, db)
    return render(request, "staff/product_form.html", u, p=None, cat=cat if cat in CATEGORIES else "memory")


@router.get("/products/{pid}")
def product_edit(pid: int, request: Request, db: Session = Depends(get_db)):
    u = require_staff(request, db)
    p = db.get(Product, pid)
    if not p:
        return RedirectResponse("/staff/products", 303)
    return render(request, "staff/product_form.html", u, p=p, cat=p.category)


async def _tr_product(p: Product):
    for lang in ("en", "zh"):
        src_t = p.title_ko if HANGUL.search(p.title_ko) else None
        setattr(p, f"title_{lang}", (translate(src_t, "ko", lang) or p.title_ko) if src_t else p.title_ko)
        n = p.note_ko.strip()
        setattr(p, f"note_{lang}", (translate(n, "ko", lang) or "") if n else "")


@router.post("/products/save")
async def product_save(request: Request, db: Session = Depends(get_db)):
    require_staff(request, db)
    f = await request.form()
    cat = f.get("category")
    if cat not in CATEGORIES:
        return RedirectResponse("/staff/products", 303)
    pid = f.get("id")
    p = db.get(Product, int(pid)) if pid else None
    if not p:
        p = Product(category=cat, title_ko="")
        db.add(p)
    specs = {k: (f.get(f"spec_{k}") or "").strip() for k, *_ in SPEC_FIELDS[cat]}
    specs = {k: v for k, v in specs.items() if v}
    title = (f.get("title_ko") or "").strip() or " ".join(specs.get(k, "") for k, *_ in SPEC_FIELDS[cat] if specs.get(k)).strip()
    if not title:
        flash(request, "bad_input")
        return RedirectResponse(f"/staff/products/{p.id}" if p.id else f"/staff/products/new?cat={cat}", 303)
    old_title, old_note = p.title_ko, p.note_ko
    p.title_ko = title[:300]
    p.specs = specs
    p.note_ko = (f.get("note_ko") or "").strip()
    p.internal_note = (f.get("internal_note") or "").strip()
    try:
        p.qty = max(int(f.get("qty") or 0), 0)
    except ValueError:
        p.qty = 0
    price = (f.get("price") or "").replace(",", "").strip()
    p.price = int(price) if price.isdigit() else None
    st = f.get("status")
    p.status = st if st in ("draft", "published", "negotiating", "agreed", "sold", "hidden") else "draft"
    if not p.id or old_title != p.title_ko or old_note != p.note_ko or not p.title_en:
        await _tr_product(p)
    p.search = " ".join([p.title_ko, p.title_en, p.title_zh, *specs.values(), p.note_ko]).lower()
    db.flush()
    for did in f.getlist("del_photo"):
        ph = db.get(Photo, int(did))
        if ph and ph.product_id == p.id:
            db.delete(ph)
    pos = len(p.photos)
    for up in f.getlist("photos"):
        if hasattr(up, "read"):
            data = await up.read()
            if data:
                try:
                    big, small = make_photo(data)
                    db.add(Photo(product_id=p.id, data=big, thumb=small, pos=pos))
                    pos += 1
                except Exception:
                    pass
    db.commit()
    flash(request, "flash_sent")
    return RedirectResponse("/staff/products", 303)


@router.post("/products/{pid}/status")
def product_status(pid: int, request: Request, status: str = Form(...), db: Session = Depends(get_db)):
    require_staff(request, db)
    p = db.get(Product, pid)
    if p and status in ("draft", "published", "negotiating", "agreed", "sold", "hidden"):
        p.status = status
        db.commit()
    return RedirectResponse(request.headers.get("referer") or "/staff/products", 303)


@router.post("/ai-spec")
async def ai_spec(request: Request, db: Session = Depends(get_db)):
    require_staff(request, db)
    f = await request.form()
    cat = f.get("category")
    up = f.get("photo")
    if cat not in CATEGORIES or not hasattr(up, "read"):
        return JSONResponse({"ok": False, "error": "bad request"}, 400)
    data = await up.read()
    mt = up.content_type if up.content_type in ("image/jpeg", "image/png", "image/webp") else "image/jpeg"
    res = spec_from_photo(data, mt, cat, SPEC_FIELDS[cat])
    if res is None:
        return JSONResponse({"ok": False, "error": "AI unavailable"})
    return {"ok": True, "specs": {k: str(v) for k, v in res.items() if v}}
