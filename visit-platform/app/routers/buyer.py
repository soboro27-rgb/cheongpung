from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Product, Wish, Thread, Message, now
from ..auth import current_user
from ..web import render, flash, get_lang
from .. import notify, config
from ..translate import translate

router = APIRouter()


def _need_login(request, db):
    u = current_user(request, db)
    if not u:
        flash(request, "need_login")
        return None, RedirectResponse("/login", 303)
    return u, None


def _need_approved(request, db, back):
    u, redir = _need_login(request, db)
    if redir:
        return None, redir
    if u.status != "approved":
        flash(request, "need_approval")
        return None, RedirectResponse(back, 303)
    return u, None


@router.post("/p/{pid}/wish")
def wish(pid: int, request: Request, db: Session = Depends(get_db)):
    u, redir = _need_login(request, db)
    if redir:
        return redir
    if db.get(Product, pid):
        w = db.scalar(select(Wish).where(Wish.user_id == u.id, Wish.product_id == pid))
        if w:
            db.delete(w)
            flash(request, "flash_wish_off")
        else:
            db.add(Wish(user_id=u.id, product_id=pid))
            flash(request, "flash_wish_on")
        db.commit()
    return RedirectResponse(f"/p/{pid}", 303)


def _add_message(db, th: Thread, sender: str, text: str, lang: str):
    texts = {}
    target = "ko" if sender == "buyer" else th.buyer.lang
    if text.strip() and target != lang:
        tx = translate(text, lang, target)
        if tx:
            texts[target] = tx
    m = Message(thread_id=th.id, sender=sender, orig=text.strip(), lang=lang, texts=texts)
    db.add(m)
    return m


@router.post("/p/{pid}/thread")
def new_thread(pid: int, request: Request, kind: str = Form(...), unit_price: int | None = Form(None),
               qty: int | None = Form(None), message: str = Form(""), db: Session = Depends(get_db)):
    u, redir = _need_approved(request, db, f"/p/{pid}")
    if redir:
        return redir
    p = db.get(Product, pid)
    if not p or kind not in ("offer", "inquiry"):
        return RedirectResponse("/", 303)
    message = message.strip()[:3000]
    if kind == "offer":
        if not unit_price or unit_price <= 0 or not qty or qty <= 0 or qty > 1_000_000 or unit_price > 10_000_000_000:
            flash(request, "bad_input")
            return RedirectResponse(f"/p/{pid}", 303)
    elif not message:
        flash(request, "bad_input")
        return RedirectResponse(f"/p/{pid}", 303)
    th = Thread(product_id=pid, buyer_id=u.id, kind=kind, unit_price=unit_price if kind == "offer" else None,
                qty=qty if kind == "offer" else None, status="pending" if kind == "offer" else "open", staff_unread=True)
    db.add(th)
    db.flush()
    th.buyer = u
    th.product = p
    if message:
        _add_message(db, th, "buyer", message, get_lang(request, u))
    if p.status == "published":
        p.status = "negotiating"
    db.commit()
    label = "제안" if kind == "offer" else "문의"
    notify.send(config.NOTIFY_EMAIL, f"[{config.SITE_NAME}] 새 {label}: {p.title_ko}",
                f"{u.company} / {label}" + (f" {unit_price:,}원 × {qty}개" if kind == "offer" else "") + f"\n{config.SITE_URL}/staff/t/{th.id}")
    flash(request, "flash_sent")
    return RedirectResponse(f"/t/{th.id}", 303)


@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)):
    u, redir = _need_login(request, db)
    if redir:
        return redir
    wishes = db.scalars(select(Product).join(Wish, Wish.product_id == Product.id).where(Wish.user_id == u.id)).all()
    threads = db.scalars(select(Thread).where(Thread.buyer_id == u.id).order_by(Thread.updated_at.desc())).all()
    return render(request, "me.html", u, wishes=wishes, threads=threads)


@router.get("/t/{tid}")
def thread_view(tid: int, request: Request, db: Session = Depends(get_db)):
    u, redir = _need_login(request, db)
    if redir:
        return redir
    th = db.get(Thread, tid)
    if not th or th.buyer_id != u.id:
        return RedirectResponse("/me", 303)
    if th.buyer_unread:
        th.buyer_unread = False
        db.commit()
    return render(request, "thread.html", u, th=th)


@router.post("/t/{tid}/msg")
def thread_msg(tid: int, request: Request, message: str = Form(...), db: Session = Depends(get_db)):
    u, redir = _need_approved(request, db, f"/t/{tid}")
    if redir:
        return redir
    th = db.get(Thread, tid)
    if th and th.buyer_id == u.id and message.strip():
        _add_message(db, th, "buyer", message[:3000], get_lang(request, u))
        th.staff_unread = True
        th.updated_at = now()
        db.commit()
        notify.send(config.NOTIFY_EMAIL, f"[{config.SITE_NAME}] 고객 답장: {th.product.title_ko}", f"{u.company}\n{config.SITE_URL}/staff/t/{th.id}")
    return RedirectResponse(f"/t/{tid}", 303)


@router.post("/t/{tid}/accept")
def accept_counter(tid: int, request: Request, db: Session = Depends(get_db)):
    u, redir = _need_approved(request, db, f"/t/{tid}")
    if redir:
        return redir
    th = db.get(Thread, tid)
    if th and th.buyer_id == u.id and th.kind == "offer" and th.status == "countered" and th.counter_price:
        th.unit_price = th.counter_price
        th.status = "accepted"
        th.staff_unread = True
        if th.product.status in ("published", "negotiating"):
            th.product.status = "agreed"
        th.updated_at = now()
        db.commit()
        notify.send(config.NOTIFY_EMAIL, f"[{config.SITE_NAME}] 역제안 수락됨: {th.product.title_ko}",
                    f"{u.company} / {th.unit_price:,}원 × {th.qty}개\n{config.SITE_URL}/staff/t/{th.id}")
    return RedirectResponse(f"/t/{tid}", 303)
