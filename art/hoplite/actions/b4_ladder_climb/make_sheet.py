"""Compose the 96 native-scale Hoplite ladder frames without rescaling sprite pixels.

Run after b4_ladder_climb.py with system Python 3 and Pillow::

    py -3 art/hoplite/actions/b4_ladder_climb/make_sheet.py
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FRAME_DIR = HERE / "_work" / "ladder"
FACING_COUNT = 8
PHASE_COUNT = 12
PAD = 6
HEAD = 60
BG = (91, 84, 74, 255)
CELL_BG = (122, 115, 102, 255)


def font(size):
    for name in ("segoeui.ttf", "arial.ttf"):
        candidate = Path("C:/Windows/Fonts") / name
        try:
            return ImageFont.truetype(str(candidate), size)
        except OSError:
            pass
    return ImageFont.load_default()


def main():
    manifest = json.loads((HERE / "frames.json").read_text(encoding="utf-8"))
    assert manifest["schema"] == "hoplite_b4_ladder_review/1"
    assert abs(manifest["game_camera_px_per_m"] - 57.37) < 1e-6
    paths = {(f, p): FRAME_DIR / f"phase_g{f}_{p:02d}.png"
             for f in range(FACING_COUNT) for p in range(PHASE_COUNT)}
    assert all(path.is_file() for path in paths.values()), "all 96 frames must exist"
    frames = {key: Image.open(path).convert("RGBA") for key, path in paths.items()}
    width = max(img.width for img in frames.values())
    height = max(img.height for img in frames.values())
    assert width < 200 and height < 220, (width, height)
    label = font(13)
    title = font(18)
    sheet = Image.new("RGBA", ((width + PAD) * FACING_COUNT + PAD + 38,
                                HEAD + (height + PAD) * PHASE_COUNT + PAD), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((PAD, 5), "Hoplite ladder climb: native pixel scale, 57.37 px/m", font=title,
              fill=(242, 240, 233, 255))
    draw.text((PAD, 30), "12 phases x 8 facings; shield on back; spear absent; body from shared ladder motion",
              font=label, fill=(218, 211, 196, 255))
    for f in range(FACING_COUNT):
        x = 38 + PAD + f * (width + PAD)
        draw.text((x + width // 2 - 7, 45), f"{f}", font=label, fill=(255, 222, 161, 255))
    for p in range(PHASE_COUNT):
        y = HEAD + p * (height + PAD)
        draw.text((PAD, y + height // 2 - 7), f"{p+1:02d}", font=label, fill=(255, 222, 161, 255))
        for f in range(FACING_COUNT):
            x = 38 + PAD + f * (width + PAD)
            cell = Image.new("RGBA", (width, height), CELL_BG)
            img = frames[(f, p)]
            cell.alpha_composite(img, ((width - img.width) // 2, height - img.height))
            sheet.alpha_composite(cell, (x, y))
    out = HERE / "review_native_8x12.png"
    sheet.convert("RGB").save(out, optimize=True)
    # Enlarge only the review detail, with nearest-neighbour pixels explicitly labelled.
    chosen = [0, 2, 4, 6, 8, 10, 11]
    detail = Image.new("RGBA", ((width * 3 + PAD) * len(chosen) + PAD,
                                (height * 3 + 28) * 2 + 32), BG)
    d = ImageDraw.Draw(detail)
    d.text((PAD, 5), "Front and back, 3x nearest-neighbour detail (source pixels unchanged)",
           font=title, fill=(242, 240, 233, 255))
    for row, facing in enumerate((3, 7)):
        top = 32 + row * (height * 3 + 28)
        for col, phase in enumerate(chosen):
            left = PAD + col * (width * 3 + PAD)
            cell = Image.new("RGBA", (width, height), CELL_BG)
            img = frames[(facing, phase)]
            cell.alpha_composite(img, ((width - img.width) // 2, height - img.height))
            detail.alpha_composite(cell.resize((width * 3, height * 3), Image.Resampling.NEAREST), (left, top))
            d.text((left, top + height * 3 + 3), f"facing {facing}, phase {phase+1}", font=label,
                   fill=(255, 222, 161, 255))
    detail.convert("RGB").save(HERE / "review_front_back_3x.png", optimize=True)
    print(f"PASS: {len(frames)} frames, native pixels {width}x{height} max, {out}")


if __name__ == "__main__":
    main()
