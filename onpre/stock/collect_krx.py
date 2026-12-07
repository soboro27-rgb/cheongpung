"""
KRX 과거 데이터 수집 (월말 단면): PER/PBR/EPS/BPS/배당수익률 + 최근 20거래일 외국인·기관·개인 순매수대금
  - pykrx는 KRX 로그인 필수 → .env(또는 환경변수)에 KRX_ID, KRX_PW 필요 (data.krx.co.kr 무료 계정)
  - 월말(리밸런싱 시점)마다 한 번씩만 조회하고, 날짜별로 data/krx/ 에 캐시 → 중단 후 재실행하면 이어서 수집
  - 상장폐지 종목도 그 시점에 상장돼 있었으면 단면에 포함됨 (생존편향 없음)
실행: python collect_krx.py
출력: data/krx_monthly.pkl  (dict: 'fund', 'flow' → 각각 MultiIndex(날짜, 종목코드) DataFrame)
"""

import os
import sys
import time
from pathlib import Path

import pandas as pd

DIR = Path(__file__).parent
CACHE = DIR / "data" / "krx"
OUT = DIR / "data" / "krx_monthly.pkl"
START, END = "2019-05-01", "2026-06-01"
INVESTORS = {"외국인": "frgn", "기관합계": "inst", "개인": "indiv"}


def load_env():
    env = DIR / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def month_ends():
    """실제 거래일 기준 월말 (코스피 지수 일봉에서 추출)."""
    import FinanceDataReader as fdr
    idx = fdr.DataReader("KS11", START, END)["Close"]
    return list(idx.groupby([idx.index.year, idx.index.month]).tail(1).index)


def collect_one(stock, dt: pd.Timestamp, prev: pd.Timestamp):
    """dt 시점 단면. prev = 20거래일 전 날짜(수급 집계 시작)."""
    d, p = dt.strftime("%Y%m%d"), prev.strftime("%Y%m%d")
    f = stock.get_market_fundamental(d, market="KOSPI")           # BPS PER PBR EPS DIV DPS
    cap = stock.get_market_cap(d, market="KOSPI")[["시가총액"]]
    fund = f.join(cap, how="left")
    flows = {}
    for inv, tag in INVESTORS.items():
        n = stock.get_market_net_purchases_of_equities(p, d, "KOSPI", inv)
        flows[f"net_{tag}"] = n["순매수거래대금"]
    flow = pd.DataFrame(flows)
    return fund, flow


def main():
    load_env()
    if not (os.environ.get("KRX_ID") and os.environ.get("KRX_PW")):
        sys.exit("KRX_ID / KRX_PW 가 없습니다. onpre/stock/.env 에 추가하세요.")
    CACHE.mkdir(parents=True, exist_ok=True)
    # 차단 방지: pykrx는 import 할 때마다 KRX에 로그인함 → 실패 후 24시간은 재시도하지 않음
    block = CACHE / ".login_failed"
    if block.exists() and time.time() - block.stat().st_mtime < 24 * 3600:
        sys.exit("최근 KRX 로그인 실패 기록이 있어 24시간 동안 실행하지 않습니다 (계정 차단 방지).")
    try:
        from pykrx import stock
    except Exception as e:
        block.write_text(str(e))
        sys.exit(f"KRX 로그인 실패 → 24시간 뒤 다시 실행하세요: {type(e).__name__}")
    block.unlink(missing_ok=True)
    ends = month_ends()
    all_days = pd.DatetimeIndex(ends)
    funds, flows = [], []
    for i, dt in enumerate(ends):
        f_path = CACHE / f"{dt:%Y%m%d}.pkl"
        if f_path.exists():
            fund, flow = pd.read_pickle(f_path)
        else:
            prev = dt - pd.Timedelta(days=28)                   # 약 20거래일
            for attempt in range(3):
                try:
                    fund, flow = collect_one(stock, dt, prev)
                    break
                except Exception as e:
                    print(f"  재시도 {dt:%Y-%m-%d}: {type(e).__name__} {str(e)[:80]}")
                    time.sleep(3)
            else:
                print(f"  건너뜀 {dt:%Y-%m-%d}")
                continue
            if fund.empty:
                print(f"  빈 단면 {dt:%Y-%m-%d} (로그인/휴장 확인)")
                continue
            pd.to_pickle((fund, flow), f_path)
            time.sleep(3)                                       # 요청 간 간격 (과다 요청 방지)
        funds.append(fund.assign(date=dt)); flows.append(flow.assign(date=dt))
        print(f"[{i+1}/{len(ends)}] {dt:%Y-%m-%d} 종목 {len(fund)}")

    fund = pd.concat(funds).reset_index().rename(columns={"티커": "code", "index": "code"}).set_index(["date", "code"])
    flow = pd.concat(flows).reset_index().rename(columns={"티커": "code", "index": "code"}).set_index(["date", "code"])
    pd.to_pickle({"fund": fund, "flow": flow}, OUT)
    print(f"\n저장: {OUT}  (재무 {len(fund)}행, 수급 {len(flow)}행)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
