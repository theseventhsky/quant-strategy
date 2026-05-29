import plotly.graph_objects as go
def plot_price_and_signals(df):
    """价格、均线及买卖信号图"""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["date"], y=df["close"], mode="lines",
                             name="收盘价", line=dict(color="black")))
    fig.add_trace(go.Scatter(x=df["date"], y=df["ma5"], mode="lines",
                             name="MA5", line=dict(color="blue")))
    fig.add_trace(go.Scatter(x=df["date"], y=df["ma20"], mode="lines",
                             name="MA20", line=dict(color="orange")))

    buy = df[df["signal"] == 1]
    fig.add_trace(go.Scatter(x=buy["date"], y=buy["close"], mode="markers",
                             marker=dict(symbol="triangle-up", color="red", size=10),
                             name="买入信号"))
    sell = df[df["signal"] == -1]
    fig.add_trace(go.Scatter(x=sell["date"], y=sell["close"], mode="markers",
                             marker=dict(symbol="triangle-down", color="green", size=10),
                             name="卖出信号"))

    fig.update_layout(title="价格走势与双均线交易信号",
                      xaxis_title="日期", yaxis_title="价格",
                      template="plotly_white", hovermode="x unified")
    return fig

def plot_nav_comparison(df):
    """策略净值 vs 基准净值"""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["date"], y=df["strategy_nav"], mode="lines",
                             name="策略净值"))
    fig.add_trace(go.Scatter(x=df["date"], y=df["benchmark_nav"], mode="lines",
                             name="买入并持有净值", line=dict(dash="dash")))
    fig.update_layout(title="净值曲线对比",
                      xaxis_title="日期", yaxis_title="净值",
                      template="plotly_white", hovermode="x unified")
    return fig