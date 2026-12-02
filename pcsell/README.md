# PC팔기 — 앱인토스 미니앱

질문에 한 화면씩 답해 PC·노트북·모니터 매입을 신청한다. 로그인 없이 토스 익명 식별키로 본인 신청을 구분한다.
서버는 A브릿지(`../mgit-platform`)의 `/api/m/*` (`routers/miniapp_router.py`), 접수는 A브릿지 관리자 화면에서 처리한다.

```bash
# 1) 서버 (mgit-platform 폴더)
python -m uvicorn main:app --port 8765
# 2) 미니앱 (이 폴더) — 브라우저에서 http://localhost:5173
npm run dev
# 번들 만들기 → pcsell.ait
npm run build
```

- 서버 주소: `.env.development` / `.env.production` 의 `VITE_API_BASE`
- 출시 전 확정: `src/config.ts` 의 회사명·보유 기간
- 콘솔 등록용 로고: `store/logo-600.png`
