import re, secrets
from urllib.parse import quote
from fastapi import APIRouter, Depends, Request, Form, UploadFile, File
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, LANGS, Product, Photo, Thread, ThreadPhoto, Message, now, CATEGORIES
from ..auth import require_staff, hash_pw, make_invite_token
from ..web import render, flash, make_photo
from ..i18n import SPEC_FIELDS, tr
from ..translate import translate, spec_from_photo
from .. import config
from ..importer import parse_file
from .buyer import _add_message

router = APIRouter(prefix="/staff")
STATUSES = ("draft", "published", "negotiating", "agreed", "soldout", "sold", "hidden")
HANGUL = re.compile(r"[가-힣]")


# ---------- 받은 제안·문의함 ----------
@router.get("")
def inbox(request: Request, tab: str = "all", db: Session = Depends(get_db)):
    u = require_staff(request, db)
    stmt = select(Thread).order_by(Thread.staff_unread.desc(), Thread.updated_at.desc())
    if tab in ("offer", "inquiry", "photo"):
        stmt = stmt.where(Thread.kind == tab)
    threads = db.scalars(stmt.limit(300)).all()
    pending_users = db.scalar(select(func.count()).select_from(User).where(User.status == "pending", User.role == "buyer"))
    return render(request, "staff/inbox.html", u, threads=threads, tab=tab, pending_users=pending_users)


def notice_for_thread(th) -> str:
    """고객에게 메신저로 보낼 안내문 (고객 언어 + 링크). 직원이 복사해서 붙여 넣는다."""
    lang = th.buyer.lang
    lines = [f"[{config.SITE_NAME}] {th.product.title(lang)}", tr("msg_update", lang)]
    st = tr("st_" + th.status, lang)
    if th.kind == "offer":
        st += f" · ₩{(th.counter_price or th.unit_price):,}" if th.status in ("countered", "accepted") else ""
    lines.append(st)
    last = next((m for m in reversed(th.messages) if m.sender == "staff"), None)
    if last:
        txt, _ = last.text_for(lang)
        lines.append(txt)
    lines.append(f"{config.SITE_URL}/t/{th.id}")
    return "\n".join(lines)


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
    return render(request, "staff/thread.html", u, th=th, others=others, notice=notice_for_thread(th))


@router.post("/t/{tid}/reply")
def reply(tid: int, request: Request, message: str = Form(...), db: Session = Depends(get_db)):
    require_staff(request, db)
    th = db.get(Thread, tid)
    if th and message.strip():
        _add_message(db, th, "staff", message[:3000], "ko")
        if th.kind in ("inquiry", "photo"):
            th.status = "answered"
        th.buyer_unread = True
        th.updated_at = now()
        db.commit()
    return RedirectResponse(f"/staff/t/{tid}", 303)


@router.post("/t/{tid}/photos")
async def thread_photos(tid: int, request: Request, db: Session = Depends(get_db)):
    """실물사진 요청에 직원이 사진 업로드. (선택) 상품 사진에도 같이 추가."""
    require_staff(request, db)
    th = db.get(Thread, tid)
    if not th:
        return RedirectResponse("/staff", 303)
    f = await request.form()
    to_product = bool(f.get("to_product"))
    pos = len(th.photos)
    ppos = len(th.product.photos)
    added = 0
    for up in f.getlist("photos"):
        if hasattr(up, "read"):
            data = await up.read()
            if data:
                try:
                    big, small = make_photo(data)
                except Exception:
                    continue
                db.add(ThreadPhoto(thread_id=th.id, data=big, thumb=small, pos=pos))
                pos += 1
                added += 1
                if to_product:
                    db.add(Photo(product_id=th.product_id, data=big, thumb=small, pos=ppos))
                    ppos += 1
    if added:
        msg = (f.get("message") or "").strip()[:3000]
        if msg:
            _add_message(db, th, "staff", msg, "ko")
        if th.kind in ("photo", "inquiry"):
            th.status = "answered"
        th.buyer_unread = True
        th.updated_at = now()
    db.commit()
    return RedirectResponse(f"/staff/t/{tid}", 303)


@router.post("/t/{tid}/photo-del/{phid}")
def thread_photo_del(tid: int, phid: int, request: Request, db: Session = Depends(get_db)):
    require_staff(request, db)
    ph = db.get(ThreadPhoto, phid)
    if ph and ph.thread_id == tid:
        db.delete(ph)
        db.commit()
    return RedirectResponse(f"/staff/t/{tid}", 303)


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
    return RedirectResponse(f"/staff/t/{tid}", 303)


# ---------- 가입 승인 ----------
@router.get("/users")
def users(request: Request, db: Session = Depends(get_db)):
    u = require_staff(request, db)
    rows = db.scalars(select(User).where(User.role == "buyer").order_by(User.status.desc(), User.id.desc())).all()
    notices = {r.id: f"[{config.SITE_NAME}] {tr('msg_approved', r.lang)}\n{config.SITE_URL}/login" for r in rows if r.status == "approved"}
    return render(request, "staff/users.html", u, rows=rows, notices=notices)


