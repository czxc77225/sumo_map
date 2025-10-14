"""
RSU Vehicle Simulation (LuST Scenario)
--------------------------------------

Simulates a basic RSU-based video streaming service using SUMO via TraCI.

- RSUs have limited capacity (B_AIR) and coverage (RSU_RANGE).
- Vehicles randomly request 2D or 360° video at fixed bitrate.
- Each RSU fairly shares capacity among connected vehicles.
- Vehicle color in SUMO-GUI indicates satisfaction (red→yellow→green).
- RSU range circles and RSU→vehicle links are drawn for visualization.
- Every 10 seconds, the simulation logs:
    1) System summary to CSV (rsu_sim_stats_<ts>.csv)
    2) Per-RSU wide-format state to CSV (rsu_state_<ts>.csv)
"""

import math
import random
import os
import csv
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import traci  # type: ignore
import datetime

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

RSU_RANGE: float = 200.0         # RSU coverage radius (m)
B_AIR: float = 300.0             # RSU air interface capacity (Mbps)
MAX_RATE_PER_CAR: float = 20.0   # Max Mbps per car
MAX_BUFFER_SEC: float = 30.0     # Max buffer seconds
MAX_TIME: float = 86400.0        # Simulation stop (s)
SIM_CONFIG: str = "dua.actuated.sumocfg"
USE_GUI: bool = False            # Use SUMO-GUI for visualization

# Paths & timestamps
os.makedirs("source_data", exist_ok=True)
RUN_TS = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
OUTPUT_CSV = f"source_data/rsu_sim_stats_{RUN_TS}.csv"
RSU_STATE_CSV = f"source_data/rsu_state_{RUN_TS}.csv"

# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class VehicleDemand:
    vid: str
    bitrate_mbps: float
    buffer_sec: float = 0.0
    stall_count: int = 0
    rsu_id: Optional[str] = None
    service_type: str = ""

@dataclass
class RSU:
    rsu_id: str
    pos: Tuple[float, float]
    range_sq: float = RSU_RANGE ** 2
    capacity_mbps: float = B_AIR
    connected: List[str] = field(default_factory=list)

# ---------------------------------------------------------------------------
# GUI Overlay (visualization)
# ---------------------------------------------------------------------------

def _circle_points(center, radius, segments=48):
    cx, cy = center
    return [(cx + radius * math.cos(2 * math.pi * i / segments),
             cy + radius * math.sin(2 * math.pi * i / segments))
            for i in range(segments)]

def draw_rsu_ranges(rsus, layer=50, color=(0, 150, 255, 80)):
    """Draw/refresh translucent circles for each RSU range."""
    for rsu in rsus:
        pid = f"rsuRange:{rsu.rsu_id}"
        shape = _circle_points(rsu.pos, math.sqrt(rsu.range_sq), segments=48)
        if pid in traci.polygon.getIDList():
            traci.polygon.setShape(pid, shape)
            traci.polygon.setColor(pid, color)
            traci.polygon.setLayer(pid, layer)
        else:
            traci.polygon.add(pid, shape, color, True, layer)

_prev_links = set()

def clear_rsu_links():
    global _prev_links
    for lid in list(_prev_links):
        try:
            traci.polygon.remove(lid)
        except traci.TraCIException:
            pass
    _prev_links.clear()

def draw_rsu_links(vehicles, rsus, layer=60, color=(0, 120, 255, 180)):
    """Draw lines between vehicles and their associated RSU."""
    rsu_map = {r.rsu_id: r for r in rsus}
    clear_rsu_links()
    global _prev_links
    for vid, v in vehicles.items():
        if not v.rsu_id or v.rsu_id not in rsu_map:
            continue
        try:
            vx, vy = traci.vehicle.getPosition(vid)
        except traci.TraCIException:
            continue
        rsu = rsu_map[v.rsu_id]
        lid = f"link:{v.rsu_id}:{vid}"
        shape = [(vx, vy), rsu.pos]
        traci.polygon.add(lid, shape, color, False, layer)
        _prev_links.add(lid)

def set_vehicle_color_by_satisfaction(vehicles, alloc_mbps):
    """Color vehicles red→yellow→green by satisfaction ratio."""
    for vid, v in vehicles.items():
        demand = max(v.bitrate_mbps, 1e-6)
        got = max(alloc_mbps.get(vid, 0.0), 0.0)
        s = got / demand
        s = 0.0 if s < 0.0 else (1.0 if s > 1.0 else s)
        if s <= 0.5:
            t = s / 0.5
            r = 255
            g = int(255 * t)
            b = 0
        else:
            t = (s - 0.5) / 0.5
            t = 1.0 if t > 1.0 else t
            r = int(255 * (1 - t))
            g = 255
            b = 0
        try:
            traci.vehicle.setColor(vid, (r, g, b, 255))
        except traci.TraCIException:
            pass

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def init_rsus() -> List[RSU]:
    rsu_list: List[RSU] = []
    for pid in traci.poi.getIDList():
        if traci.poi.getType(pid).upper() == "RSU":
            x, y = traci.poi.getPosition(pid)
            rsu_list.append(RSU(rsu_id=pid, pos=(x, y)))
    print(f"✅ Initialised {len(rsu_list)} RSU(s)")
    return rsu_list

