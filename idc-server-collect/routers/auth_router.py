from fastapi import APIRouter, Request, Depends
from fastapi.responses import RedirectResponse, HTMLResponse
from sqlalchemy.orm import Session
from database import get_db
import models
from config import templates
import bcrypt
from datetime import datetime

router = APIRouter()


def _hash(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def _verify(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    if request.session.get("user_id"):
        return RedirectResponse("/")
    return templates.TemplateResponse(request, "login.html", {"error": ""})


@router.post("/login")
async def login(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    login_id = str(form.get("login_id", "")).strip()
    password = str(form.get("password", ""))

    user = db.query(models.User).filter(
        models.User.login_id == login_id,
        models.User.is_active == True,
    ).first()

    action = "login_failed"
    if user and user.dealer_id and user.role.value.startswith("dealer") \
            and (user.dealer.approval_status or "approved") != "approved":
        pending = user.dealer.approval_status == "pending"
        msg = "가입 승인 대기 중입니다. 관리자 승인 후 로그인할 수 있습니다." if pending \
            else "가입이 반려되었습니다. 관리자에게 문의해 주세요."
        db.add(models.LoginLog(user_id=None, login_id=login_id, role="", action="login_failed",
            ip_address=request.client.host if request.client else "",
            user_agent=request.headers.get("user-agent", "")[:300]))
        db.commit()
        return templates.TemplateResponse(request, "login.html", {"error": msg}, status_code=403)
    if user and _verify(password, user.password_hash):
        action = "login_success"
        request.session["user_id"]   = user.id
        request.session["login_id"]  = user.login_id
        request.session["name"]      = user.name
        request.session["role"]      = user.role.value
        request.session["operator_id"]        = user.operator_id
        request.session["operator_name"]      = user.operator.name if user.operator else ""
        request.session["operator_fee_type"]  = user.operator.fee_type.value if user.operator else ""
        request.session["operator_fee_value"] = user.operator.fee_value if user.operator else 0
        request.session["dealer_id"]        = user.dealer_id
        request.session["dealer_name"]      = user.dealer.name if user.dealer else ""
        request.session["dealer_fee_type"]  = user.dealer.fee_type.value if user.dealer else ""
        request.session["dealer_fee_value"] = user.dealer.fee_value if user.dealer else 0
        request.session["customer_id"]   = user.customer_id
        request.session["customer_name"] = user.customer.name if user.customer else ""
        user.last_login = datetime.now()
        db.commit()

    # 로그인 이력
    db.add(models.LoginLog(
        user_id=user.id if (user and action == "login_success") else None,
        login_id=login_id,
        role=user.role.value if (user and action == "login_success") else "",
        action=action,
        ip_address=request.client.host if request.client else "",
        user_agent=request.headers.get("user-agent", "")[:300],
    ))
    db.commit()

    if action == "login_failed":
        return templates.TemplateResponse(request, "login.html", {"error": "아이디 또는 비밀번호가 올바르지 않습니다."},
            status_code=401,
        )
    return RedirectResponse("/", status_code=302)


def _next_dealer_code(db: Session) -> str:
    n = db.query(models.Dealer).count() + 1
    while True:
        code = f"D{n:04d}"
        if not db.query(models.Dealer).filter(models.Dealer.dealer_code == code).first():
            return code
        n += 1


@router.get("/register/dealer", response_class=HTMLResponse)
def register_dealer_page(request: Request):
    return templates.TemplateResponse(request, "register_dealer.html", {"error": "", "done": False, "f": {}})


@router.post("/register/dealer", response_class=HTMLResponse)
async def register_dealer(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    f = {k: str(form.get(k, "")).strip() for k in
         ("name", "business_no", "manager_name", "manager_phone", "manager_email", "login_id")}
    password = str(form.get("password", ""))
    confirm = str(form.get("password_confirm", ""))

    def fail(msg):
        return templates.TemplateResponse(request, "register_dealer.html",
            {"error": msg, "done": False, "f": f}, status_code=400)

    if not f["name"] or not f["manager_name"] or not f["login_id"]:
        return fail("업체명, 담당자명, 아이디는 필수입니다.")
    if len(password) < 6:
        return fail("비밀번호는 6자 이상이어야 합니다.")
    if password != confirm:
        return fail("비밀번호 확인이 일치하지 않습니다.")
    if db.query(models.User).filter(models.User.login_id == f["login_id"]).first():
        return fail("이미 사용 중인 아이디입니다.")
    if f["business_no"] and db.query(models.Dealer).filter(models.Dealer.business_no == f["business_no"]).first():
        return fail("이미 등록된 사업자번호입니다. 관리자에게 문의해 주세요.")

    dealer = models.Dealer(
        name=f["name"], business_no=f["business_no"], manager_name=f["manager_name"],
        manager_phone=f["manager_phone"], manager_email=f["manager_email"],
        dealer_code=_next_dealer_code(db), approval_status="pending",
    )
    db.add(dealer)
    db.flush()
    db.add(models.User(
        login_id=f["login_id"], password_hash=_hash(password), name=f["manager_name"],
        email=f["manager_email"], phone=f["manager_phone"],
        role=models.UserRole.DEALER_ADMIN, dealer_id=dealer.id,
    ))
    db.commit()
    return templates.TemplateResponse(request, "register_dealer.html", {"error": "", "done": True, "f": {}})


@router.get("/change-password", response_class=HTMLResponse)
def change_password_form(request: Request):
    if not request.session.get("user_id"):
        return RedirectResponse("/login", status_code=302)
    return templates.TemplateResponse(request, "change_password.html",
        {"session": request.session, "error": "", "success": False})


@router.post("/change-password")
async def change_password(request: Request, db: Session = Depends(get_db)):
    if not request.session.get("user_id"):
        return RedirectResponse("/login", status_code=302)
    form = await request.form()
    current_pw  = str(form.get("current_password", ""))
    new_pw      = str(form.get("new_password", "")).strip()
    confirm_pw  = str(form.get("confirm_password", "")).strip()

    user = db.query(models.User).filter(models.User.id == request.session["user_id"]).first()
    if not user:
        return RedirectResponse("/login", status_code=302)

    if not _verify(current_pw, user.password_hash):
        return templates.TemplateResponse(request, "change_password.html",
            {"session": request.session, "error": "현재 비밀번호가 올바르지 않습니다.", "success": False})
    if len(new_pw) < 6:
        return templates.TemplateResponse(request, "change_password.html",
            {"session": request.session, "error": "새 비밀번호는 6자 이상이어야 합니다.", "success": False})
    if new_pw != confirm_pw:
        return templates.TemplateResponse(request, "change_password.html",
            {"session": request.session, "error": "새 비밀번호가 일치하지 않습니다.", "success": False})

    user.password_hash = _hash(new_pw)
    db.commit()
    return templates.TemplateResponse(request, "change_password.html",
        {"session": request.session, "error": "", "success": True})


@router.get("/logout")
def logout(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if user_id:
        db.add(models.LoginLog(
            user_id=user_id,
            login_id=request.session.get("login_id", ""),
            role=request.session.get("role", ""),
            action="logout",
            ip_address=request.client.host if request.client else "",
            user_agent=request.headers.get("user-agent", "")[:300],
        ))
        db.commit()
    request.session.clear()
    return RedirectResponse("/login", status_code=302)