_PW_CHARS = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789"   # 헷갈리는 글자(l,1,O,0) 제외
_INVITE = {
    "ko": ("{site} 접속 안내입니다.", "아래 링크를 누르면 바로 로그인됩니다. (14일 안에 사용)", "다음부터는 아래 아이디와 비밀번호로 로그인하세요.", "아이디", "비밀번호", "로그인 페이지"),
    "en": ("Access to {site}.", "Tap the link below to log in directly (valid for 14 days).", "Next time, log in here with this ID and password.", "ID", "Password", "Login page"),
    "zh": ("{site} 访问信息。", "点击下方链接即可直接登录(14天内有效)。", "之后请使用以下账号和密码登录。", "账号", "密码", "登录页面"),
}


def _phone_digits(raw: str) -> str:
    d = re.sub(r"\D", "", raw or "")
    return "82" + d[1:] if d.startswith("0") else d      # 010… → 8210…


def invite_context(u: User, password: str, phone: str = "") -> dict:
    """고객에게 보낼 접속 안내문(고객 언어) + 문자·왓츠앱·메일 앱으로 바로 여는 링크."""
    a, b, c, idl, pwl, lg = _INVITE.get(u.lang, _INVITE["ko"])
    magic = f"{config.SITE_URL}/invite/{make_invite_token(u.id)}"
    text = "\n".join([a.format(site=config.SITE_NAME), b, magic, "", c, f"{lg}: {config.SITE_URL}/login",
                      f"{idl}: {u.email}", f"{pwl}: {password}"])
    d = _phone_digits(phone)
    return dict(u=u, password=password, text=text, magic=magic, phone=phone,
                sms=f"sms:{('+' + d)}?&body={quote(text)}" if d else "",
                wa=(f"https://wa.me/{d}?text={quote(text)}" if d else f"https://wa.me/?text={quote(text)}"),
                mail=f"mailto:{u.email}?subject={quote(a.format(site=config.SITE_NAME))}&body={quote(text)}")


@router.get("/users/new")
def user_new_form(request: Request, db: Session = Depends(get_db)):
    u = require_staff(request, db)
    return render(request, "staff/user_new.html", u, err=None, form={})


@router.post("/users/new")
async def user_new(request: Request, db: Session = Depends(get_db)):
    st = require_staff(request, db)
    f = await request.form()
    email = (f.get("email") or "").strip().lower()
    company = (f.get("company") or "").strip()
    form = dict(email=email, company=company, country=(f.get("country") or "").strip(),
                lang=f.get("lang") if f.get("lang") in LANGS else "ko", phone=(f.get("phone") or "").strip())
    pw = (f.get("password") or "").strip()
    err = None
    if "@" not in email or not company:
        err = "이메일(아이디)과 회사명을 입력해 주세요."
    elif pw and len(pw) < 8:
        err = "비밀번호는 8자 이상이어야 합니다. 비워 두면 자동으로 만들어 드립니다."
    elif db.scalar(select(User).where(User.email == email)):
        err = "이미 등록된 이메일입니다. 가입 승인 화면에서 '접속 안내 만들기'를 쓰세요."
    if err:
        return render(request, "staff/user_new.html", st, err=err, form=form)
    pw = pw or "".join(secrets.choice(_PW_CHARS) for _ in range(10))
    is_staff = bool(f.get("as_staff"))
    u = User(email=email, pw_hash=hash_pw(pw), company=company[:200], country=form["country"][:100],
             lang=form["lang"], status="approved", role="staff" if is_staff else "buyer")
    db.add(u)
    db.commit()
    if is_staff:
        return render(request, "staff/staff_created.html", st, u=u, password=pw, site_url=config.SITE_URL)
    return render(request, "staff/invite.html", st, **invite_context(u, pw, form["phone"]), created=True)


@router.post("/users/{uid}/invite")
async def user_invite(uid: int, request: Request, db: Session = Depends(get_db)):
    """기존 고객에게 새 비밀번호를 발급하고 접속 안내문을 다시 만든다."""
    st = require_staff(request, db)
    u = db.get(User, uid)
    if not u or u.role != "buyer":
        return RedirectResponse("/staff/users", 303)
    f = await request.form()
    pw = "".join(secrets.choice(_PW_CHARS) for _ in range(10))
    u.pw_hash, u.status = hash_pw(pw), "approved"
    db.commit()
    return render(request, "staff/invite.html", st, **invite_context(u, pw, f.get("phone") or ""), created=False)


@router.post("/users/{uid}/{action}")
def user_action(uid: int, action: str, request: Request, db: Session = Depends(get_db)):
    require_staff(request, db)
    t = db.get(User, uid)
    if t and t.role == "buyer" and action in ("approve", "reject"):
        t.status = "approved" if action == "approve" else "rejected"
        db.commit()
    return RedirectResponse("/staff/users", 303)


