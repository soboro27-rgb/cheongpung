"""
생존편향 제거 백테스트 (point-in-time 유니버스)
  - 종목 풀: 현재 코스피 보통주 전체 + 2019-06 이후 상장폐지된 코스피 보통주
  - 리밸런싱 시점마다 '그 시점까지의' 최근 60일 평균 거래대금 상위 N개만 후보 (미래 정보 미사용)
  - 상장폐지 종목은 마지막 거래일 종가에서 가격 고정(이후 수익률 0)
실행: python backtest_pit.py
"""

import pickle
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import FinanceDataReader as fdr

from backtest import stats, COST

START, END = "2018-01-01", "2026-06-01"
EVAL_FROM = pd.Timestamp("2019-07-01")
CACHE = Path(__file__).parent / "data" / "bt_pit_cache.pkl"


def _fetch(c):
    try:
        df = fdr.DataReader(c, START, END)
        return c, (df[["Close", "Volume"]] if len(df) > 100 else None)
    except Exception:
        return c, None


def load_pool():
    if CACHE.exists():
        return pickle.loads(CACHE.read_bytes())
    cur = fdr.StockListing("KOSPI")
    cur = cur[cur["Code"].str.match(r"^\d{5}0$")]          # 보통주(끝자리 0)
    dl = fdr.StockListing("KRX-DELISTING")
    dl = dl[(dl["Market"] == "KOSPI") & (dl["SecuGroup"] == "주권")
            & (pd.to_datetime(dl["DelistingDate"]) >= "2019-06-01")
            & dl["Symbol"].str.match(r"^\d{5}0$")]
    codes = list(dict.fromkeys(list(cur["Code"]) + list(dl["Symbol"])))
    print(f"현재 {len(cur)} + 상폐 {len(dl)} → {len(codes)}종목 수집")
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(_fetch, codes))
    data = {c: d for c, d in res if d is not None}
    idx = fdr.DataReader("KS11", START, END)["Close"]
    out = (data, idx, set(dl["Symbol"]) & set(data))
    CACHE.write_bytes(pickle.dumps(out))
    return out


def run(data, idx, top_n=100, top_k=20, trend=True, mom_lb=(252, 21)):
    close = pd.DataFrame({c: d["Close"] for c, d in data.items()})
    vol = pd.DataFrame({c: d["Volume"] for c, d in data.items()})
    last_valid = close.apply(lambda s: s.last_valid_index())
    value = (close * vol).rolling(60, min_periods=40).mean()      # 값이 NaN이면 비거래 → 후보 제외
    close_f = close.ffill()
    ret = close_f.pct_change().fillna(0.0)
    mom = close_f.shift(mom_lb[1]) / close_f.shift(mom_lb[0]) - 1
    ma200 = idx.rolling(200).mean()
    days = close.index[close.index >= EVAL_FROM]
    month_end = set(close.groupby([close.index.year, close.index.month]).tail(1).index)

    cur = pd.Series(0.0, index=close.columns)
    W, turns = [], 0.0
    for dt in days:
        if dt in month_end:
            alive = value.loc[dt].notna() & (last_valid >= dt)         # 당일 거래 중인 종목
            liquid = value.loc[dt][alive].nlargest(top_n).index
            on = (not trend) or (idx.loc[dt] > ma200.loc[dt])
            new = pd.Series(0.0, index=close.columns)
            cand = mom.loc[dt, liquid].dropna()
            if on and len(cand) >= top_k:
                new[cand.nlargest(top_k).index] = 1 / top_k
            turns += (new - cur).abs().sum() / 2
            cur = new
        W.append(cur.values)
    W = pd.DataFrame(W, index=days, columns=close.columns)
    port = (W.shift(1).fillna(0) * ret.loc[days]).sum(axis=1)
    port -= (W.diff().abs().sum(axis=1) * COST / 2).fillna(0)
    return port, int(turns * top_k)


def pit_equal_weight(data, top_n=100):
    close = pd.DataFrame({c: d["Close"] for c, d in data.items()})
    vol = pd.DataFrame({c: d["Volume"] for c, d in data.items()})
    value = (close * vol).rolling(60, min_periods=40).mean()
    ret = close.ffill().pct_change().fillna(0.0)
    days = close.index[close.index >= EVAL_FROM]
    month_end = set(close.groupby([close.index.year, close.index.month]).tail(1).index)
    last_valid = close.apply(lambda s: s.last_valid_index())
    cur = pd.Series(0.0, index=close.columns); W = []
    for dt in days:
        if dt in month_end:
            alive = value.loc[dt].notna() & (last_valid >= dt)
            pick = value.loc[dt][alive].nlargest(top_n).index
            cur = pd.Series(0.0, index=close.columns); cur[pick] = 1 / len(pick)
        W.append(cur.values)
    W = pd.DataFrame(W, index=days, columns=close.columns)
    port = (W.shift(1).fillna(0) * ret.loc[days]).sum(axis=1)
    return port - (W.diff().abs().sum(axis=1) * COST / 2).fillna(0)


def yearly(port: pd.Series) -> dict:
    return ((1 + port).groupby(port.index.year).prod() - 1).mul(100).round(1).to_dict()


def main():
    data, idx, delisted = load_pool()
    print(f"수집 {len(data)}종목 (상폐 {len(delisted)}개 포함)\n")
    rows, yrs = [], {}

    def add(name, port, trades=None):
        eq = (1 + port).cumprod()
        rows.append(stats(name, eq, trades)); yrs[name] = yearly(port)

    for k in (10, 20, 30):
        for tr in (False, True):
            p, t = run(data, idx, 100, k, tr)
            add(f"모멘텀 top{k}" + ("+추세필터" if tr else ""), p, t)
    add("유니버스 동일가중(PIT)", pit_equal_weight(data))
    b = idx.loc[EVAL_FROM:].pct_change().fillna(0)
    add("코스피 보유", b, 0)

    out = pd.DataFrame(rows)
    print(out.to_string(index=False))
    print("\n연도별 수익률(%)")
    print(pd.DataFrame(yrs).T.to_string())
    out.to_csv(Path(__file__).parent / "data" / "bt_pit_result.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
