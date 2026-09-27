"""Compose existing Border Rider renders at one shared native-scale ground pivot.

No Blender or game launch. It makes across-state size and alignment directly
comparable without the 3x enlargement in the detailed contact sheets.
"""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PICKS = (("mounted_walk", 0), ("mounted_gallop", 5), ("idle", 13),
         ("shot", 20), ("shot_riding", 20), ("melee", 7),
         ("death", 11), ("death_arrow", 11))
SIZE, TOP, FOOT = 256, 36, 196


def state_image(state, phase, facing):
    manifest = json.loads((HERE / "_work" / state / "sheet.json").read_text(encoding="utf-8"))
    for block in manifest["blocks"]:
        if "g1" not in block.get("views", {}):
            continue
        n = len(block["labels"])
        if phase < n:
            break
        phase -= n
    else:
        raise ValueError(f"no frame for {state} phase {phase}")
    view = block["views"][f"g{facing}"]
    image = Image.open(view["paths"][phase]).convert("RGBA")
    px, py = view["pivot_px"]
    canvas = Image.new("RGBA", (SIZE, SIZE), (128, 112, 80, 255))
    x, y = round(SIZE / 2 - px), round(FOOT - py)
    canvas.alpha_composite(image, (x, y))
    draw = ImageDraw.Draw(canvas)
    draw.line((124, FOOT, 132, FOOT), fill=(50, 44, 33, 255))
    draw.line((128, FOOT - 4, 128, FOOT + 4), fill=(50, 44, 33, 255))
    return canvas


def main():
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
    canvas = Image.new("RGBA", (len(PICKS) * SIZE, 2 * (SIZE + TOP)), (28, 28, 30, 255))
    draw = ImageDraw.Draw(canvas)
    for row, facing in enumerate((1, 3)):
        for col, (state, phase) in enumerate(PICKS):
            x, y = col * SIZE, row * (SIZE + TOP)
            canvas.alpha_composite(state_image(state, phase, facing), (x, y + TOP))
            draw.text((x + 8, y + 9), f"{state} p{phase + 1}, facing {facing}", font=font, fill="white")
    out = HERE / "review" / "native_scale_review.png"
    canvas.save(out)
    print(out)


if __name__ == "__main__":
    main()
