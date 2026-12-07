# onpre/stock 작업 기록

## 2026-11-16 — 다변수 선정 + 100만원 포트폴리오 + 플랫폼 기반
요청: 주식 모의투자에 변수를 더 넣어 세분화 → 최종적으로 "100만원을 잘 굴리고 무너지지 않는 투자 플랫폼"을 원함.
이유: 기존 규칙·모멘텀·초단타는 코스피 보유를 못 이김 (backtest.py, backtest_pit.py, paper_*).

한 일
- obv_filter.py 추가 → strategy.py/backtest.py에 적용 → 검증에서 근거 약해 config obv_filter=False로 OFF
- factor_research.py: 18개 가격/거래량 팩터 IC 검증. 유효한 건 저변동성뿐, 모멘텀·OBV는 역방향
- obv_combo_test.py: OBV+추세+손절 결합 검증 → 개선 없음
- collect_krx.py: KRX 수급·재무 월말 단면 수집. 2019-05~2021-12까지 받은 뒤 로그인 차단(1일). 재시도 방지 로직 추가(실패 후 24시간 대기)
- 포트폴리오: KODEX200 5주 + TIGER 미국S&P500 15주 + 현금 208,375원 (PORTFOLIO.md, portfolio.json)
- risk.py + tests/test_risk.py, portfolio_check.py에 리스크 점검·고점 저장 연동
- PLATFORM.md: 설계 원칙·계층·로드맵

주의/메모
- pykrx 설치로 pandas가 2.x로 내려가 캐시(pkl)가 안 읽힘 → pandas 3.1.1로 복구. 환경 변경 시 재확인
- pykrx는 import 때마다 KRX에 로그인함. 하루 1회만 실행
- KRX 계정 비밀번호는 .env(git 제외)에 저장됨 → 수집 끝나면 변경 권장

다음
- 차단 해제 후 python collect_krx.py → 2022~2026 수집 → 수급·재무 포함 워크포워드 재검증
- 통과 못 하면 실험 자금 20만원도 ETF 편입

## 2026-12-07 — 주식 관련 작업을 이 폴더로 일원화
요청: 주식 관련 개발 요청, 은행주 분석 등 관련된 모든 건을 한 폴더에서 관리하도록 정리.
이유: C:\dev\stock-ai(AI 도구 설치), 대화 속 분석, onpre/stock(개발)이 흩어져 있었음.

한 일
- onpre/stock을 주식 허브로 지정, README.md(폴더 지도) 신설
- C:\dev\stock-ai의 클론 3개와 INSTALL_STATUS.md를 ai-tools/로 이동, 클론은 .gitignore로 제외 (스킬·MCP 설치본은 영향 없음)
- research/에 2026-12-03 금융주·증권주 배당주 분석 문서 저장
- AI 도구 현황: k-skill·day-trader 설치, korea-stock-mcp는 DART만 가능(KRX 키 승인 대기), TradingAgents는 Windows 미지원으로 정리

메모
- Desktop\주식 바로가기 2개는 옛 경로(cheongpung\stock)를 가리켜 깨져 있음 (미수정)
- 이 폴더 코드·문서는 아직 git에 올리지 않음 (대부분 untracked)

다음
- KRX 키 승인 후 `setx KRX_API_KEY` -> korea-stock-mcp에 추가 -> 현재가 기준 배당수익률 재계산
