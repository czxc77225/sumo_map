# -*- coding: utf-8 -*-
import pandas as pd
import matplotlib.pyplot as plt
import os
import glob
import argparse

# 小工具：讀一個 CSV，過濾掉尾端的「Total Runtime」類行
def load_one_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, comment="#", encoding="utf-8")
    df = df[pd.to_numeric(df["SimTime(s)"], errors="coerce").notna()]
    df["SimTime(s)"] = df["SimTime(s)"].astype(float)
    # 給這個檔案取個短名（圖例用）：取去掉資料夾與副檔名的檔名
    short = os.path.splitext(os.path.basename(path))[0]
    df.attrs["short_name"] = short
    return df

def main():
    parser = argparse.ArgumentParser(description="Compare multiple SUMO traffic log CSVs.")
    parser.add_argument("inputs", nargs="+",
                        help="CSV files or glob patterns (e.g. source_data/traffic_log_*.csv)")
    parser.add_argument("--outdir", default="plots_compare", help="output directory for figures")
    parser.add_argument("--no-save", action="store_true", help="do not save figures")
    parser.add_argument("--smooth", type=int, default=0,
                        help="rolling window size (points) for smoothing; 0 = no smoothing")
    args = parser.parse_args()

    # 展開萬用字元，組合所有檔案
    file_list = []
    for p in args.inputs:
        matched = glob.glob(p)
        if matched:
            file_list.extend(matched)
        else:
            # 也許是單一檔案
            if os.path.isfile(p):
                file_list.append(p)
    file_list = sorted(set(file_list))
    if not file_list:
        print("No input files found.")
        return

    print("Comparing files:")
    for f in file_list:
        print(" -", f)

    os.makedirs(args.outdir, exist_ok=True)

    # 讀檔
    datasets = [load_one_csv(p) for p in file_list]

    # 可選：平滑處理（簡單移動平均）
    if args.smooth and args.smooth > 1:
        for df in datasets:
            win = args.smooth
            for col in ["RunningCars", "AvgSpeed(m/s)", "Departed", "Arrived"]:
                if col in df:
                    df[col] = df[col].rolling(window=win, min_periods=1, center=True).mean()

    # --------- 圖 1：RunningCars vs Time ----------
    plt.figure(figsize=(11, 5))
    for df in datasets:
        label = df.attrs.get("short_name", "dataset")
        plt.plot(df["SimTime(s)"], df["RunningCars"], label=label, linewidth=2)
    plt.title("Running Cars vs Time")
    plt.xlabel("Simulation Time (s)")
    plt.ylabel("Number of Running Cars")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend()
    if not args.no_save:
        out = os.path.join(args.outdir, "compare_running_cars.png")
        plt.savefig(out, dpi=300, bbox_inches="tight")
        print("✅ Saved:", out)
    plt.show()

    # --------- 圖 2：Average Speed vs Time ----------
    plt.figure(figsize=(11, 5))
    for df in datasets:
        label = df.attrs.get("short_name", "dataset")
        plt.plot(df["SimTime(s)"], df["AvgSpeed(m/s)"], label=label, linewidth=2)
    plt.title("Average Speed vs Time")
    plt.xlabel("Simulation Time (s)")
    plt.ylabel("Average Speed (m/s)")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend()
    if not args.no_save:
        out = os.path.join(args.outdir, "compare_avg_speed.png")
        plt.savefig(out, dpi=300, bbox_inches="tight")
        print("✅ Saved:", out)
    plt.show()

    # --------- 圖 3：Departed / Arrived（各檔分開顯示） ----------
    plt.figure(figsize=(11, 5))
    for df in datasets:
        label = df.attrs.get("short_name", "dataset")
        if "Departed" in df:
            plt.plot(df["SimTime(s)"], df["Departed"], label=f"{label} - Departed", linestyle="-", linewidth=1.8)
        if "Arrived" in df:
            plt.plot(df["SimTime(s)"], df["Arrived"], label=f"{label} - Arrived", linestyle="--", linewidth=1.8)
    plt.title("Departed / Arrived vs Time")
    plt.xlabel("Simulation Time (s)")
    plt.ylabel("Number of Cars")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend(ncol=2)
    if not args.no_save:
        out = os.path.join(args.outdir, "compare_depart_arrive.png")
        plt.savefig(out, dpi=300, bbox_inches="tight")
        print("✅ Saved:", out)
    plt.show()

    # --------- （可選）把 Departed/Arrived 改成累積值 ----------
    # 如果想看累積曲線，解除註解以下區塊
    # plt.figure(figsize=(11, 5))
    # for df in datasets:
    #     label = df.attrs.get("short_name", "dataset")
    #     if "Departed" in df:
    #         plt.plot(df["SimTime(s)"], df["Departed"].cumsum(), label=f"{label} - Departed(cum)")
    #     if "Arrived" in df:
    #         plt.plot(df["SimTime(s)"], df["Arrived"].cumsum(), label=f"{label} - Arrived(cum)")
    # plt.title("Cumulative Departed / Arrived")
    # plt.xlabel("Simulation Time (s)")
    # plt.ylabel("Cumulative Count")
    # plt.grid(True, linestyle="--", alpha=0.5)
    # plt.legend(ncol=2)
    # if not args.no_save:
    #     out = os.path.join(args.outdir, "compare_depart_arrive_cum.png")
    #     plt.savefig(out, dpi=300, bbox_inches="tight")
    #     print("✅ Saved:", out)
    # plt.show()

if __name__ == "__main__":
    main()
