# ============================================================
# record_vehicle_count_fast.py
# 功能：記錄每秒車輛總數，並將結果寫入 XML 檔 traffic_count.xml
# 修正版：使用 traci.vehicle.getIDCount()，避免負數錯誤
# ============================================================

import traci

# 1️⃣ 啟動 SUMO（建議使用非 GUI 模式，速度快 5~10 倍）
#    如果要看畫面，可改成 "sumo-gui"
traci.start(["sumo", "-c", "due.actuated.sumocfg"])

# 2️⃣ 初始化輸出 XML 檔案（先寫入開頭）
output_file = "traffic_count.xml"
with open(output_file, "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="utf-8"?>\n<traffic_data>\n')

# 3️⃣ 模擬主迴圈
step = 0
while traci.simulation.getMinExpectedNumber() > 0:
    traci.simulationStep()  # 前進 1 秒
    time_now = traci.simulation.getTime()

    # 🚗 使用 getIDCount() 取得目前網路中車輛總數（不會出現負值）
    total_vehicles = traci.vehicle.getIDCount()

    # 直接 append 到檔案，不保留在記憶體中
    with open(output_file, "a", encoding="utf-8") as f:
        f.write(f'    <record time="{int(time_now)}" count="{total_vehicles}"/>\n')

    # 每 10 秒印一次狀態（避免 print I/O 太頻繁）
    if step % 3600 == 0:
        print(f"[{int(time_now)}s] Vehicles: {total_vehicles}")
    step += 1

# 4️⃣ 模擬結束
traci.close()

# 5️⃣ 關閉 XML 檔尾
with open(output_file, "a", encoding="utf-8") as f:
    f.write("</traffic_data>\n")

print("✅ 模擬完成，已輸出 traffic_count.xml")
