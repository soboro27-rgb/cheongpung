"""
OBV 단독 vs 추세필터(20/60일선) 결합 검증 (일봉 기준, KRX 데이터 불필요)
  매월 말 시점에 조건을 만족한 종목의 다음 21거래일 수익률을 비교 (진입=다음날 종가, 비용 0.3% 차감)
  종목군: (1) PIT 코스피 거래대금 상위100  (2) 감시 테마주 15개(bt_cache)
  조건: 전체 / 추세 / OBV단독 / 추세+OBV / 추세+OBV(OBV 기간 10·20·40)
  손절: 보유 중 종가가 진입가 대비 -4% 이하면 그날 종가 청산 (일봉 종가 기준 근사)
실행: python obv_combo_test.py
"""

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).parent / "data"
COST, H, STOP, TOP_N = 0.003, 21, -0.04, 100
EVAL_FROM = pd.Timestamp("2019-07-01")


def load_groups():
    d, idx, _ = pickle.loads((DATA / "bt_pit_cache.pkl").read_bytes())
    pit = (pd.DataFrame({k: v["Close"] for k, v in d.items()}),
           pd.DataFrame({k: v["Volume"] for k, v in d.items()}))
    d2, _ = pickle.loads((DATA / "bt_cache.pkl").read_bytes())
    sys.path.insert(0, str(Path(__file__).parent))
    watch_codes = ["010170", "000500", "219130", "109080", "006340", "103590", "006260", "229640",
                   "025820", "008490", "247540", "086520", "035900", "263750", "041510"]
    w = {c: d2[c] for c in watch_codes if c in d2}
    watch = (pd.DataFrame({k: v["Close"] for k, v in w.items()}),
             pd.DataFrame({k: v["Volume"] for k, v in w.items()}))
    return {"PIT 거래대금상위100": (pit, True), "감시 테마주": (watch, False)}


def conditions(c, v, n_obv):
    sign = np.sign(c.diff().fillna(0))
    obv = (sign * v.fillna(0)).cumsum()
    ma20, ma60 = c.rolling(20).mean(), c.rolling(60).mean()
    trend = (c > ma20) & (ma20 > ma60)
    obv_up = obv > obv.rolling(n_obv).mean()
    return trend, obv_up


def fwd_with_stop(c):
    """다음날 종가 진입 → H일 보유, 종가가 -4% 이하가 되는 첫 날 청산. 비용 차감."""
    entry = c.shift(-1)
    out = pd.DataFrame(np.nan, index=c.index, columns=c.columns)
    arr = c.values
    ent = entry.values
    n = len(c)
    res = np.full(arr.shape, np.nan)
    for i in range(n - H - 1):
        e = ent[i]
        path = arr[i + 2: i + 2 + H] / e - 1                  # 진입 다음날부터 H일
        hit = path <= STOP
        first = np.where(hit.any(axis=0), hit.argmax(axis=0), H - 1)
        res[i] = path[first, np.arange(arr.shape[1])] - COST
    return pd.DataFrame(res, index=c.index, columns=c.columns)


def evaluate(name, c, v, use_pit):
    c = c.ffill()
    me = c.groupby([c.index.year, c.index.month]).tail(1).index
    me = me[me >= EVAL_FROM]
    if use_pit:
        val = (c * v).rolling(60, min_periods=40).mean()
        last_valid = c.apply(lambda s: s.last_valid_index())
        trading = v.notna()
    fwd = fwd_with_stop(c)
    fwd_nostop = (c.shift(-(H + 1)) / c.shift(-1) - 1 - COST)
    rows = []
    variants = [("전체(필터없음)", None, None)]
    for n in (10, 20, 40):
        variants += [(f"OBV단독({n}일)", False, n), (f"추세+OBV({n}일)", True, n)]
    variants.insert(1, ("추세만(20/60일선)", True, None))
    for label, need_trend, n in variants:
        r_stop, r_raw, cnt = [], [], 0
        for dt in me:
            if use_pit:
                alive = val.loc[dt].notna() & (last_valid >= dt) & trading.loc[dt]
                pool = val.loc[dt][alive].nlargest(TOP_N).index
            else:
                pool = c.columns[c.loc[dt].notna()]
            mask = pd.Series(True, index=pool)
            if need_trend is not None or n is not None:
                trend, obv_up = conditions(c, v, n or 20)
                if need_trend:
                    mask &= trend.loc[dt, pool]
                if n is not None:
                    mask &= obv_up.loc[dt, pool]
            sel = mask[mask].index
            if len(sel) == 0:
                continue
            a, b = fwd.loc[dt, sel].dropna(), fwd_nostop.loc[dt, sel].dropna()
            if len(a):
                r_stop.append(a.mean()); r_raw.append(b.mean()); cnt += len(a)
        if r_stop:
            r_stop, r_raw = np.array(r_stop), np.array(r_raw)
            rows.append({"조건": label, "월수": len(r_stop), "평균종목수": round(cnt / len(r_stop), 1),
                         "월평균% (손절X)": round(r_raw.mean() * 100, 2),
                         "월평균% (손절-4%)": round(r_stop.mean() * 100, 2),
                         "월승률%": round((r_stop > 0).mean() * 100),
                         "t값": round(r_stop.mean() / r_stop.std() * np.sqrt(len(r_stop)), 2)})
    print(f"\n== {name} ==")
    print(pd.DataFrame(rows).to_string(index=False))


def main():
    for name, ((c, v), pit) in load_groups().items():
        evaluate(name, c, v, pit)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
