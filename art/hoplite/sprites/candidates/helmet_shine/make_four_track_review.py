"""Place baseline and steel Hoplite sprites side by side at native pixels."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "runtime/preview/out/hoplite_steel42_full"
CROP = (110, 60, 275, 285)  # same 165 x 225 native render pixels in every panel
ROWS = [
    ("Main / idle", "Main / walk", "hoplite_b4_reach_darker_candidate", "main_darker",
     "idle", "idle_p01_f3", "walk", "walk_p01_f0"),
    ("Alert / front", "Alert / flank", "hoplite_darker_colour_alert_candidate", "alert_darker",
     "alert_private", "alert_private_p01_f3", "alert_private", "alert_private_p01_f0"),
    ("Rest C / front", "Rest C / flank", "hoplite_rest_b5_lateral_candidate", "rest_c_darker",
     "rest_private", "rest_private_p16_f3", "rest_private", "rest_private_p16_f0"),
    ("Dig / front", "Dig / flank", "hoplite_darker_colour_dig_candidate", "dig_darker",
     "dig_private", "dig_private_p09_f3", "dig_private", "dig_private_p09_f0"),
]
FONT = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 16)
SMALL = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 13)
PANEL_W, PANEL_H = 190, 260
sheet = Image.new("RGB", (30 + 4 * PANEL_W, 70 + 4 * PANEL_H), "#303237")
pen = ImageDraw.Draw(sheet)
pen.text((16, 12), "HOPLITE STEEL HELMET | approved art versus candidate | true render pixels", font=FONT,
         fill="#f4efe5")
for row, (front_label, side_label, baseline, candidate, front_group, front_key,
          side_group, side_key) in enumerate(ROWS):
    for pair, (label, group, key) in enumerate(((front_label, front_group, front_key),
                                                (side_label, side_group, side_key))):
        for variant in range(2):
            source = (ROOT / "runtime/preview/out" / baseline if variant == 0
                      else OUT / candidate)
            frame = Image.open(source / "frames" / group / f"{key}.png").convert("RGBA")
            assert frame.size == (384, 384)
            tile = Image.new("RGBA", (CROP[2] - CROP[0], CROP[3] - CROP[1]),
                             (65, 65, 67, 255))
            tile.alpha_composite(frame.crop(CROP))
            column = 2 * pair + variant
            x, y = 16 + column * PANEL_W, 60 + row * PANEL_H
            sheet.paste(tile.convert("RGB"), (x, y + 25))
            pen.rectangle((x - 1, y + 24, x + tile.width, y + 25 + tile.height),
                          outline="#71757a", width=1)
            pen.text((x, y + 2), f"{label}: {'STEEL' if variant else 'BASE'}", font=SMALL,
                     fill="#ffe8ac" if variant else "#ced3d8")
target = OUT / "helmet_four_track_native_comparison.png"
sheet.save(target)
print(target)
