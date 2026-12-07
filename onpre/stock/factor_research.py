"""
다변수 팩터 리서치 (point-in-time 유니버스, 생존편향 제거 풀 사용)
  1) 팩터별 월간 Rank IC / 상하위 5분위 수익 차이 → 어떤 변수가 실제로 예측력이 있는지 검증
  2) 복합점수(여러 팩터 z-score 합성) top-K 월간 리밸런싱 백테스트 (워크포워드: 과거 IC로만 팩터 선택)
데이터: data/bt_pit_cache.pkl (종가·거래량만 있음 → 가격/거래량 파생 변수만 사용)
실행: python factor_research.py
"""

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).parent / "data"
EVAL_FROM = pd.Timestamp("2019-07-01")
TOP_N, TOP_K, COST, HORIZON = 100, 20, 0.003, 21


# ── 팩터 정의 (값이 클수록 좋다고 가정하는 방향으로 통일) ──────────

def build_factors(close: pd.DataFrame, vol: pd.DataFrame) -> dict[str, pd.DataFrame]:
    c = close.ffill()
    r1 = c.pct_change()
    d = c.diff()
    sign = np.sign(d.fillna(0))
    obv = (sign * vol.fillna(0)).cumsum()
    vsum20 = vol.rolling(20, min_periods=15).sum()
    gain = d.clip(lower=0).rolling(14).mean()
    loss = (-d.clip(upper=0)).rolling(14).mean()
    rsi = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    value = (c * vol)

    F = {
        # 추세/모멘텀
        "mom_12_1":     c.shift(21) / c.shift(252) - 1,
        "mom_6_1":      c.shift(21) / c.shift(126) - 1,
        "mom_3":        c / c.shift(63) - 1,
        "high52_near":  c / c.rolling(252, min_periods=200).max(),
        "ma20_dist":    c / c.rolling(20).mean() - 1,
        "ma60_dist":    c / c.rolling(60).mean() - 1,
        "ma_align":     (c.rolling(20).mean() / c.rolling(60).mean() - 1),
        # 단기 반전
        "rev_1m":       -(c / c.shift(21) - 1),
        "rev_1w":       -(c / c.shift(5) - 1),
        "rsi_low":      -rsi,
        # 위험
        "low_vol_60":   -r1.rolling(60, min_periods=40).std(),
        "low_down_vol": -r1.clip(upper=0).rolling(60, min_periods=40).std(),
        "low_maxjump":  -r1.rolling(21).max(),
        # 거래량/수급
        "obv_slope":    (obv - obv.shift(20)) / vsum20,
        "obv_above_ma": (obv / obv.rolling(20).mean().abs().replace(0, np.nan)) - np.sign(obv),
        "vol_surge":    vol.rolling(20, min_periods=15).mean() / vol.rolling(60, min_periods=40).mean(),
        "value_trend":  value.rolling(20, min_periods=15).mean() / value.rolling(120, min_periods=80).mean(),
        # 유동성(작은 종목 선호 아님, 큰 종목 선호)
        "liquidity":    np.log(value.rolling(60, min_periods=40).mean()),
    }
    return F


def zscore_rows(df: pd.DataFrame) -> pd.DataFrame:
    return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1).replace(0, np.nan), axis=0)


# ── 유니버스/기준 데이터 ──────────────────────────────────────

def prepare():
    data, idx, delisted = pickle.loads((DATA / "bt_pit_cache.pkl").read_bytes())
    close = pd.DataFrame({k: v["Close"] for k, v in data.items()})
    vol = pd.DataFrame({k: v["Volume"] for k, v in data.items()})
    value = (close * vol).rolling(60, min_periods=40).mean()
    last_valid = close.apply(lambda s: s.last_valid_index())
    month_end = close.groupby([close.index.year, close.index.month]).tail(1).index
    month_end = month_end[month_end >= EVAL_FROM]
    # 월말 시점 유니버스 (그 시점까지의 거래대금 상위 TOP_N, 당일 거래 중인 종목만)
    uni = pd.DataFrame(False, index=month_end, columns=close.columns)
    for dt in month_end:
        alive = value.loc[dt].notna() & (last_valid >= dt)
        uni.loc[dt, value.loc[dt][alive].nlargest(TOP_N).index] = True
    # 선행수익: 다음 거래일 시가 대용(종가) 진입 → HORIZON일 후 종가
    c = close.ffill()
    fwd = c.shift(-(HORIZON + 1)) / c.shift(-1) - 1
    return close, vol, c, idx, uni, fwd.loc[month_end]


# ── 1) 팩터별 검증 ───────────────────────────────────────────

