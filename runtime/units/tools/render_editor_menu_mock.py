"""Offline layout proof for the native Map Editor troop panel and tab.

This does not claim to be an in-game screenshot. It uses the exact button and
tab PNGs the plugin loads, at their native UI sizes and in the specified order.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[3]
ASSETS = REPO / "runtime/units/assets"
OUT = REPO / "runtime/units/review/editor_byzantine_tab_mock.png"
ORDER = (
    ("Hoplite", "hoplite"),
    ("Sentinel", "sentinel"),
    ("Vanguard", "vanguard"),
    ("Border\nRider", "border_rider"),
    ("Cataphract", "cataphract"),
    ("Varangian\nDanish axe", "varangian_danish_axe"),
    ("Varangian\nSword+shield", "varangian_sword_shield"),
    ("Varangian\n1-hand axe", "varangian_one_hand_axe"),
    ("Icon\nBearer", "icon_bearer"),
    ("Fire\nSiphoner", "fire_siphoner"),
)


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", size)


def main():
    canvas = Image.new("RGBA", (496, 162), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 495, 89), fill=(48, 37, 28, 255),
                   outline=(147, 122, 76, 255), width=2)
    draw.rectangle((2, 2, 493, 87), outline=(77, 62, 42, 255))
    assert len(ORDER) == 10
    for index, (label, key) in enumerate(ORDER):
        x = 1 + 47 * index
        assert x + 44 <= 474, f"{key} would be clipped by the native HUD"
        with Image.open(ASSETS / f"menu_{key}.png") as file:
            assert file.size == (44, 55), f"{key} has the wrong UI size"
            canvas.alpha_composite(file.convert("RGBA"), (x, 2))
        lines = label.splitlines()
        for j, line in enumerate(lines):
            draw.text((x + 22, 66 + j * 10), line, anchor="mm",
                      font=font(7), fill=(239, 221, 169, 255))
    # Schematic adjacent native troop-type tabs. Only the spear shield is our
    # real source art; other labels stand in for the game's protected UI images.
    draw.text((5, 105), "Troop tabs (Byzantine after Bedouin):", font=font(11),
              fill=(230, 215, 180, 255))
    x0 = 245
    for i, label in enumerate(("Crusader", "Arab", "Bedouin")):
        x = x0 + 38 * i
        draw.rectangle((x, 122, x + 29, 156), fill=(74, 62, 46, 255),
                       outline=(139, 115, 73, 255), width=2)
        draw.text((x + 15, 138), label[:2], anchor="mm", font=font(10),
                  fill=(224, 203, 159, 255))
    with Image.open(ASSETS / "tab_active.png") as file:
        tab = file.convert("RGBA").resize((30, 35), Image.Resampling.LANCZOS)
    canvas.alpha_composite(tab, (x0 + 114, 122))
    draw.text((365, 104), "offline preview", font=font(9),
              fill=(180, 169, 148, 255))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