# ---------- 상품 ----------
@router.get("/products")
def products(request: Request, cat: str = "", q: str = "", db: Session = Depends(get_db)):
    u = require_staff(request, db)
    stmt = select(Product).order_by(Product.updated_at.desc())
    if cat in CATEGORIES:
        stmt = stmt.where(Product.category == cat)
    terms = [x.lower() for x in re.split(r"[\s,]+", q.strip()) if x]
    if terms:
        stmt = stmt.where(and_(*[Product.search.like(f"%{x}%") for x in terms]))
    return render(request, "staff/products.html", u, items=db.scalars(stmt.limit(500)).all(), cat=cat, q=q)


@router.post("/products/bulk-status")
def products_bulk(request: Request, q: str = Form(...), cat: str = Form(""), status: str = Form(...), db: Session = Depends(get_db)):
    """검색된 상품 전부의 상태를 한 번에 바꾼다 (예: 'dl380 gen10' → 품절 표시)."""
    require_staff(request, db)
    terms = [x.lower() for x in re.split(r"[\s,]+", q.strip()) if x]
    if terms and status in STATUSES:
        stmt = select(Product).where(and_(*[Product.search.like(f"%{x}%") for x in terms]))
        if cat in CATEGORIES:
            stmt = stmt.where(Product.category == cat)
        for p in db.scalars(stmt.limit(500)).all():
            p.status = status
            if status == "soldout":
                p.qty, p.price = 0, None
        db.commit()
    return RedirectResponse(f"/staff/products?cat={cat}&q={quote(q)}", 303)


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
    p.status = st if st in STATUSES else "draft"
    if p.status == "soldout":
        p.qty, p.price = 0, None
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


@router.post("/products/{pid}/qty")
def product_qty(pid: int, request: Request, qty: int | None = Form(None), delta: int | None = Form(None), db: Session = Depends(get_db)):
    """재고 수량 조정 (직접 입력 또는 ±n). 0이 되면 품절 표시, 다시 채우면 게시중으로."""
    require_staff(request, db)
    p = db.get(Product, pid)
    if p:
        new = qty if qty is not None else (p.qty or 0) + (delta or 0)
        p.qty = max(0, min(new, 1_000_000))
        if p.qty == 0 and p.status in ("published", "negotiating", "agreed"):
            p.status = "soldout"
        elif p.qty > 0 and p.status == "soldout":
            p.status = "published"
        db.commit()
    return RedirectResponse(request.headers.get("referer") or "/staff/products", 303)


@router.post("/products/{pid}/status")
def product_status(pid: int, request: Request, status: str = Form(...), db: Session = Depends(get_db)):
    require_staff(request, db)
    p = db.get(Product, pid)
    if p and status in STATUSES:
        p.status = status
        if status == "soldout":
            p.qty, p.price = 0, None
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


# ---------- 판매 리스트 일괄 불러오기 ----------
@router.get("/import")
def import_form(request: Request, db: Session = Depends(get_db)):
    u = require_staff(request, db)
    return render(request, "staff/import.html", u, result=None)


@router.post("/import")
async def import_run(request: Request, db: Session = Depends(get_db)):
    u = require_staff(request, db)
    f = await request.form()
    result = []
    for up in f.getlist("files"):
        if not hasattr(up, "read"):
            continue
        raw = await up.read()
        if not raw:
            continue
        try:
            label, items = parse_file(up.filename or "", raw)
        except Exception:
            label, items = None, []
        if not items:
            result.append(dict(name=up.filename, label=None, new=0, upd=0))
            continue
        new = upd = drafts = 0
        for it in items:
            p = db.scalar(select(Product).where(Product.category == it["category"], Product.title_ko == it["title_ko"]))
            if not p:
                p = Product(category=it["category"], title_ko=it["title_ko"], title_en=it["title_en"], title_zh=it["title_zh"],
                            specs=it["specs"], status=it["status"], note_ko="", note_en="", note_zh="", internal_note=it.get("internal", ""))
                db.add(p)
                new += 1
                drafts += it["status"] == "draft"
            else:
                upd += 1
                if it["status"] == "sold":
                    p.status = "sold"
                elif p.status == "sold" and it["qty"] > 0:
                    p.status = "published"
                p.specs = it["specs"]
                if it.get("internal") and not p.internal_note:
                    p.internal_note = it["internal"]
            p.qty, p.price = it["qty"], it["price"]
            if it["note"] and not p.note_ko:
                p.note_ko, p.note_en, p.note_zh = it["note"], "Quantity on request", "数量请咨询"
            p.search = " ".join([p.title_ko, p.title_en, p.title_zh, *p.specs.values(), p.note_ko]).lower()
        db.commit()
        result.append(dict(name=up.filename, label=label, new=new, upd=upd, drafts=drafts))
    return render(request, "staff/import.html", u, result=result)
