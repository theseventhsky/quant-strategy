import streamlit as st
import pandas as pd
import numpy as np
import akshare as ak
import os
import time
import hashlib
from strategy import calculate_signal
from backtest import compute_metrics
from plots import plot_price_and_signals, plot_nav_comparison

# ========== 页面配置 ==========
st.set_page_config(page_title="智投合规通", layout="wide")
st.title("智投合规通 —— 双均线策略回测系统")

# ========== 合规警示（醒目） ==========
st.warning("⚠️ 本系统仅用于学术研究与技术演示，历史回测结果不代表未来表现，不构成任何投资建议。")

# ========== 辅助函数 ==========
def get_cache_path(code, start, end, itype):
    """为每个数据请求生成唯一的缓存文件名"""
    key = f"{itype}_{code}_{start}_{end}"
    fname = hashlib.md5(key.encode()).hexdigest() + ".csv"
    cache_dir = "cache"
    os.makedirs(cache_dir, exist_ok=True)
    return os.path.join(cache_dir, fname)

def fetch_with_retry(func, max_retries=3):
    """指数退避重试机制，最多重试 max_retries 次"""
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            if attempt == max_retries - 1:
                raise  # 最后一次仍失败，抛出异常
            wait = 2 ** attempt  # 2, 4, 8 秒
            time.sleep(wait)

# ========== 侧边栏输入参数 ==========
# ========== 强制前置风险确认 ==========
st.sidebar.markdown("### ⚠️ 风险确认")
agree = st.sidebar.checkbox(
    "我已阅读并理解：本工具仅为学术研究演示，历史回测结果不代表未来表现，不构成任何投资建议。"
)

if not agree:
    st.warning("请先勾选左侧【风险确认】复选框，才能使用本系统。")
    st.stop()  # 阻止页面后续所有代码执行

st.sidebar.header("回测参数")

# 标的类型选择
instrument_type = st.sidebar.selectbox(
    "标的类型",
    ["A股股票", "ETF", "指数"]
)

# 根据类型给出默认代码
default_code = {
    "A股股票": "000001",   # 平安银行
    "ETF": "159919",       # 沪深300ETF
    "指数": "000300"       # 沪深300指数
}
code = st.sidebar.text_input("代码", value=default_code[instrument_type])

# 日期区间
start = st.sidebar.date_input("起始日期", pd.to_datetime("2020-01-01"))
end = st.sidebar.date_input("结束日期", pd.to_datetime("2025-12-31"))

# 本地文件上传（可选）
uploaded_file = st.sidebar.file_uploader(
    "或上传本地CSV文件（需包含 date 和 close 列）",
    type="csv"
)

# 本地示例数据选择
local_samples = {
    "平安银行(000001)": "sample_data/000001.csv",
    "沪深300ETF (159919)": "sample_data/159919.csv",
    "上证50ETF (510050)": "sample_data/510050.csv",
    "贵州茅台 (600519)": "sample_data/600519.csv",
}
sample_choice = st.sidebar.selectbox(
    "或选择本地示例数据",
    ["无"] + list(local_samples.keys())
)

# 强制刷新缓存
force_refresh = st.sidebar.checkbox("强制刷新数据（忽略缓存）")

# ========== 主逻辑 ==========
if st.sidebar.button("开始回测"):
    with st.spinner("数据获取与策略回测中，请稍候..."):

        # ---------- 1. 获取数据 ----------
        df = None
        start_str = start.strftime("%Y%m%d")
        end_str = end.strftime("%Y%m%d")

        # 1.1 优先使用上传的文件
        if uploaded_file is not None:
            df = pd.read_csv(uploaded_file)
            if 'date' not in df.columns or 'close' not in df.columns:
                st.error("上传的CSV文件必须包含 'date' 和 'close' 两列。")
                st.stop()
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date').reset_index(drop=True)
            st.info("已加载您上传的本地数据。")

        # 1.2 其次使用本地示例数据
        elif sample_choice != "无":
            sample_path = local_samples[sample_choice]
            if os.path.exists(sample_path):
                df = pd.read_csv(sample_path, parse_dates=["date"])
                st.info(f"正在使用本地示例数据：{sample_choice}")
            else:
                st.error(f"示例数据文件 {sample_path} 不存在，请检查 sample_data 文件夹。")
                st.stop()

        # 1.3 尝试从缓存加载（且不强制刷新时）
        if df is None and not force_refresh:
            cache_path = get_cache_path(code, start_str, end_str, instrument_type)
            if os.path.exists(cache_path):
                df = pd.read_csv(cache_path, parse_dates=["date"])
                st.info("已从缓存加载数据。")

        # 1.4 在线获取（带重试机制）
        if df is None:
            try:
                if instrument_type == "ETF":
                    df = fetch_with_retry(lambda: ak.fund_etf_hist_em(
                        symbol=code,
                        period="daily",
                        start_date=start_str,
                        end_date=end_str
                    ))
                    df = df.rename(columns={"日期": "date", "收盘": "close"})
                elif instrument_type == "指数":
                    df = fetch_with_retry(lambda: ak.index_zh_a_hist(
                        symbol=code,
                        period="daily",
                        start_date=start_str,
                        end_date=end_str
                    ))
                    df = df.rename(columns={"日期": "date", "收盘": "close"})
                else:  # A股股票
                    df = fetch_with_retry(lambda: ak.stock_zh_a_hist(
                        symbol=code,
                        period="daily",
                        start_date=start_str,
                        end_date=end_str,
                        adjust="qfq"  # 前复权
                    ))
                    df = df.rename(columns={"日期": "date", "收盘": "close"})

                df["date"] = pd.to_datetime(df["date"])
                df = df.sort_values("date").reset_index(drop=True)
                st.success("在线数据获取成功。")

                # 自动保存到缓存
                cache_path = get_cache_path(code, start_str, end_str, instrument_type)
                df.to_csv(cache_path, index=False)

            except Exception as e:
                st.error(f"数据获取失败：{e}")
                st.info("建议尝试：更换标的代码、调整日期区间，或使用本地示例数据。")
                st.stop()

        # 1.5 按用户选择的日期范围筛选
        df = df[(df["date"] >= pd.Timestamp(start)) & (df["date"] <= pd.Timestamp(end))]
        if df.empty:
            st.error("所选日期范围内没有数据，请调整起止日期。")
            st.stop()

        # ---------- 2. 策略回测 ----------
        df = calculate_signal(df)
        metrics_df = compute_metrics(df)

        # ---------- 3. 可视化与指标 ----------
        st.subheader("价格走势与交易信号")
        fig1 = plot_price_and_signals(df)
        st.plotly_chart(fig1, use_container_width=True)

        st.subheader("净值曲线对比")
        fig2 = plot_nav_comparison(df)
        st.plotly_chart(fig2, use_container_width=True)

        st.subheader("绩效指标")
        st.dataframe(metrics_df)

        # 数据来源说明
        st.caption("数据来源：东方财富等公开接口（通过 akshare），行情可能有延迟，仅供学习研究。")

# ========== 底部说明 ==========
st.sidebar.markdown("""
---
**常用代码参考：**
- 股票：000001(平安银行)、600519(贵州茅台)  
- ETF：159919(沪深300ETF)、510050(上证50ETF)  
- 指数：000300(沪深300)、399006(创业板指)  

**提示：** 若在线数据获取失败，可上传本地CSV或选用示例数据。
""")