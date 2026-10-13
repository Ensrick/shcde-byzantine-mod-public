"""Read-only native Stockpile layout regression for the temporary Hide count."""

import argparse
import re
import xml.etree.ElementTree as ET
from pathlib import Path


def bounds(x, y, width, height):
    return x, y, x + width, y + height


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plugin", type=Path, required=True)
    parser.add_argument("--xaml", type=Path, required=True)
    args = parser.parse_args()
    source = args.plugin.read_text(encoding="utf-8")
    block = re.search(r"count = new TextBlock\s*\{(.*?)\};", source, re.S)
    if block is None:
        raise SystemExit("FAIL: Rawhide count construction not found")
    content = block.group(1)
    fields = {name: int(re.search(rf"\b{name}\s*=\s*(\d+)", content).group(1))
              for name in ("Width", "Height")}
    margin = re.search(r"Margin\s*=\s*new Thickness\((\d+),\s*0,\s*0,\s*(\d+)\)", content)
    if margin is None:
        raise SystemExit("FAIL: Rawhide count margin changed")
    left, bottom = map(int, margin.groups())
    tree = ET.parse(args.xaml)
    panel = next((e for e in tree.iter() if e.attrib.get("Name") == "StockpilePanel"), None)
    if panel is None or int(panel.attrib.get("Height", "0")) != 170:
        raise SystemExit("FAIL: native Stockpile panel changed")
    columns = [e.attrib.get("Width") for e in panel.iter() if e.tag.endswith("ColumnDefinition")]
    if columns != ["51*", "749*"]:
        raise SystemExit(f"FAIL: native Stockpile columns changed: {columns}")
    flour = next((e for e in panel.iter() if e.tag.endswith("TextBlock")
                  and "AllStoredGoods[16]" in e.attrib.get("Text", "")), None)
    if flour is None:
        raise SystemExit("FAIL: native Flour count changed")
    margins = [int(v) for v in flour.attrib["Margin"].split(",")]
    flour_rect = bounds(51 + margins[0], 170 - margins[3] - int(flour.attrib["Height"]),
                        749 - margins[0] - margins[2], int(flour.attrib["Height"]))
    hide_rect = bounds(left, 170 - bottom - fields["Height"], fields["Width"], fields["Height"])
    if overlaps(flour_rect, hide_rect):
        raise SystemExit(f"FAIL: Hide count {hide_rect} overlaps native Flour count {flour_rect}")
    # The green sketch pane in UI-HUD 000 starts at X=560 at display scale.
    if hide_rect[2] > 560:
        raise SystemExit(f"FAIL: Hide count {hide_rect} enters the native sketch pane")
    print(f"PASS: Hide count {hide_rect} clears Flour {flour_rect} and the sketch pane")


if __name__ == "__main__":
    main()