def factor_report(F, uni, fwd):
    rows, ics = [], {}
    for name, f in F.items():
        f = f.loc[uni.index].where(uni)
        y = fwd.where(uni)
        ic = f.rank(axis=1).corrwith(y.rank(axis=1), axis=1).dropna()
        ics[name] = ic
        # 5분위 수익 차이
        q = f.rank(axis=1, pct=True)
        top = y.where(q > 0.8).mean(axis=1)
        bot = y.where(q <= 0.2).mean(axis=1)
        spread = (top - bot).dropna()
        h = len(ic) // 2
        rows.append({
            "팩터": name,
            "평균IC": round(ic.mean(), 3),
            "IC t값": round(ic.mean() / ic.std() * np.sqrt(len(ic)), 2),
            "IC>0 비율%": round((ic > 0).mean() * 100),
            "전반IC": round(ic.iloc[:h].mean(), 3),
            "후반IC": round(ic.iloc[h:].mean(), 3),
            "상-하위5분위 월%": round(spread.mean() * 100, 2),
            "상위20% 월%": round(top.mean() * 100, 2),
        })
    out = pd.DataFrame(rows).sort_values("IC t값", ascending=False)
    return out, pd.DataFrame(ics)


# ── 2) 복합점수 워크포워드 ───────────────────────────────────

def composite_backtest(F, uni, ics, close, c, idx, min_hist=24, t_cut=1.0, top_k=TOP_K, trend=True):
    """각 리밸런싱 시점마다 '그 시점 이전' IC 이력으로 팩터를 고르고 (t값>t_cut, 부호 포함) 점수 합성."""
    # 이상치에 강하도록 순위 기반 z-score 사용
    Z = {n: zscore_rows(f.loc[uni.index].where(uni).rank(axis=1)) for n, f in F.items()}
    dates = list(uni.index)
    ret = c.pct_change().fillna(0.0)
    ma200 = idx.rolling(200).mean()
    cur = pd.Series(0.0, index=close.columns)
    W = pd.DataFrame(0.0, index=close.index[close.index >= EVAL_FROM], columns=close.columns)
    picks_log = []
    for i, dt in enumerate(dates):
        # 선행수익이 dt+HORIZON 에 확정되므로 dt 시점엔 HORIZON/21 개월 전 IC까지만 사용 가능
        hist = ics.iloc[: max(i - 1, 0)]
        new = pd.Series(0.0, index=close.columns)
        on = (not trend) or (idx.loc[dt] > ma200.loc[dt])
        if len(hist) >= min_hist and on:
            t = hist.mean() / hist.std() * np.sqrt(len(hist))
            use = t[t.abs() > t_cut]
            if len(use):
                score = sum(Z[n].loc[dt] * np.sign(t[n]) * min(abs(t[n]), 4) for n in use.index)
                score = score[uni.loc[dt]].dropna()
                if len(score) >= top_k:
                    new[score.nlargest(top_k).index] = 1 / top_k
                    picks_log.append((dt, list(use.index)))
        cur = new
        nxt = dates[i + 1] if i + 1 < len(dates) else W.index[-1] + pd.Timedelta(days=1)
        W.loc[(W.index > dt) & (W.index <= nxt)] = cur.values       # 다음날부터 보유
    port = (W.shift(1).fillna(0) * ret.loc[W.index]).sum(axis=1)
    port -= (W.diff().abs().sum(axis=1) * COST / 2).fillna(0)
    return port, picks_log


def stats(name, port):
    eq = (1 + port).cumprod()
    years = (eq.index[-1] - eq.index[0]).days / 365.25
    return {"전략": name, "총수익%": round((eq.iloc[-1] - 1) * 100, 1),
            "연복리%": round((eq.iloc[-1] ** (1 / years) - 1) * 100, 1),
            "MDD%": round((eq / eq.cummax() - 1).min() * 100, 1),
            "샤프": round(port.mean() / port.std() * np.sqrt(252), 2)}


def main():
    close, vol, c, idx, uni, fwd = prepare()
    print(f"기간 {uni.index[0]:%Y-%m} ~ {uni.index[-1]:%Y-%m}, 리밸런싱 {len(uni)}회, 유니버스 상위 {TOP_N}\n")
    F = build_factors(close, vol)

    rep, ics = factor_report(F, uni, fwd)
    print("== 팩터별 예측력 (21거래일 선행수익, Rank IC) ==")
    print(rep.to_string(index=False))
    rep.to_csv(DATA / "factor_report.csv", index=False, encoding="utf-8-sig")

    rows = []
    for t_cut in (1.0, 2.0):
        for k in (10, 20):
            p, log = composite_backtest(F, uni, ics, close, c, idx, t_cut=t_cut, top_k=k)
            p = p.loc[p.index >= uni.index[24]]
            rows.append(stats(f"복합점수 워크포워드 t>{t_cut} top{k}", p))
    b = idx.loc[uni.index[24]:].pct_change().fillna(0)
    rows.append(stats("코스피 보유", b))
    print("\n== 복합점수 워크포워드 백테스트 (과거 IC로만 팩터 선택, 추세필터 ON) ==")
    print(pd.DataFrame(rows).to_string(index=False))
    print("\n마지막 리밸런싱에서 사용된 팩터:", log[-1][1] if log else "없음")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
