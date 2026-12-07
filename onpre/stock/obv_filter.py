import numpy as np
import pandas as pd


def add_obv(df: pd.DataFrame, ma: int = 20) -> pd.DataFrame:
    """df 컬럼: close, volume (날짜 오름차순). OBV와 OBV 이동평균 추가."""
    df = df.copy()
    direction = np.sign(df["close"].diff().fillna(0))
    df["obv"] = (direction * df["volume"]).cumsum()
    df["obv_ma"] = df["obv"].rolling(ma).mean()
    df["price_ma"] = df["close"].rolling(ma).mean()
    return df


def obv_buy_signal(df: pd.DataFrame) -> pd.Series:
    """매수 조건: OBV가 OBV이평 상향돌파 + 종가가 가격이평 위."""
    cross_up = (df["obv"] > df["obv_ma"]) & (df["obv"].shift() <= df["obv_ma"].shift())
    return cross_up & (df["close"] > df["price_ma"])


def obv_bull_divergence(df: pd.DataFrame, n: int = 20) -> pd.Series:
    """상승 다이버전스: 주가는 n일 신저가 근처인데 OBV는 n일 전보다 높음."""
    price_low = df["close"] <= df["close"].rolling(n).min() * 1.01
    obv_higher = df["obv"] > df["obv"].shift(n)
    return price_low & obv_higher


if __name__ == "__main__":
    # 테스트용 더미 데이터
    rng = np.random.default_rng(0)
    close = 10000 + rng.normal(0, 100, 120).cumsum()
    vol = rng.integers(10_000, 100_000, 120)
    df = add_obv(pd.DataFrame({"close": close, "volume": vol}))
    df["buy"] = obv_buy_signal(df)
    df["bull_div"] = obv_bull_divergence(df)
    print(df.tail(5)[["close", "obv", "obv_ma", "buy", "bull_div"]])
    print("매수신호 횟수:", int(df["buy"].sum()))
