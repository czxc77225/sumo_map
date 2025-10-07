#!/usr/bin/env python3
import argparse
import sumolib
from shapely.geometry import LineString
from scipy.spatial import KDTree
import xml.etree.ElementTree as ET
import xml.dom.minidom as minidom
import os


# -----------------------------
# 參數解析
# -----------------------------
def parse_args():
    parser = argparse.ArgumentParser(description="RSU Planner for LuST or SUMO networks")
    parser.add_argument('--path', type=str, required=True,
                        help="Path to SUMO net file, or directory containing it")
    parser.add_argument('--netfile', type=str, default="lust.net.xml",
                        help="Name of SUMO net file (if --path is a directory)")
    parser.add_argument('--r', type=float, default=200.0,
                        help="RSU coverage radius in meters (default: 200)")
    parser.add_argument('--k', type=int, default=10,
                        help="Number of RSUs to deploy (default: 10)")
    parser.add_argument('--sample_dist', type=float, default=100.0,
                        help="Distance (m) between candidate points on each edge (default: 100)")
    parser.add_argument('--out', type=str, default="rsu.add.xml",
                        help="Output RSU additional file (default: rsu.add.xml)")
    return parser.parse_args()


# -----------------------------
# SUMO 網路讀取
# -----------------------------
def read_network(net_path):
    print(f"Reading SUMO network from: {net_path}")
    net = sumolib.net.readNet(net_path)
    try:
        # 取得地圖邊界
        xmin, ymin, xmax, ymax = net.getBBox()  # 有些版本是 getBoundary()
    except:
        xmin, ymin, xmax, ymax = net.getBoundary()
    W = xmax - xmin
    H = ymax - ymin
    area_km2 = (W * H) / 1e6
    print(f"Map extent: {W:.0f} m × {H:.0f} m  (≈ {area_km2:.1f} km²)")
    return net


# -----------------------------
# 產生候選佈點（edge 上每隔 sample_dist）
# -----------------------------
def candidate_points_from_edges(net, sample_dist=100.0):
    candidates = []
    for edge in net.getEdges():
        shape = edge.getShape()
        geom = LineString(shape)
        length = geom.length
        if length <= 0:
            continue

        if length < sample_dist:
            pos = length / 2
            pt = geom.interpolate(pos)
            candidates.append((edge, pos, (pt.x, pt.y)))
        else:
            num = int(length // sample_dist)
            for i in range(1, num + 1):
                pos = i * sample_dist
                if pos >= length:
                    pos = length / 2
                pt = geom.interpolate(pos)
                candidates.append((edge, pos, (pt.x, pt.y)))
    print(f"Generated {len(candidates)} candidate points.")
    return candidates


# -----------------------------
# 快速貪婪選點 (KDTree 加速)
# -----------------------------
def greedy_rsu_selection_fast(candidates, r, k):
    points = [(x, y) for (_, _, (x, y)) in candidates]
    tree = KDTree(points)
    selected = []
    covered = set()

    print(f"Selecting {k} RSUs with radius {r}m ...")
    for step in range(k):
        best_i, best_gain, best_cover = None, 0, None
        for i, pt in enumerate(points):
            if i in covered:
                continue
            neighbors = tree.query_ball_point(pt, r)
            gain_set = [j for j in neighbors if j not in covered]
            gain = len(gain_set)
            if gain > best_gain:
                best_gain, best_i, best_cover = gain, i, gain_set
        if best_i is None:
            print(f"  [!] No more useful RSU after {step} iterations.")
            break
        selected.append((best_i, candidates[best_i]))
        covered.update(best_cover)
        print(f"  [+] RSU {step+1}: covers {best_gain} new candidates")
    print(f"Finished selecting {len(selected)} RSUs.")
    return selected


# -----------------------------
# 輸出 XML （漂亮縮排）
# -----------------------------
def write_rsu_add_xml(selected, outfile, r):
    print(f"Writing RSU configuration to: {outfile}")
    root = ET.Element("additional", {
        "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
        "xsi:noNamespaceSchemaLocation": "http://sumo.dlr.de/xsd/additional_file.xsd"
    })
    for idx, (edge, pos, (x, y)) in selected:
        eid = edge.getID()
        pos_str = f"{pos:.3f}"
        ET.SubElement(root, "roadsideUnit", {
            "id": f"RSU_{idx}",
            "edge": eid,
            "pos": pos_str,
            "range": str(r)
        })

    # 美化輸出 XML
    rough = ET.tostring(root, encoding="utf-8")
    reparsed = minidom.parseString(rough)
    pretty = reparsed.toprettyxml(indent="  ")

    with open(outfile, "w", encoding="utf-8") as f:
        f.write(pretty)
    print(f"✅ RSU XML written successfully: {outfile}")


# -----------------------------
# 主流程
# -----------------------------
def main():
    args = parse_args()
    net_path = args.path
    if os.path.isdir(net_path):
        net_path = os.path.join(net_path, args.netfile)
    if not os.path.exists(net_path):
        print(f"[ERROR] Network file not found: {net_path}")
        return

    net = read_network(net_path)
    candidates = candidate_points_from_edges(net, sample_dist=args.sample_dist)
    selected = greedy_rsu_selection_fast(candidates, args.r, args.k)
    write_rsu_add_xml(selected, args.out, args.r)


if __name__ == "__main__":
    main()
