"""Static 496x90 native-size Byzantine editor strip; uses only existing unit button art.

This is an offline layout proof, not an in-game screenshot. Border Rider's real portrait is
shown dimmed until its exact identity route is ready.
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "runtime/units/review/editor_byzantine_tab_mock.png"
ART = REPO / "runtime/preview/out"
ASSETS = REPO / "runtime/units/assets"
SOURCES = [
    ("Hoplite", "units/Hoplite/button.png"),
    ("Vanguard", "units/Vanguard/button.png"),
    ("Sentinel", "units/Sentinel/button.png"),
    ("Varangian", "identity_units/Varangian/danish_axe/button.png"),
    ("Fire Siphoner", "units/FireSiphoner/button.png"),
    ("Icon Bearer", "identity_units/IconBearer/button.png"),
    ("Border Rider", "units/BorderRider/button.png"),
    ("Cataphract", "identity_units/Cataphract/button.png"),
]


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", size)


def main():
    # The upper 496x90 pixels are the actual HUD_Main.BuildMenuGrid dimensions.
    canvas = Image.new("RGBA", (496, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, 0, 495, 89), fill=(48, 37, 28, 255), outline=(147, 122, 76, 255), width=2)
    d.rectangle((2, 2, 493, 87), outline=(77, 62, 42, 255), width=1)
    art_keys = ("hoplite", "vanguard", "sentinel", "varangian", "fire_siphoner",
                "icon_bearer", "border_rider", "cataphract")
    for index, (label, path) in enumerate(SOURCES):
        x = 4 + 53 * index
        enabled = path is not None and label != "Border Rider"
        image = Image.open(ASSETS / f"menu_{art_keys[index]}.png").convert("RGBA")
        if not enabled:
            image = ImageEnhance.Brightness(image).enhance(0.54)
        canvas.alpha_composite(image, (x, 5))
        title = label.replace(" ", "\n") if label in {"Fire Siphoner", "Icon Bearer", "Border Rider"} else label
        # Tiny captions fit within the native 90-pixel strip and are not part of the source art.
        lines = title.splitlines()
        for j, line in enumerate(lines):
            d.text((x + 25, 65 + j * 10), line, anchor="mm", font=font(9 if len(line) < 10 else 8),
                   fill=(239, 221, 169, 255) if enabled else (142, 142, 142, 255))
    # Auxiliary QA control; not a ninth troop slot.
    d.rounded_rectangle((438, 52, 488, 81), radius=2, fill=(72, 60, 43, 255), outline=(139, 116, 77, 255))
    d.text((463, 67), "Cheer", anchor="mm", font=font(11), fill=(240, 224, 180, 255))
    d.text((4, 104), "BYZANTINE TROOPS  ·  native-size layout proof  ·  Border Rider placement pending",
           font=font(11), fill=(224, 209, 174, 255))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
