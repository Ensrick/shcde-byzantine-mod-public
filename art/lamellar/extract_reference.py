"""Extract local armoury icon references without distributing native pixels.

The game's HUD_Buildings.xaml uses UISprites I039-I042 at 50 display pixels.
Their atlas crops are 100x100 source pixels. This script does not alter the
installed game and writes only into this folder's ignored reference_native/.
"""

import hashlib
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
GAME = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition")
XAML = GAME / "BepInEx/plugins/000shcdese/Override/Assets/GUI/Sprites/UI-MasterAtlas.xaml"
ASSETS = GAME / "Stronghold Crusader Definitive Edition_Data/globalgamemanagers.assets"
OUT = Path(__file__).resolve().parent / "reference_native"
DEPS = Path(os.environ.get("UNITYPY_DEPS", Path(os.environ["TEMP"]) / "byzantine-unitypy-313"))
sys.path.insert(0, str(DEPS))

import UnityPy  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


KEYS = {
    "leather_normal": "UISprites I039",
    "leather_hover": "UISprites I040",
    "heavy_normal": "UISprites I041",
    "heavy_hover": "UISprites I042",
}
NS = "{http://schemas.microsoft.com/winfx/2006/xaml}"


def main() -> None:
    rects = {
        node.attrib[NS + "Key"]: tuple(map(int, node.attrib["SourceRect"].split(",")))
        for node in ET.parse(XAML).getroot()
        if "SourceRect" in node.attrib
    }
    atlas = next(
        obj.read().image.convert("RGBA")
        for obj in UnityPy.load(str(ASSETS)).objects
        if obj.type.name == "Texture2D" and obj.peek_name() == "UI-MasterAtlas"
    )
    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    sheet = Image.new("RGBA", (4 * 120, 125), (62, 58, 53, 255))
    draw = ImageDraw.Draw(sheet)
    for index, (label, key) in enumerate(KEYS.items()):
        x, y, width, height = rects[key]
        if (width, height) != (100, 100):
            raise ValueError(f"Unexpected native icon size for {key}: {width}x{height}")
        crop = atlas.crop((x, y, x + width, y + height))
        file = f"{label}.png"
        crop.save(OUT / file)
        sheet.alpha_composite(crop, (index * 120 + 10, 20))
        draw.text((index * 120 + 10, 4), label, fill=(235, 226, 211, 255))
        records.append({"key": key, "sourceRect": [x, y, width, height],
                        "file": file, "sha256": hashlib.sha256((OUT / file).read_bytes()).hexdigest()})
    sheet.convert("RGB").save(OUT / "contact_sheet.png")
    (OUT / "manifest.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    print(OUT / "contact_sheet.png")


if __name__ == "__main__":
    main()
