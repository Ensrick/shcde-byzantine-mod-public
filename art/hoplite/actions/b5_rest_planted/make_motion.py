"""Compare planted and lateral-ease rest transitions at native carrier timing."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
data = json.loads((HERE / "review_manifest.json").read_text(encoding="utf-8"))
a = data["A_motion"]["views"]["g3"]["paths"]
c = data["C_motion"]["views"]["g3"]["paths"]
assert len(a) == len(c) == 32
scale = 3
w = max(Image.open(p).width for p in a + c) * scale
h = max(Image.open(p).height for p in a + c) * scale
try:
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
except OSError:
    font = ImageFont.load_default()
frames = []
for i, (old_path, new_path) in enumerate(zip(a, c), 1):
    frame = Image.new("RGB", (2 * w + 28, h + 48), (30, 31, 33))
    draw = ImageDraw.Draw(frame)
    draw.text((12, 8), f"A planted • phase {i:02d}", font=font, fill="white")
    draw.text((w + 22, 8), f"C lateral ease • phase {i:02d}", font=font, fill="white")
    for side, path in enumerate((old_path, new_path)):
        sprite = Image.open(path).convert("RGBA")
        bg = Image.new("RGBA", sprite.size, (50, 52, 55, 255))
        bg.alpha_composite(sprite)
        up = bg.resize((sprite.width * scale, sprite.height * scale), Image.Resampling.NEAREST)
        x = 12 + side * (w + 14) + (w - up.width) // 2
        y = 40 + (h - up.height) // 2
        frame.paste(up.convert("RGB"), (x, y))
    frames.append(frame)
path = HERE / "review_A_C_40fps_timing.gif"
frames[0].save(path, save_all=True, append_images=frames[1:], duration=75, loop=0, optimize=False)
print(path, len(frames), "phases at 3 ticks each / 40 ticks per second")
