import xml.etree.ElementTree as ET
import random
import os

# === 檔案設定 ===
input_file = "lust_k200.add.xml"
output_file_combined = "lust_k200_combined.add.xml"

# === 視覺化與屬性設定 ===
fixed_color = "0,255,255"   # 若想隨機顏色改成 None
icon_scale  = 200.0         # 對 RSU 本身不會顯示，但可保留
layer_value = "10"
poi_width   = "10"
poi_height  = "10"

# --- XML 縮排工具：優先用 ET.indent，否則 fallback ---
def indent_xml(tree_or_elem, space="  "):
    try:
        ET.indent(tree_or_elem, space=space)  # Python 3.9+
    except AttributeError:
        def _indent(elem, level=0):
            i = "\n" + level * space
            if len(elem):
                if not elem.text or not elem.text.strip():
                    elem.text = i + space
                for e in elem:
                    _indent(e, level + 1)
                if not e.tail or not e.tail.strip():
                    e.tail = i
            if level and (not elem.tail or not elem.tail.strip()):
                elem.tail = i
        if isinstance(tree_or_elem, ET.ElementTree):
            _indent(tree_or_elem.getroot())
        else:
            _indent(tree_or_elem)

def write_pretty_xml(tree, out_path):
    indent_xml(tree, space="  ")
    tree.write(out_path, encoding="UTF-8", xml_declaration=True, short_empty_elements=False)
    # 確保檔尾有換行
    with open(out_path, "rb+") as f:
        f.seek(0, os.SEEK_END)
        if f.tell() == 0:
            return
        f.seek(-1, os.SEEK_END)
        if f.read(1) != b"\n":
            f.write(b"\n")

# === 讀取舊檔（root 是 <additional>，會保留其屬性與 namespace） ===
tree = ET.parse(input_file)
root = tree.getroot()

rsu_count = 0
poi_count = 0

for rsu in root.findall("roadsideUnit"):
    # 顏色
    if fixed_color:
        color = fixed_color
    else:
        r = random.randint(100, 255)
        g = random.randint(100, 255)
        b = random.randint(100, 255)
        color = f"{r},{g},{b}"

    # === RSU（邏輯用）可選設定：不會被 GUI 畫出，但保留也無妨 ===
    rsu.set("color", color)
    rsu.set("iconScale", str(icon_scale))
    rsu.set("layer", layer_value)

    # === 加入 POI（視覺化用）到 *同一個* <additional> ===
    edge  = rsu.get("edge")
    pos   = rsu.get("pos")
    rsu_id = rsu.get("id")

    poi = ET.SubElement(root, "poi")
    poi.set("id", f"{rsu_id}_vis")         # 避免不同類型物件的 id 潛在衝突
    poi.set("type", "RSU")
    poi.set("lane", f"{edge}_0")           # 繪在該 edge 的第 0 車道
    poi.set("pos", pos)
    poi.set("color", color)
    poi.set("layer", layer_value)
    poi.set("width", poi_width)
    poi.set("height", poi_height)

    rsu_count += 1
    poi_count += 1

# === 寫出合併檔（同時包含 RSU + POI） ===
write_pretty_xml(tree, output_file_combined)

print(f"✅ RSU 數量：{rsu_count}")
print(f"🎯 產生對應 POI 數量：{poi_count}")
print(f"📁 已輸出：{output_file_combined}")
print("👉 在 .sumocfg 的 <additional-files> 只要載入這個合併檔即可。")
