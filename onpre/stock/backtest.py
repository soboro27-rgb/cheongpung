"""
백테스트: 현재 규칙 vs 모멘텀 월간 리밸런싱 vs 지수 보유
  - 데이터: FinanceDataReader (일봉, 수정주가)
  - 유니버스: 현재 코스피 시총 상위 N (생존편향 있음 → 결과가 실제보다 낙관적일 수 있음)
  - 비용: 왕복 0.3% (수수료+거래세+슬리피지 가정)
실행: python backtest.py
"""

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import FinanceDataReader as fdr

from config import WATCH_STOCKS, STRATEGY, TRADE
from obv_filter import add_obv

START, END = "2019-01-01", "2026-06-01"
TOP_N = 100
COST = 0.003           # 왕복 비용
CACHE = Path(__file__).parent / "data" / "bt_cache.pkl"


# ── 데이터 ─────────────────────────────────────────

def load_data() -> tuple[dict, pd.Series]:
    if CACHE.exists():
        return pickle.loads(CACHE.read_bytes())
    listing = fdr.StockListing("KOSPI").sort_values("Marcap", ascending=False).head(TOP_N)
    codes = list(dict.fromkeys(list(listing["Code"]) + list(WATCH_STOCKS)))
    data = {}
    for i, c in enumerate(codes, 1):
        try:
            df = fdr.DataReader(c, START, END)
            if len(df) > 300:
                data[c] = df[["Open", "High", "Low", "Close", "Volume"]]
        except Exception as e:
            print(f"  skip {c}: {e}")
        if i % 20 == 0:
            print(f"  데이터 {i}/{len(codes)}")
    idx = fdr.DataReader("KS11", START, END)["Close"]
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_bytes(pickle.dumps((data, idx)))
    return data, idx


# ── 성과 지표 ──────────────────────────────────────

def stats(name: str, equity: pd.Series, trades: int | None = None) -> dict:
    equity = equity.dropna()
    ret = equity.pct_change().dropna()
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    cagr = (equity.iloc[-1] / equity.iloc[0]) ** (1 / years) - 1
    mdd = (equity / equity.cummax() - 1).min()
    sharpe = ret.mean() / ret.std() * np.sqrt(252) if ret.std() > 0 else 0
    return {"전략": name, "총수익%": round((equity.iloc[-1] / equity.iloc[0] - 1) * 100, 1),
            "연복리%": round(cagr * 100, 1), "MDD%": round(mdd * 100, 1),
            "샤프": round(sharpe, 2), "거래수": trades}


# ── 전략 A: 현재 규칙 (외국인 수급 제외) ────────────

def _rsi(s, n=14):
    d = s.diff()
    g = d.clip(lower=0).rolling(n).mean()
    l = (-d.clip(upper=0)).rolling(n).mean()
    return 100 - 100 / (1 + g / l.replace(0, np.nan))


def run_current_rules(data: dict, label: str, max_hold=5, slot=TRADE["buy_amount"], obv=False):
    """신호: 종가 기준 → 다음날 시가 매수. 손절/익절은 일봉 고저로 판정(손절 우선, 갭은 시가 체결).
    obv=True: 진입 조건에 'OBV > OBV 20일 이평' 추가 (obv_filter.py)."""
    cfg = STRATEGY
    sig = {}
    for c, df in data.items():
        cl, v = df["Close"], df["Volume"]
        obv_ok = True
        if obv:
            o = add_obv(pd.DataFrame({"close": cl, "volume": v}))
            obv_ok = o["obv"] > o["obv_ma"]
        ma5, ma20 = cl.rolling(5).mean(), cl.rolling(20).mean()
        stage2 = (cl > ma20) & (ma20 > ma20.shift(5))
        stage4 = (cl < ma20) & (ma20 <= ma20.shift(5))
        score = (stage2.astype(int)
                 + (v / v.rolling(20).mean() >= cfg["volume_ratio"]).astype(int)
                 + (_rsi(cl) < cfg["rsi_buy_max"]).astype(int)
                 + ((cl - ma5).abs() / ma5 <= cfg["price_near_ma5"]).astype(int))
        # 수급 항목(외국인/기관)은 과거 데이터가 없어 제외 → 4점 만점 중 3점 이상으로 대응
        sig[c] = (stage2 & (score >= cfg["buy_score_min"] - 1) & obv_ok).shift(1).fillna(False), stage4

    dates = sorted(set().union(*[d.index for d in data.values()]))
    cash_pnl, pos, closed = {}, {}, []
    for dt in dates:
        # 청산
        for c in list(pos):
            df = data[c]
            if dt not in df.index:
                continue
            row = df.loc[dt]
            ep = pos[c]["ep"]
            stop, tgt = ep * (1 + TRADE["stop_loss"]), ep * (1 + TRADE["profit_target"])
            exit_p = None
            if row["Open"] <= stop:      exit_p = row["Open"]
            elif row["Low"] <= stop:     exit_p = stop
            elif row["High"] >= tgt:     exit_p = tgt
            elif sig[c][1].get(dt, False): exit_p = row["Close"]
            if exit_p is not None:
                pnl = (exit_p / ep - 1 - COST) * slot
                closed.append((dt, c, pnl)); cash_pnl[dt] = cash_pnl.get(dt, 0) + pnl
                del pos[c]
        # 진입 (전일 신호 → 오늘 시가)
        for c, (s, _) in sig.items():
            if len(pos) >= max_hold:
                break
            df = data[c]
            if c not in pos and dt in df.index and s.get(dt, False):
                pos[c] = {"ep": df.loc[dt, "Open"]}
    pnl_s = pd.Series(cash_pnl).reindex(dates).fillna(0).cumsum()
    equity = (max_hold * slot + pnl_s) / (max_hold * slot)
    wins = sum(1 for _, _, p in closed if p > 0)
    print(f"  [{label}] 거래 {len(closed)}건, 승률 {wins/max(len(closed),1)*100:.1f}%")
    return stats(f"현재규칙{'+OBV' if obv else ''}({label})", equity, len(closed))


