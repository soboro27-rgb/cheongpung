# Korea Server Stock

서버·메모리·CPU·GPU 재고를 올리고, 외국인 바이어가 자기 언어(KO/EN/中)로 찜·가격 제안·문의를 남기는 플랫폼. 설계 도식: `index.html`, 작업 기록: `WORKLOG.md`.

## 로컬 실행
```
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
STAFF_EMAIL=me@example.com STAFF_PASSWORD=원하는비번 .venv/Scripts/python -m uvicorn app.main:app --reload
.venv/Scripts/python smoke_test.py      # 흐름 전체 점검
```
직원 계정을 안 정하면 첫 실행 로그에 개발용 계정이 출력된다. DB 기본값은 SQLite(`kss.db`).

## 환경변수
`DATABASE_URL`(Postgres), `SECRET_KEY`, `STAFF_EMAIL`/`STAFF_PASSWORD`(첫 실행 때 직원 계정 생성), `SITE_URL`, `COOKIE_SECURE=1`(https),
`GEMINI_API_KEY`(자동 번역·사진 스펙 초안, 없으면 해당 기능만 꺼짐), `GEMINI_MODEL`(기본 gemini-flash-latest). 알림은 이메일을 쓰지 않고, 직원 화면에서 고객 언어 안내문+링크를 복사해 메신저로 보낸다.

## 구조
`app/` FastAPI + SQLAlchemy + Jinja2. 사진은 DB(Postgres)에 저장(Render 디스크는 재배포 때 지워짐). 내부 메모(`internal_note`)는 직원 화면에만 출력.
