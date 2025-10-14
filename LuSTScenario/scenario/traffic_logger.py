# -*- coding: utf-8 -*-
import traci
import csv
import time
import os
import datetime

# ====== 基本設定 ======
# 自動建立輸出資料夾
os.makedirs("source_data", exist_ok=True)

# SUMO 設定檔
SUMOCFG = "due.static.sumocfg"

# 動態輸出檔名（包含模式與時間戳記）
mode_name = "dua.static"
timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
OUTPUT_CSV = f"source_data/traffic_log_{mode_name}_{timestamp}.csv"

# 每幾秒記錄一次 (建議 3600s = 一小時；目前設為 60s 方便測試)
LOG_INTERVAL = 60
# =====================

def main():
    print(f"Starting SUMO simulation ({mode_name}) ...")
    start_time = time.time()  # 記錄開始時間

    # 啟動 SUMO
    traci.start(["sumo", "-c", SUMOCFG])

    # 初始化 CSV 檔案與欄位名稱
    with open(OUTPUT_CSV, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["SimTime(s)", "RunningCars", "Departed", "Arrived", "AvgSpeed(m/s)"])

    step = 0
    last_logged = 0

    # 模擬主迴圈
    while traci.simulation.getMinExpectedNumber() > 0:
        traci.simulationStep()
        step += 1

        # 每 LOG_INTERVAL 秒記錄一次
        if step - last_logged >= LOG_INTERVAL:
            veh_ids = traci.vehicle.getIDList()
            running = len(veh_ids)
            departed = traci.simulation.getDepartedNumber()
            arrived = traci.simulation.getArrivedNumber()

            # 計算平均車速
            avg_speed = 0.0
            if running > 0:
                speeds = [traci.vehicle.getSpeed(v) for v in veh_ids]
                avg_speed = sum(speeds) / running

            # 寫入 CSV
            with open(OUTPUT_CSV, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([step, running, departed, arrived, round(avg_speed, 2)])

            print(f"[{step:6d}s] Cars={running:5d} | AvgSpeed={avg_speed:6.2f} m/s")
            last_logged = step

    traci.close()

    # 計算模擬總時間
    end_time = time.time()
    elapsed = end_time - start_time
    print("\nSimulation finished.")
    print(f"Total simulation time: {elapsed:.2f} seconds ({elapsed/60:.2f} minutes)\n")

    # 在 CSV 最後一行寫入模擬總耗時
    with open(OUTPUT_CSV, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([])
        writer.writerow(["Total Runtime (s)", round(elapsed, 2)])
        writer.writerow(["Total Runtime (min)", round(elapsed/60, 2)])

    print(f"Results saved to {OUTPUT_CSV}")

if __name__ == "__main__":
    main()