# ── 전략 B: 모멘텀 월간 리밸런싱 ───────────────────

def run_momentum(data: dict, idx: pd.Series, top_k=20, trend_filter=True):
    close = pd.DataFrame({c: d["Close"] for c, d in data.items()}).ffill()
    mom = close.shift(21) / close.shift(252) - 1            # 12-1 모멘텀
    rebal = close.groupby([close.index.year, close.index.month]).tail(1).index
    ma200 = idx.rolling(200).mean()
    ret = close.pct_change()
    w = pd.DataFrame(0.0, index=close.index, columns=close.columns)
    cur = pd.Series(0.0, index=close.columns)
    turn = 0.0
    for dt in close.index:
        if dt in rebal:
            on = (not trend_filter) or (idx.get(dt, np.nan) > ma200.get(dt, np.nan))
            new = pd.Series(0.0, index=close.columns)
            if on and mom.loc[dt].notna().sum() >= top_k:
                pick = mom.loc[dt].nlargest(top_k).index
                new[pick] = 1 / top_k
            turn += (new - cur).abs().sum()
            cur = new
        w.loc[dt] = cur.values
    port = (w.shift(1) * ret).sum(axis=1)                   # 다음날부터 반영
    cost = (w.diff().abs().sum(axis=1) * COST / 2).fillna(0)  # 편도 비용
    port = (port - cost).loc[mom.dropna(how="all").index[0]:]
    name = "모멘텀 월간" + ("+추세필터" if trend_filter else "")
    return stats(name, (1 + port).cumprod(), int(turn * top_k / 2))


def main():
    print("데이터 로딩...")
    data, idx = load_data()
    print(f"종목 {len(data)}개, 기간 {START} ~ {END}")

    rows = []
    watch = {c: d for c, d in data.items() if c in WATCH_STOCKS}
    print("\n전략 A 실행")
    rows.append(run_current_rules(watch, "테마주15"))
    rows.append(run_current_rules(data, f"시총상위{len(data)}"))
    print("전략 A + OBV 필터 실행")
    rows.append(run_current_rules(watch, "테마주15", obv=True))
    rows.append(run_current_rules(data, f"시총상위{len(data)}", obv=True))
    print("전략 B 실행")
    rows.append(run_momentum(data, idx, 20, trend_filter=False))
    rows.append(run_momentum(data, idx, 20, trend_filter=True))

    # 벤치마크
    start_dt = pd.Timestamp(START) + pd.Timedelta(days=365)
    bench = idx.loc[start_dt:]
    rows.append(stats("코스피 보유", bench / bench.iloc[0], 0))
    ew = pd.DataFrame({c: d["Close"] for c, d in data.items()}).ffill().pct_change().mean(axis=1).loc[start_dt:]
    rows.append(stats("유니버스 동일가중 보유", (1 + ew).cumprod(), 0))

    out = pd.DataFrame(rows)
    print("\n" + out.to_string(index=False))
    out.to_csv(Path(__file__).parent / "data" / "bt_result.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
