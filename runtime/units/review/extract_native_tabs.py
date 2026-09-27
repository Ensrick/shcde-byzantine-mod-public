"""Extract the installed game's Map Editor troop-tab shields for visual reference.

The XAML names 60x70 CroppedBitmap resources in UI-MasterAtlas. The atlas pixels
are a Texture2D in globalgamemanagers.assets. This writes only to native_tabs/.
"""

import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


REVIEW = Path(__file__).resolve().parent
GAME = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition")
XAML = GAME / "BepInEx/plugins/000shcdese/Override/Assets/GUI/Sprites/UI-MasterAtlas.xaml"
ASSETS = GAME / "Stronghold Crusader Definitive Edition_Data/globalgamemanagers.assets"
OUT = REVIEW / "native_tabs"
DEPS = Path(os.environ.get("UNITYPY_DEPS", Path(os.environ["TEMP"]) / "byzantine-unitypy-313"))
sys.path.insert(0, str(DEPS))

import UnityPy  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402


TABS = {
    "crusader": ("A029", "A030", "A031", "A032"),
    "arab": ("A049", "A050", "A051", "A052"),
    "bedouin": ("A059", "A060", "A061", "A062"),
}
STATES = ("normal", "hover", "active", "disabled")
XAML_NS = "{http://schemas.microsoft.com/winfx/2006/xaml}"


def main() -> None:
    rects = {
        node.attrib[XAML_NS + "Key"]: tuple(map(int, node.attrib["SourceRect"].split(",")))
        for node in ET.parse(XAML).getroot()
        if "SourceRect" in node.attrib
    }
    env = UnityPy.load(str(ASSETS))
    atlas = next(obj.read().image.convert("RGBA") for obj in env.objects
                 if obj.type.name == "Texture2D" and obj.peek_name() == "UI-MasterAtlas")
    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    sprites = {}
    for tab, codes in TABS.items():
        for state, code in zip(STATES, codes):
            key = "UI-Buttons " + code
            x, y, w, h = rects[key]
            assert (w, h) == (60, 70), (key, w, h)
            crop = atlas.crop((x, y, x + w, y + h))
            file = f"{tab}-{state}-{code}.png"
            crop.save(OUT / file)
            sprites[(tab, state)] = crop
            records.append({"tab": tab, "state": state, "key": key,
                            "sourceRect": [x, y, w, h], "file": file})
    (OUT / "manifest.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    scale = 4
    cell_w, cell_h = 270, 325
    sheet = Image.new("RGB", (3 * cell_w, 4 * cell_h), (36, 32, 27))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 17)
    for col, tab in enumerate(TABS):
        for row, state in enumerate(STATES):
            sprite = sprites[(tab, state)].resize((60 * scale, 70 * scale), Image.Resampling.NEAREST)
            x = col * cell_w + 14
            y = row * cell_h + 30
            # Transparent areas are displayed against a neutral matte only in the sheet.
            tile = Image.new("RGBA", sprite.size, (70, 66, 60, 255))
            tile.alpha_composite(sprite)
            sheet.paste(tile.convert("RGB"), (x, y))
            draw.text((x, row * cell_h + 5), f"{tab.title()} — {state}", font=font,
                      fill=(235, 226, 205))
    sheet.save(OUT / "contact_sheet.png")
    print(OUT / "bedouin-normal-A059.png")
    print(OUT / "contact_sheet.png")


if __name__ == "__main__":
    main()
