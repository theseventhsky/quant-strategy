import pandas as pd
def calculate_signal(df):
    """计算5/20日均线，生成金叉死叉信号，计算策略净值"""
    df = df.copy()

    df["ma5"] = df ["close"].rolling(window=5).mean()
    df["ma20"] = df["close"].rolling(window=20).mean()

    df["signal"] = 0
    gold_cross = (df["ma5"] > df["ma20"]) & (df["ma5"].shift(1) <= df["ma20"].shift(1))
    death_cross = (df["ma5"] < df["ma20"]) & (df["ma5"].shift(1) >= df["ma20"].shift(1))
    df.loc[gold_cross, "signal"] = 1
    df.loc[death_cross, "signal"] = -1

    df["position"] = df["signal"].replace({1: 1, -1: 0, 0: None})
    df["position"] = df["position"].ffill()
    df["position"] = df["position"].fillna(0)

    
    df["daily_return"] = df["close"].pct_change()
    df["strategy_return"] = df["position"].shift(1) * df["daily_return"]
    df["strategy_nav"] = (1 + df["strategy_return"]).cumprod()

    df["benchmark_nav"] = (1 + df["daily_return"]).cumprod()
    
    return df
if __name__ == "__main__":
    df = pd.read_csv("data.csv", parse_dates=["date"])
    df = calculate_signal(df)
    print(df[["date","close","ma5","ma20","signal","position","strategy_nav"]].tail(10))