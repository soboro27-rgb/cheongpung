# stock — 주식 관련 작업 허브

주식과 관련된 개발·분석·도구·기록은 모두 이 폴더에서 관리한다. 새로 생기는 주식 작업도 여기에 둔다.

## 폴더 지도

| 위치 | 내용 |
|---|---|
| 이 폴더의 `*.py`, `data/`, `tests/`, `templates/` | 모의투자·백테스트·팩터 검증·리스크·포트폴리오 점검 코드와 데이터 |
| [PLATFORM.md](PLATFORM.md) | 무너지지 않는 투자 플랫폼 설계와 로드맵 |
| [PORTFOLIO.md](PORTFOLIO.md), `portfolio.json` | 현재 포트폴리오 (100만원 운용) |
| [WORKLOG.md](WORKLOG.md) | 작업 기록 (요청·이유·한 일·다음) |
| [research/](research/) | 종목·업종 분석 문서 (날짜_주제.md) |
| [ai-tools/](ai-tools/) | 주식 AI 도구 설치본과 현황 ([INSTALL_STATUS.md](ai-tools/INSTALL_STATUS.md)) |

## research/ (분석 문서)
- [2026-12-03 금융주·증권주 배당주 추천](research/2026-12-03_금융주_증권주_배당주_추천.md)

## ai-tools/ (AI 도구)
- `k-skill`, `korea-stock-mcp`, `day-trader-skill-kr`: 서드파티 저장소 클론(참고·갱신용, git 제외). 실제 사용본은 `~/.claude/skills`와 사용자 범위 MCP에 설치돼 있음
- 현황·남은 일은 INSTALL_STATUS.md 참고 (KRX 키 승인 대기 중)

## 바깥에 있는 것
- Desktop\주식: 바탕화면 바로가기 2개 (모의매매 대시보드·트레이더). 현재 대상 경로가 옛 위치(`cheongpung\stock`)라서 깨져 있음
- 설치된 스킬: `~/.claude/skills/trader-kr-*`, `korean-stock-search`, `multi-asset-morning-briefing`

## 원칙
- 결과가 안 좋으면 포장하지 말고 있는 그대로 기록 (코스피 보유를 못 이기면 기본값은 지수 ETF)
- API 키는 환경변수 또는 `.env`(git 제외)에만 두고 채팅·문서에 쓰지 않는다
- 주문은 사람이 직접 한다 (자동 주문 연결 금지)
