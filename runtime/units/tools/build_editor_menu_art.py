"""Build small native-footprint editor icons from the project's real, rendered button art.

No generated character imagery is used. Border Rider's real portrait can be displayed dimmed
while its exact placement callback is still unavailable.
Run: py -3 runtime/units/tools/build_editor_menu_art.py
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

REPO = Path(__file__).resolve().parents[3]
ART = REPO / "runtime/preview/out"
OUT = REPO / "runtime/units/assets"
SOURCES = {
    "hoplite": "units/Hoplite/button.png",
    "vanguard": "units/Vanguard/button.png",
    "sentinel": "units/Sentinel/button.png",
    "varangian": "identity_units/Varangian/danish_axe/button.png",
    "fire_siphoner": "units/FireSiphoner/button.png",
    "icon_bearer": "identity_units/IconBearer/button.png",
    "border_rider": "units/BorderRider/button.png",
    "cataphract": "identity_units/Cataphract/button.png",
}


def portrait(path, maximum):
    image = Image.open(ART / path).convert("RGBA")
    alpha = image.getchannel("A")
    bbox = alpha.point(lambda value: 255 if value > 20 else 0).getbbox()
    image = image.crop(bbox) if bbox else image
    image.thumbnail(maximum, Image.Resampling.LANCZOS)
    return image


def frame(key, path):
    image = Image.new("RGBA", (50, 55), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    disabled = path is None
    d.rounded_rectangle((0, 0, 49, 54), radius=2, fill=(57, 51, 41, 255) if not disabled else (37, 37, 37, 255),
                        outline=(158, 135, 84, 255) if not disabled else (100, 100, 100, 255), width=2)
    d.rectangle((4, 5, 45, 49), fill=(95, 82, 60, 255) if not disabled else (50, 50, 50, 255))
    d.line((4, 50, 45, 50), fill=(34, 29, 24, 255), width=2)
    if path:
        art = portrait(path, (44, 47))
        image.alpha_composite(art, ((50 - art.width) // 2, 50 - art.height))
    else:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 9)
        d.text((25, 28), "PENDING", anchor="mm", font=font, fill=(175, 175, 175, 255))
    image.save(OUT / f"menu_{key}.png")


def tab_art():
    art = portrait(SOURCES["hoplite"], (25, 28))
    for name, border, ground, brightness in (
        ("normal", (148, 124, 75, 255), (55, 48, 37, 255), 0.95),
        ("hover", (204, 174, 104, 255), (72, 61, 43, 255), 1.10),
        ("active", (236, 195, 108, 255), (90, 72, 43, 255), 1.17),
        ("disabled", (100, 94, 83, 255), (42, 41, 38, 255), 0.45),
    ):
        image = Image.new("RGBA", (30, 35), ground)
        d = ImageDraw.Draw(image)
        d.rectangle((0, 0, 29, 34), outline=border, width=2)
        d.rectangle((3, 3, 26, 31), outline=(24, 22, 19, 255), width=1)
        lit = ImageEnhance.Brightness(art).enhance(brightness)
        image.alpha_composite(lit, ((30 - lit.width) // 2, 32 - lit.height))
        image.save(OUT / f"tab_{name}.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for key, path in SOURCES.items():
        frame(key, path)
    tab_art()
    print(f"Wrote {len(SOURCES) + 4} real-art editor assets to {OUT}")


if __name__ == "__main__":
    main()
