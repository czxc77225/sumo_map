import xml.etree.ElementTree as ET
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import datetime

# 讀取 XML
tree = ET.parse("traffic_count_202510120035.xml")
root = tree.getroot()

times = [int(r.get("time")) for r in root.findall("record")]
counts = [int(r.get("count")) for r in root.findall("record")]

# 將秒數轉換成時間字串（HH:MM）
def seconds_to_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    return f"{h:02d}:{m:02d}"

# 設定 X 軸的刻度（例如每 2 小時顯示一次）
tick_interval = 7200  # 7200 秒 = 2 小時
tick_positions = list(range(0, max(times) + 1, tick_interval))
tick_labels = [seconds_to_time(t) for t in tick_positions]

# 繪圖
plt.figure(figsize=(10, 5))
plt.plot(times, counts, marker='o', markersize=2, linewidth=1.5, color='tab:blue')
plt.title("Vehicle Count over Time (LuST Scenario)")
plt.xlabel("Simulation Time (HH:MM)")
plt.ylabel("Number of Vehicles")
plt.grid(True)

# 套用時間刻度
plt.xticks(tick_positions, tick_labels, rotation=45)
plt.tight_layout()
plt.show()
