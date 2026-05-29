import pandas as pd
import numpy as np
def compute_metrics(df):
    """返回绩效"""
    nav = df["strategy_nav"]
    bench = df["benchmark_nav"]
    n = len(df)
    
    total_ret = nav.iloc[-1] - 1
    bench_total_ret =bench.iloc[-1] -1

    annual_ret = (1 + total_ret) ** (252/n) -1
    bench_annual_ret = (1 + bench_total_ret) ** (252/n) -1

    drawndown = nav / nav.cummax() - 1
    max_dd = drawndown.min()
    bench_drawdown = bench / bench.cummax() - 1
    bench_max_dd = bench_drawdown.min()

    sr = np.sqrt(252) * (df["strategy_return"].mean() / df["strategy_return"].std()) if df["strategy_return"].std() != 0 else 0
    bench_sr = np.sqrt(252) * (df["daily_return"].mean() / df["daily_return"].std()) if df["daily_return"].std() != 0 else 0

    metrics = {
        "累计收益率": [f"{total_ret:.2%}", f"{bench_total_ret:.2%}"],
        "年化收益率": [f"{annual_ret:.2%}", f"{bench_annual_ret:.2%}"],
        "最大回撤": [f"{max_dd:.2f}",f"{bench_max_dd:.2%}"],
        "夏普比率": [f"{sr:.2f}",f"{bench_sr:.2f}"]
    }
    df_metrics = pd.DataFrame(metrics , index=["策略", "买入并持有"]).T
    return df_metrics
if __name__ == "__main__":
    from strategy import calculate_signal
    df = pd.read_csv("data.csv", parse_dates=["date"])
    df = calculate_signal(df)
    print(compute_metrics(df))