def assign_nearest_rsu(vid: str, pos: Tuple[float, float], rsus: List[RSU]) -> Optional[str]:
    nearest_id, min_dist_sq = None, float("inf")
    for rsu in rsus:
        dx, dy = pos[0] - rsu.pos[0], pos[1] - rsu.pos[1]
        dist_sq = dx * dx + dy * dy
        if dist_sq <= rsu.range_sq and dist_sq < min_dist_sq:
            nearest_id, min_dist_sq = rsu.rsu_id, dist_sq
    return nearest_id

def allocate_fair_share(rsu: RSU) -> Dict[str, float]:
    allocation: Dict[str, float] = {}
    n = len(rsu.connected)
    if n == 0:
        return allocation
    fair = rsu.capacity_mbps / n
    for vid in rsu.connected:
        allocation[vid] = min(fair, MAX_RATE_PER_CAR)
    return allocation

# ---------------------------------------------------------------------------
# Main Simulation
# ---------------------------------------------------------------------------

def simulate() -> None:
    sumo_bin = "sumo-gui" if USE_GUI else "sumo"
    traci.start([sumo_bin, "-c", SIM_CONFIG])

    rsus = init_rsus()
    if USE_GUI and rsus:
        draw_rsu_ranges(rsus)

    vehicles: Dict[str, VehicleDemand] = {}
    print(f"🚗 Simulation started (limit {MAX_TIME}s)…")

    # 初始化：系統摘要 CSV
    with open(OUTPUT_CSV, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["SimTime(s)", "Cars", "AvgBuf(s)", "ActiveRSUs", "AvgLoad"])

    # 初始化：RSU 狀態 CSV（橫向展開表頭）
    rsu_headers = ["SimTime(s)"]
    for r in rsus:
        rid = r.rsu_id
        rsu_headers += [f"{rid}Cars", f"{rid}Used(Mbps)", f"{rid}Residual(Mbps)"]
    with open(RSU_STATE_CSV, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(rsu_headers)

    while traci.simulation.getMinExpectedNumber() > 0:
        traci.simulationStep()
        t = traci.simulation.getTime()
        if t >= MAX_TIME:
            print(f"⏹ Time limit reached at {t}s.")
            break

        # Departed vehicles
        for vid in traci.simulation.getDepartedIDList():
            typ = random.choice(["2D", "360"])
            br = random.uniform(8, 12) if typ == "2D" else random.uniform(60, 100)
            vehicles[vid] = VehicleDemand(vid, br, service_type=typ)

        # Arrived vehicles
        for vid in traci.simulation.getArrivedIDList():
            vehicles.pop(vid, None)

        # RSU association
        for rsu in rsus:
            rsu.connected.clear()
        for vid in list(vehicles.keys()):
            try:
                pos = traci.vehicle.getPosition(vid)
            except traci.TraCIException:
                continue
            rid = assign_nearest_rsu(vid, pos, rsus)
            vehicles[vid].rsu_id = rid
            if rid:
                for r in rsus:
                    if r.rsu_id == rid:
                        r.connected.append(vid)
                        break

        # Bandwidth allocation
        rate = {vid: 0.0 for vid in vehicles}
        for r in rsus:
            alloc = allocate_fair_share(r)
            for vid, mbps in alloc.items():
                rate[vid] = mbps

        # GUI overlay
        if USE_GUI:
            set_vehicle_color_by_satisfaction(vehicles, rate)
            draw_rsu_links(vehicles, rsus)

        # Buffer update
        for v in vehicles.values():
            rcv = rate.get(v.vid, 0.0)
            delta = (rcv - v.bitrate_mbps) / max(v.bitrate_mbps, 1e-6)
            v.buffer_sec += delta
            if v.buffer_sec < 0:
                v.buffer_sec, v.stall_count = 0.0, v.stall_count + 1
            elif v.buffer_sec > MAX_BUFFER_SEC:
                v.buffer_sec = MAX_BUFFER_SEC

        # Stats every 10s
        if int(t) % 10 == 0:
            ncar = len(vehicles)
            avg_buf = sum(v.buffer_sec for v in vehicles.values()) / ncar if ncar else 0
            active_rsu = sum(1 for r in rsus if r.connected)
            avg_load = (sum(len(r.connected) for r in rsus) / active_rsu) if active_rsu else 0
            print(f"[{int(t):6d}s] Cars={ncar:5d} AvgBuf={avg_buf:5.2f}s "
                  f"ActiveRSUs={active_rsu:3d} AvgLoad={avg_load:4.1f}")

            # 寫入：系統摘要 CSV
            with open(OUTPUT_CSV, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([int(t), ncar, round(avg_buf, 2), active_rsu, round(avg_load, 1)])

            # 寫入：RSU 狀態（單列，含所有 RSU）
            row = [int(t)]
            for r in rsus:
                ncar_rsu = len(r.connected)
                used_bw = sum(rate[vid] for vid in r.connected)
                residual_bw = r.capacity_mbps - used_bw
                row += [ncar_rsu, round(used_bw, 2), round(residual_bw, 2)]
            with open(RSU_STATE_CSV, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(row)

    traci.close()
    print(f"✅ Simulation finished;\n"
          f"   - summary saved to {OUTPUT_CSV}\n"
          f"   - RSU state saved to {RSU_STATE_CSV}")

# ---------------------------------------------------------------------------

if __name__ == "__main__":
    simulate()
