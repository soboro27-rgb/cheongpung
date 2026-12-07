"""
100만원 포트폴리오 점검 (월 1회 권장). portfolio.json 기준 평가손익, 코스피 대비, 리스크 한도(risk.py) 점검.
고점(peak)은 data/portfolio_state.json 에 저장해 낙폭을 계산한다.
실행: python portfolio_check.py
"""
import json, sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import FinanceDataReader as fdr

import risk

DIR = Path(__file__).parent
P = json.loads((DIR / "portfolio.json").read_text(encoding="utf-8"))
STATE = DIR / "data" / "portfolio_state.json"


def last(code):
    s = fdr.DataReader(code, "2026-01-01")["Close"]
    return float(s.iloc[-1]), s.index[-1]


def load_peak():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {"peak": P["총자금"], "history": []}


def main():
    inv = val = 0
    holdings, newest = [], None
    print(f"{'종목':<16}{'수량':>5}{'매입가':>9}{'현재가':>9}{'수익률':>8}{'평가손익':>11}")
    for h in P["holdings"]:
        px, dt = last(h["code"])
        newest = dt if newest is None or dt > newest else newest
        cost, value = h["entry"] * h["qty"], px * h["qty"]
        inv += cost; val += value
        holdings.append({"name": h["name"], "value": value, "cost": cost, "bucket": h.get("bucket", "core")})
        print(f"{h['name']:<16}{h['qty']:>5}{h['entry']:>9,}{px:>9,.0f}{(px/h['entry']-1)*100:>7.1f}%{(px-h['entry'])*h['qty']:>+11,.0f}")
    cash = P["현금_실험대기"]; total = val + cash
    ret = total / P["총자금"] - 1

    start = pd.Timestamp(P["시작일"])
    k = fdr.DataReader("KS11", (start - pd.Timedelta(days=10)).strftime("%Y-%m-%d"))["Close"]
    base = k[k.index <= start]
    print(f"\n투자원금 {inv:,.0f} / 평가 {val:,.0f} / 현금 {cash:,.0f} / 총 {total:,.0f}원 ({ret*100:+.2f}%)")
    if len(base) and k.index[-1] > base.index[-1]:
        print(f"같은 기간 코스피 {(k.iloc[-1]/base.iloc[-1]-1)*100:+.2f}%")
    else:
        print("같은 기간 코스피: 아직 비교 가능한 데이터 없음")

    # 리스크 점검
    st = load_peak()
    st["peak"] = max(st["peak"], total)
    stale = (pd.Timestamp(datetime.now().date()) - newest).days if newest is not None else 99
    alerts = risk.evaluate(total, P["총자금"], st["peak"], holdings, stale,
                           {"satellite_halt": P.get("실험자금_한도손실", -0.15),
                            "total_loss_warn": P.get("전체_경고손실", -0.10)})
    print(f"\n[리스크 점검] 고점 {st['peak']:,.0f}원")
    for a in alerts:
        icon = {"INFO": "✅", "WARN": "⚠️", "HALT": "🛑"}[a.level]
        print(f"  {icon} {a.level} {a.rule}: {a.message}")

    st["history"].append({"date": datetime.now().strftime("%Y-%m-%d"), "total": round(total)})
    st["history"] = st["history"][-120:]
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
