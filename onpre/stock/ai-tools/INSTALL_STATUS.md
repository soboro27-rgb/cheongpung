# stock-ai 설치 현황 (2026-12-05)

| 도구 | 상태 | 비고 |
|---|---|---|
| k-skill (korean-stock-search, multi-asset-morning-briefing) | 설치됨 | ~/.claude/skills. 조회는 k-skill-proxy.nomadamas.org(제3자 서버) 경유, 키 불필요. 삼성전자 조회 테스트 통과 |
| korea-stock-mcp | 부분 완료 (2026-12-06) | 사용자 범위 MCP 등록됨(`${DART_API_KEY}` 참조, Connected). DART 키 직접 호출 테스트 통과. KRX 키 미발급: 승인 후 `setx KRX_API_KEY` 하고 MCP env에 `${KRX_API_KEY}` 추가 필요 (주가·종목정보 도구는 그전까지 불가). 새 세션부터 도구 노출 |
| tradingview-mcp | 건너뜀 | TradingView Desktop 미설치. tradesdontlie/tradingview-mcp 저장소는 현재 clone 불가(not found) |
| TradingAgents | 미설치·정리됨 (2026-12-06) | 저장소가 Tauric 제품으로 바뀌어 pip 설치 불가, Linux/macOS 전용(Windows 미지원), 한국 시장 지원 불명, Tauric 계정/LLM 키 필요. 클론 삭제. 필요하면 WSL에서 재검토 |
| day-trader-skill-kr | 설치됨(주문 제외) | trader-kr-* 16종 + krcommon + trader-kr-analyst 에이전트. trader-kr-broker는 의도적으로 제외. 오프라인 데모 통과 |

## 건드린 곳
- onpre/stock/ai-tools/ (클론 3개 + 이 파일). 2026-12-07 C:\dev\stock-ai 에서 이동, 스킬·MCP 설치본은 영향 없음
- ~/.claude/skills: korean-stock-search, multi-asset-morning-briefing, krcommon, trader-kr-* (broker 제외)
- ~/.claude/agents/trader-kr-analyst.md
- MCP 등록 변경 없음, 환경변수 변경 없음, mojito2 및 기존 설정 파일 미접촉
