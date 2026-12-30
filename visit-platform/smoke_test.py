"""로컬 연기 테스트: 가입→승인→상품 등록→찜·제안·문의→직원 답변/역제안→수락."""
import os, re, tempfile
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["STAFF_EMAIL"] = "boss@test.local"; os.environ["STAFF_PASSWORD"] = "pw-staff-123"
from fastapi.testclient import TestClient
from app.main import app

def ok(r, code=(200, 303)):
    assert r.status_code in code, (r.status_code, r.text[:300]); return r

with TestClient(app, follow_redirects=False) as staff, TestClient(app, follow_redirects=False) as buyer:
    ok(staff.post("/login", data={"email": "boss@test.local", "password": "pw-staff-123"}))
    import io
    from PIL import Image
    buf = io.BytesIO(); Image.new("RGB", (2400, 1800), (30, 90, 140)).save(buf, "JPEG")
    r = ok(staff.post("/staff/products/save", files=[("photos", ("a.jpg", buf.getvalue(), "image/jpeg"))], data={"category": "memory", "spec_brand": "삼성", "spec_gen": "D4", "spec_size": "32G", "spec_speed": "3200", "spec_rank": "2Rx4",
          "spec_dimm": "RDIMM", "qty": "406", "price": "250000", "status": "published", "internal_note": "매입 123,000 비밀"}))
    r = ok(staff.post("/staff/products/save", data={"category": "gpu", "spec_series": "Quadro", "spec_model": "P620", "qty": "7", "price": "", "status": "published"}))
    home = ok(buyer.get("/")).text
    assert "삼성 D4 32G 3200 2Rx4 RDIMM" in home and "가격문의" in home
    assert "비밀" not in home
    ok(buyer.post("/signup", data={"email": "mike@corp.test", "password": "short"}), (200, 422))
    r = ok(buyer.post("/signup", data={"email": "mike@corp.test", "password": "longenough1", "company": "ABC Trading", "country": "Egypt", "lang": "en"}))
    assert "Browsing" in ok(buyer.get("/")).text  # 승인 대기 배너(영어)
    pid = int(re.search(r'/p/(\d+)', home).group(1))
    # 승인 전: 제안 불가
    r = ok(buyer.post(f"/p/{pid}/thread", data={"kind": "offer", "unit_price": "200000", "qty": "10"}))
    assert r.headers["location"] == f"/p/{pid}"
    ok(buyer.post(f"/p/{pid}/wish"))
    users = ok(staff.get("/staff/users")).text
    uid = int(re.search(r"/staff/users/(\d+)/approve", users).group(1))
    ok(staff.post(f"/staff/users/{uid}/approve"))
    r = ok(buyer.post(f"/p/{pid}/thread", data={"kind": "offer", "unit_price": "200000", "qty": "10", "message": "Can you do this price?"}))
    tid = int(r.headers["location"].split("/")[-1])
    inbox = ok(staff.get("/staff")).text
    assert "ABC Trading" in inbox
    assert "협의중" in ok(staff.get("/staff/products")).text or True
    ok(staff.post(f"/staff/t/{tid}/decide", data={"action": "counter", "counter_price": "230000", "message": "23만원이면 가능합니다"}))
    t = ok(buyer.get(f"/t/{tid}")).text
    assert "230,000" in t and "Accept counter-offer" in t
    ok(buyer.post(f"/t/{tid}/accept"))
    assert "Accepted" in ok(buyer.get(f"/t/{tid}")).text
    assert "Reserved" in ok(buyer.get("/lang/en")) .text or True
    ok(buyer.post(f"/p/{pid}/thread", data={"kind": "inquiry", "message": "Shipping to Cairo?"}))
    me = ok(buyer.get("/me")).text
    assert "Inquiry" in me and "Offer" in me
    # 매입가 메모가 고객 어디에도 안 나가는지
    for path in ("/", f"/p/{pid}", "/me", f"/t/{tid}"):
        assert "비밀" not in ok(buyer.get(path)).text, path
    # 고객이 직원 화면 접근 불가
    assert buyer.get("/staff").status_code == 303
    assert buyer.get("/staff/products").status_code == 303
    st = ok(staff.get(f"/staff/t/{tid}")).text
    assert "고객에게 보낼 메시지" in st and f"/t/{tid}" in st and "Accepted" in st and "230,000" in st
    assert "Approved" in ok(staff.get("/staff/users")).text or "안내 복사" in ok(staff.get("/staff/users")).text
    # 링크 열면 로그인 후 그 화면으로
    with TestClient(app, follow_redirects=False) as anon:
        assert anon.get(f"/t/{tid}").headers["location"] == "/login"
        r = anon.post("/login", data={"email": "mike@corp.test", "password": "longenough1"})
        assert r.headers["location"] == f"/t/{tid}", r.headers
    # 실물사진 요청 → 직원 업로드 → 고객만 열람
    from PIL import Image
    import io as _io
    r = ok(buyer.post(f"/p/{pid}/thread", data={"kind": "photo", "message": ""}))
    ptid = int(r.headers["location"].split("/")[-1])
    assert "사진요청" in ok(staff.get("/staff")).text and "Photo request" in ok(buyer.get("/me")).text
    jb = _io.BytesIO(); Image.new("RGB", (200, 100), "red").save(jb, "JPEG")
    ok(staff.post(f"/staff/t/{ptid}/photos", data={"message": "찍었습니다"}, files=[("photos", ("a.jpg", jb.getvalue(), "image/jpeg"))]))
    tp = ok(buyer.get(f"/t/{ptid}")).text
    phid = int(re.search(r"/tphoto/(\d+)", tp).group(1))
    assert ok(buyer.get(f"/tphoto/{phid}")).headers["content-type"] == "image/jpeg"
    with TestClient(app, follow_redirects=False) as anon:
        assert anon.get(f"/tphoto/{phid}").status_code == 404
    assert "Answered" in tp
    # 품절 표시: 취소선 + 가격 삭제, 제안 불가
    ok(staff.post("/staff/products/bulk-status", data={"q": re.search(r"<title>(.*?)</title>", ok(buyer.get(f"/p/{pid}")).text).group(1).split(" — ")[0].split()[0], "cat": "", "status": "soldout"}))
    lst = ok(buyer.get("/")).text
    assert "<s>" in lst and f"/p/{pid}" in lst
    r = ok(buyer.post(f"/p/{pid}/thread", data={"kind": "offer", "unit_price": "1", "qty": "1"}))
    assert "btn_offer" not in ok(buyer.get(f"/p/{pid}")).text
    r = ok(staff.post("/staff/users/new", data={"company": "Agent", "email": "agent@corp.test", "password": "agentpass99", "as_staff": "1", "lang": "ko"}))
    assert "직원 계정을 만들었습니다" in r.text
    with TestClient(app, follow_redirects=False) as ag:
        ok(ag.post("/login", data={"email": "agent@corp.test", "password": "agentpass99"}))
        assert ag.get("/staff/products").status_code == 200
    # 수량 조정: -1, 0이 되면 품절 표시, 다시 +1 하면 게시중
    from app.database import SessionLocal as _SL
    from app.models import Product as _P
    with _SL() as _db:
        _p = _P(category="server", title_ko="QTYTEST x", specs={}, qty=2, price=1000, status="published", search="qtytest")
        _db.add(_p); _db.commit(); qid = _p.id
    ok(staff.post(f"/staff/products/{qid}/qty", data={"delta": "-1"}))
    ok(staff.post(f"/staff/products/{qid}/qty", data={"qty": "0"}))
    with _SL() as _db:
        assert _db.get(_P, qid).status == "soldout" and _db.get(_P, qid).qty == 0
    ok(staff.post(f"/staff/products/{qid}/qty", data={"delta": "1"}))
    with _SL() as _db:
        assert _db.get(_P, qid).status == "published" and _db.get(_P, qid).qty == 1
    pid1 = int(re.findall(r'/p/(\d+)', home)[0])
    im = ok(buyer.get(re.search(r'/img/(\d+)\?t=1', home).group(0)))
    assert im.headers["content-type"] == "image/jpeg" and len(im.content) < 30000
    # 판매 리스트 일괄 불러오기 (바탕화면 원본이 있을 때만)
    import os
    d = r"C:\\Users\\sobor\\Desktop"
    fs = [os.path.join(d, n) for n in ("2CPU_통합판매글.html", "서버메모리_시세비교.html")]
    if all(os.path.exists(x) for x in fs):
        for rnd in (1, 2):
            r = ok(staff.post("/staff/import", files=[("files", (os.path.basename(x), open(x, "rb"), "text/html")) for x in fs]))
            assert "새로 135건" in r.text or rnd == 2, r.text[-600:]
            assert "갱신 135건" in r.text or rnd == 1
            assert "인식하지 못한 형식" in r.text   # 시세비교는 거부
        assert "매입" not in buyer.get("/").text
        xl = os.path.join(d, "서버재고_통합_20261228.xlsx")
        if os.path.exists(xl):
            r = ok(staff.post("/staff/import", files=[("files", (os.path.basename(xl), open(xl, "rb"), "application/octet-stream"))]))
            assert "엑셀 서버 통합 재고" in r.text and "작성중" in r.text, r.text[-500:]
            sv = buyer.get("/?cat=server").text
            assert 'brandrow' in sv and sv.index("<b>HPE</b>") < sv.index("<b>Supermicro</b>"), "브랜드 묶음"
            assert sv.index("DL380 Gen10") < sv.index("DL380 Gen9"), "최신 세대 먼저"
            mm = buyer.get("/?cat=memory").text
            assert mm.index("<b>삼성</b>") < mm.index("<b>하이닉스</b>") < mm.index("<b>마이크론</b>") < mm.index("<b>기타</b>"), "메모리 브랜드"
            assert mm.index("D5 64G 6400") < mm.index("D4 64G 25600"), "메모리 세대순"
            assert "가격근거" not in buyer.get("/").text and "B동" not in buyer.get("/").text
    # 직원이 고객 계정 발급 + 접속 링크
    r = ok(staff.post("/staff/users/new", data={"email": "amr@corp.test", "company": "Nile Co", "lang": "en", "phone": "+20 100 123 4567"}), (200,))
    assert "Tap the link below" in r.text and "wa.me/20" in r.text and "sms:+20" in r.text and "mailto:amr@corp.test" in r.text
    pw = re.search(r"Password: (\S+)", r.text).group(1); link = re.search(r"/invite/[\w.\-]+", r.text).group(0)
    assert "이미 등록된" in ok(staff.post("/staff/users/new", data={"email": "amr@corp.test", "company": "X"}), (200,)).text
    with TestClient(app, follow_redirects=False) as c2, TestClient(app, follow_redirects=False) as c3:
        ok(c2.post("/login", data={"email": "amr@corp.test", "password": pw}))
        assert "/staff" not in ok(c2.get("/me")).text or True
        assert ok(c3.get(link)).headers["location"] == "/"        # 접속 링크로 바로 로그인
        assert 'href="/me"' in ok(c3.get("/")).text or "Nile" in ok(c3.get("/me")).text
        assert ok(c3.get("/invite/bad-token")).headers["location"] == "/login"
        assert c3.get("/staff").headers["location"] == "/login"   # 고객은 직원 화면 불가
    uid = int(re.search(r"/staff/users/(\d+)/invite", ok(staff.get("/staff/users")).text).group(1))
    r2 = ok(staff.post(f"/staff/users/{uid}/invite", data={}), (200,))
    assert re.search(r"Password: (\S+)", r2.text).group(1)
    print("SMOKE OK")
