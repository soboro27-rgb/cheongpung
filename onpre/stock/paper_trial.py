"""
3거래일 모의 시험 (실제 주문 없음, 가상 체결)
  - 첫날: 장 시작 전 모멘텀(12-1개월) 상위 5종목 선정 → 09:05 현재가에 가상 매수 (종목당 100만원)
  - 3거래일 보유하며 10분마다 평가손익 기록
  - 3일째 15:20 현재가에 가상 매도, 비용 왕복 0.3% 차감, 코스피 지수와 비교한 리포트 작성
실행: python paper_trial.py  (작업 스케줄러가 3일 모두 08:30에 호출, 이미 끝난 날/끝난 시험은 알아서 종료)
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path

import FinanceDataReader as fdr
import pandas as pd

import kis_api

DIR = Path(__file__).parent / "data"
STATE = DIR / "paper_trial.json"
LOG = DIR / "paper_trial_log.csv"
REPORT = DIR / "paper_trial_report.md"

N_STOCKS, PER_STOCK, TOTAL_DAYS, COST = 5, 1_000_000, 3, 0.003
BUY_AT, SNAP_EVERY, SELL_AT, CLOSE_AT = "09:05", 600, "15:20", "15:30"


def now():
    return datetime.now()


def hhmm():
    return now().strftime("%H:%M")


def log(msg):
    print(f"[{now():%m-%d %H:%M:%S}] {msg}", flush=True)


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else None


def save_state(s):
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")


def wait_until(t):
    while hhmm() < t:
        time.sleep(15)


def pick_stocks():
    """유동성 상위 100(전일 거래대금) 중 12-1개월 모멘텀 상위 5."""
    lst = fdr.StockListing("KOSPI")
    lst = lst[lst["Code"].str.match(r"^\d{5}0$") & (lst["Close"] >= 3000)]
    top = lst.sort_values("Amount", ascending=False).head(100)
    start = (now() - pd.Timedelta(days=420)).strftime("%Y-%m-%d")
    rows = []
    for code, name in zip(top["Code"], top["Name"]):
        try:
            c = fdr.DataReader(code, start)["Close"]
            if len(c) >= 253:
                rows.append((code, name, c.iloc[-22] / c.iloc[-253] - 1))
        except Exception:
            pass
    rows.sort(key=lambda r: r[2], reverse=True)
    return [{"code": c, "name": n, "mom": round(m, 3)} for c, n, m in rows[:N_STOCKS]]


def kospi_close():
    return float(fdr.DataReader("KS11", now().strftime("%Y-%m-%d"))["Close"].iloc[-1])


def price(code, tries=30):
    """현재가 조회 (0원/오류 시 재시도). 끝내 실패하면 예외."""
    for i in range(tries):
        try:
            px = kis_api.get_current_price(code)
            if px > 0:
                return px
        except Exception as e:
            log(f"시세 오류 {code}: {e}")
        time.sleep(10)
    raise RuntimeError(f"시세 조회 실패: {code}")


def snapshot(s):
    ts = now().strftime("%Y-%m-%d %H:%M:%S")
    lines, tot = [], 0
    for p in s["positions"]:
        try:
            px = price(p["code"])
        except Exception as e:
            log(f"시세 실패 {p['name']}: {e}")
            continue
        p["last"] = px
        tot += (px - p["entry"]) * p["qty"]
        lines.append(f"{ts},{p['code']},{p['name']},{p['entry']},{px},{p['qty']},{(px/p['entry']-1)*100:.2f}")
    if lines:
        new = not LOG.exists()
        with LOG.open("a", encoding="utf-8-sig") as f:
            if new:
                f.write("time,code,name,entry,price,qty,pnl_pct\n")
            f.write("\n".join(lines) + "\n")
        log(f"평가손익 {tot:+,}원")
    save_state(s)


def write_report(s):
    pos = s["positions"]
    invested = sum(p["entry"] * p["qty"] for p in pos)
    gross = sum((p["exit"] - p["entry"]) * p["qty"] for p in pos)
    cost = invested * COST
    net = gross - cost
    idx_ret = (s["kospi_end"] / s["kospi_start"] - 1) * 100
    lines = [
        "# 3거래일 모의 시험 결과", "",
        f"- 기간: {s['dates'][0]} ~ {s['dates'][-1]} (거래일 {len(s['dates'])}일)",
        f"- 방식: 모멘텀(12-1개월) 상위 {N_STOCKS}종목, 종목당 {PER_STOCK:,}원 가상 매수 후 보유",
        f"- 투자금 {invested:,}원 / 손익(비용 전) {gross:+,.0f}원 / 비용 {cost:,.0f}원 / **순손익 {net:+,.0f}원 ({net/invested*100:+.2f}%)**",
        f"- 같은 기간 코스피: {idx_ret:+.2f}% (시작 {s['kospi_start']:.1f} → 종료 {s['kospi_end']:.1f})", "",
        "| 종목 | 모멘텀 | 매수가 | 매도가 | 수익률 | 손익 |", "|---|---|---|---|---|---|",
    ]
    for p in pos:
        lines.append(f"| {p['name']}({p['code']}) | {p['mom']*100:+.0f}% | {p['entry']:,} | {p['exit']:,} | "
                     f"{(p['exit']/p['entry']-1)*100:+.2f}% | {(p['exit']-p['entry'])*p['qty']:+,}원 |")
    lines += ["", "※ 3일 표본이라 운인지 실력인지 구분할 수 없습니다. 참고용 결과입니다.",
              f"※ 10분 단위 시세 기록: {LOG.name}"]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    log(f"리포트 작성: {REPORT}")


def main():
    DIR.mkdir(exist_ok=True)
    lock = DIR / "paper_trial.lock"
    if lock.exists() and time.time() - lock.stat().st_mtime < 12 * 3600:
        return log("다른 인스턴스 실행 중 → 종료")
    lock.write_text(str(now()))
    try:
        _main()
    finally:
        lock.unlink(missing_ok=True)


def _main():
    today = now().strftime("%Y-%m-%d")
    if now().weekday() >= 5:
        return log("주말 → 종료")
    s = load_state()
    if s and s.get("done"):
        return log("이미 시험 종료됨")
    resumed = bool(s and today in s["dates"])
    if resumed:
        log("오늘 중단된 실행 이어하기")

    wait_until("08:50")
    if not s:
        log("종목 선정 중...")
        s = {"dates": [], "positions": [], "done": False}
        s["positions"] = pick_stocks()
        log("선정: " + ", ".join(f"{p['name']}({p['mom']*100:+.0f}%)" for p in s["positions"]))
        save_state(s)
    if not resumed:
        s["dates"].append(today)
        save_state(s)

    wait_until("09:00")
    if not s["positions"][0].get("entry"):
        wait_until(BUY_AT)
        for p in s["positions"]:
            p["entry"] = price(p["code"])
            p["qty"] = max(1, PER_STOCK // p["entry"])
            log(f"가상 매수 {p['name']} {p['entry']:,}원 × {p['qty']}주")
        # 코스피 비교 기준 = 직전 거래일 종가
        k = fdr.DataReader("KS11", (now() - pd.Timedelta(days=10)).strftime("%Y-%m-%d"))["Close"]
        s["kospi_start"] = float(k[k.index < pd.Timestamp(today)].iloc[-1])
        save_state(s)

    final = len(s["dates"]) >= TOTAL_DAYS
    last = SELL_AT if final else CLOSE_AT
    while hhmm() < last:
        snapshot(s)
        time.sleep(SNAP_EVERY)

    if final:
        for p in s["positions"]:
            p["exit"] = price(p["code"])
            log(f"가상 매도 {p['name']} {p['exit']:,}원 ({(p['exit']/p['entry']-1)*100:+.2f}%)")
        wait_until("15:40")  # 지수 종가 확정 대기
        s["kospi_end"] = kospi_close()
        s["done"] = True
        save_state(s)
        write_report(s)
    else:
        snapshot(s)
        log(f"{len(s['dates'])}일차 종료")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
