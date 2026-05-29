import akshare as ak
import pandas as pd
df = ak.fund_etf_hist_em(symbol="159919", period="daily", start_date="20200101", end_date="20251231")
df = df.rename(columns={"日期":"date", "收盘":"close"})
df["date"] = pd.to_datetime(df["date"])
df = df.sort_values("date").reset_index(drop=True)
df.to_csv("data.csv", index=False)
print(f"数据已保存至data.csv，共{len(df)}行")