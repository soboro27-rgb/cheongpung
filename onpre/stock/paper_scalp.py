"""
30분 단위 초단타 모의 시험 (실제 주문 없음, 가상 체결). 3일 보유 시험(paper_trial.py)과 별개.
  - 유니버스: 전일 거래대금 상위 코스피 보통주 중 주가 20만원 이하 30종목
  - 09:30부터 30분마다: 보유분 전량 매도 → 새로 5종목 매수(종목당 20만원). 15:20에 전량 청산(오버나잇 없음)
  - 변형 3가지를 같은 시각·같은 종목풀에서 동시에 운용해 비교
      TREND  : 직전 30분 상승률 상위 5 (추세 추종)
      REVERT : 직전 30분 하락률 상위 5 (반등 노림)
      RANDOM : 무작위 5 (대조군. 신호가 이것보다 못하면 신호 가치 없음)
  - 비용: 왕복 0.3% 차감
실행: python paper_scalp.py  (날마다 08:30 호출. 결과 누적: data/scalp_state.json, 리포트: data/scalp_report.md)
"""

import json
import random
import sys
import time
from datetime import datetime
from pathlib import Path

import FinanceDataReader as fdr

import kis_api

DIR = Path(__file__).parent / "data"
STATE = DIR / "scalp_state.json"
LOG = DIR / "scalp_run.log"
REPORT = DIR / "scalp_report.md"
LOCK = DIR / "scalp.lock"

UNIVERSE_N, MAX_PRICE, PICKS, PER_STOCK, COST = 30, 200_000, 5, 200_000, 0.003
TICKS = [f"{h:02d}:{m:02d}" for h in range(9, 16) for m in (0, 30)][1:-1]  # 09:30 ~ 15:00
FIRST_SNAP, FORCE_CLOSE = "09:01", "15:20"
VARIANTS = ["TREND", "REVERT", "RANDOM"]


def now():
    return datetime.now()


def hhmm():
    return now().strftime("%H:%M")


def log(msg):
    print(f"[{now():%m-%d %H:%M:%S}] {msg}", flush=True)


def wait_until(t):
    while hhmm() < t:
        time.sleep(10)


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"days": [], "trades": [], "open": {v: [] for v in VARIANTS}}


def save_state(s):
    STATE.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")


def universe():
    lst = fdr.StockListing("KOSPI")
    lst = lst[lst["Code"].str.match(r"^\d{5}0$") & (lst["Close"] <= MAX_PRICE) & (lst["Close"] >= 1000)]
    top = lst.sort_values("Amount", ascending=False).head(UNIVERSE_N)
    return dict(zip(top["Code"], top["Name"]))


def snap(codes):
    """종목풀 현재가 일괄 조회. 실패 종목은 제외(재시도 3회)."""
    out = {}
    for c in codes:
        for _ in range(3):
            try:
                px = kis_api.get_current_price(c)
                if px > 0:
                    out[c] = px
                    break
            except Exception:
                time.sleep(2)
        time.sleep(0.12)
    return out


def close_all(s, cur, names, today, t):
    for v in VARIANTS:
        for p in s["open"][v]:
            px = cur.get(p["code"], p["entry"])  # 시세 실패 시 보수적으로 본전 처리
            inv = p["entry"] * p["qty"]
            gross = (px - p["entry"]) * p["qty"]
            s["trades"].append({"date": today, "variant": v, "code": p["code"], "name": names[p["code"]],
                                "t_in": p["t_in"], "t_out": t, "entry": p["entry"], "exit": px,
                                "qty": p["qty"], "gross": gross, "net": round(gross - inv * COST)})
        s["open"][v] = []


def open_new(s, cur, prev, names, t, rng):
    ranked = sorted((c for c in cur if c in prev), key=lambda c: cur[c] / prev[c] - 1, reverse=True)
    if len(ranked) < PICKS:
        return
    picks = {"TREND": ranked[:PICKS], "REVERT": ranked[::-1][:PICKS], "RANDOM": rng.sample(ranked, PICKS)}
    for v in VARIANTS:
        s["open"][v] = [{"code": c, "entry": cur[c], "qty": max(1, PER_STOCK // cur[c]), "t_in": t} for c in picks[v]]


def write_report(s):
    lines = ["# 30분 단위 초단타 모의 시험 결과", "",
             f"- 거래일: {', '.join(s['days'])}  / 라운드당 종목 {PICKS}개 × {PER_STOCK:,}원, 비용 왕복 {COST*100:.1f}% 차감", "",
             "| 변형 | 거래수 | 승률 | 평균 순수익률 | 순손익 합계 |", "|---|---|---|---|---|"]
    for v in VARIANTS:
        tr = [x for x in s["trades"] if x["variant"] == v]
        if not tr:
            continue
        wins = sum(1 for x in tr if x["net"] > 0)
        avg = sum(x["net"] / (x["entry"] * x["qty"]) for x in tr) / len(tr) * 100
        lines.append(f"| {v} | {len(tr)} | {wins/len(tr)*100:.1f}% | {avg:+.3f}% | {sum(x['net'] for x in tr):+,}원 |")
    lines += ["", "일별 순손익(원)", "", "| 날짜 | " + " | ".join(VARIANTS) + " |", "|---|" + "---|" * len(VARIANTS)]
    for d in s["days"]:
        row = [sum(x["net"] for x in s["trades"] if x["date"] == d and x["variant"] == v) for v in VARIANTS]
        lines.append(f"| {d} | " + " | ".join(f"{r:+,}" for r in row) + " |")
    lines += ["", "※ TREND/REVERT가 RANDOM(대조군)보다 꾸준히 낫지 않으면 신호에 가치가 없다는 뜻입니다.",
              "※ 표본이 작아 참고용입니다. 체결 지연·호가 슬리피지는 비용 0.3%에 포함해 가정했습니다."]
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def _run():
    today = now().strftime("%Y-%m-%d")
    if now().weekday() >= 5:
        return log("주말 → 종료")
    s = load_state()
    if today in s["days"] and not any(s["open"].values()) and hhmm() >= FORCE_CLOSE:
        return log("오늘 이미 완료")
    if today not in s["days"]:
        s["days"].append(today)
        save_state(s)

    wait_until("08:55")
    names = universe()
    codes = list(names)
    log(f"유니버스 {len(codes)}종목: " + ", ".join(names.values()))
    rng = random.Random(today)

    wait_until(FIRST_SNAP)
    prev = snap(codes)
    log(f"기준 시세 {len(prev)}종목")

    for t in TICKS:
        if hhmm() > t:   # 재시작 시 이미 지난 틱은 건너뜀
            continue
        wait_until(t)
        cur = snap(codes)
        close_all(s, cur, names, today, t)
        open_new(s, cur, prev, names, t, rng)
        prev = cur
        save_state(s)
        day = [x for x in s["trades"] if x["date"] == today]
        log(f"{t} 라운드 | 오늘 누적 순손익 " + " / ".join(
            f"{v} {sum(x['net'] for x in day if x['variant']==v):+,}" for v in VARIANTS))

    wait_until(FORCE_CLOSE)
    cur = snap(codes)
    close_all(s, cur, names, today, FORCE_CLOSE)
    save_state(s)
    write_report(s)
    log("마감 청산 및 리포트 작성 완료")


def main():
    DIR.mkdir(exist_ok=True)
    if LOCK.exists() and time.time() - LOCK.stat().st_mtime < 12 * 3600:
        return log("다른 인스턴스 실행 중 → 종료")
    LOCK.write_text(str(now()))
    try:
        _run()
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
