"""
plot_rsu_stats.py
-----------------
Visualize RSU simulation statistics saved in rsu_sim_stats.csv (or any timestamped version).

This script plots:
1. Number of active vehicles (Cars)
2. Average buffer time (AvgBuf)
3. Average RSU load (AvgLoad)
"""

import os
import pandas as pd
import matplotlib.pyplot as plt

# ====== 基本設定 ======
# 可以直接修改這裡輸入檔案名稱，例如：
CSV_PATH = "source_data/rsu_sim_stats_2025-10-13_23-43-17.csv"

# 自動產生輸出檔名：在原始名稱後加上 "_output.png"
base, ext = os.path.splitext(CSV_PATH)
OUTPUT_PNG = f"{base}_plot.png"

SAVE_FIG = True  # 是否儲存圖片（True=存成PNG）

# ====== 檢查檔案 ======
if not os.path.exists(CSV_PATH):
    raise FileNotFoundError(f"❌ 找不到 {CSV_PATH}，請先執行模擬產生 CSV。")

# ====== 讀取資料 ======
df = pd.read_csv(CSV_PATH)

if df.empty:
    raise ValueError("❌ CSV 檔是空的，請確認模擬是否正確執行。")

print(f"✅ Loaded {len(df)} records from {CSV_PATH}")

# ====== 畫圖 ======
plt.figure(figsize=(10, 6))
plt.title("RSU Simulation Statistics Over Time", fontsize=14, fontweight="bold")

# 左軸：車輛數
ax1 = plt.gca()
ax1.plot(df["SimTime(s)"], df["Cars"], color="tab:blue", label="Active Cars", linewidth=2)
ax1.set_xlabel("Simulation Time (s)", fontsize=12)
ax1.set_ylabel("Number of Cars", color="tab:blue", fontsize=12)
ax1.tick_params(axis="y", labelcolor="tab:blue")

# 第二軸：平均緩衝時間
ax2 = ax1.twinx()
ax2.plot(df["SimTime(s)"], df["AvgBuf(s)"], color="tab:green", label="Average Buffer (s)", linewidth=2, linestyle="--")
ax2.set_ylabel("Average Buffer (s)", color="tab:green", fontsize=12)
ax2.tick_params(axis="y", labelcolor="tab:green")

# 第三軸：平均 RSU 負載
ax3 = ax1.twinx()
ax3.spines["right"].set_position(("outward", 60))
ax3.plot(df["SimTime(s)"], df["AvgLoad"], color="tab:red", label="Average RSU Load", linewidth=2, linestyle=":")
ax3.set_ylabel("Avg RSU Load (vehicles/RSU)", color="tab:red", fontsize=12)
ax3.tick_params(axis="y", labelcolor="tab:red")

# 網格與版面
ax1.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()

# ====== 圖例合併 ======
lines, labels = [], []
for ax in [ax1, ax2, ax3]:
    line, label = ax.get_legend_handles_labels()
    lines += line
    labels += label
ax1.legend(lines, labels, loc="upper left", fontsize=10)

# ====== 顯示或儲存 ======
if SAVE_FIG:
    os.makedirs(os.path.dirname(OUTPUT_PNG), exist_ok=True)
    plt.savefig(OUTPUT_PNG, dpi=300)
    print(f"📊 圖表已儲存至 {OUTPUT_PNG}")
else:
    plt.show()
