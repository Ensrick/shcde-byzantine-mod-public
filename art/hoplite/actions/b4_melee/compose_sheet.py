"""Compose native-pixel eight-facing B4 attack review sheets without altering art."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "_work" / "b4_melee"
REVIEW = ROOT / "review"
PITCHES = {"level": "melee", "up": "melee_up", "down": "melee_down"}
PHASES = ("guard", "wind-up", "drive", "thrust", "guard", "raise", "cocked", "strike")
BG = (24, 24, 26)
GAME = (137, 120, 90)


def font(size):
    name = Path("C:/Windows/Fonts/arial.ttf")
    return ImageFont.truetype(str(name), size) if name.is_file() else ImageFont.load_default()


def make_sheet(pitch):
    folder = WORK / f"b4_melee_{pitch}"
    frames = [[Image.open(folder / f"phase_g{facing}_{phase:02d}.png").convert("RGBA")
               for phase in range(8)] for facing in range(8)]
    cell_w = max(img.width for row in frames for img in row) + 12
    cell_h = max(img.height for row in frames for img in row) + 12
    scale = 2
    margin, label_h = 16, 36
    sheet = Image.new("RGB", ((8 * cell_w + 2 * margin) * scale,
                              (8 * cell_h + label_h + 2 * margin) * scale), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((margin * scale, 10), f"B4 {pitch}: 8 phases x 8 facings, native 57.4 px/m (2x nearest)",
              fill="white", font=font(18))
    for col, phase in enumerate(PHASES):
        draw.text(((margin + col * cell_w) * scale, 48), f"{col + 1} {phase}",
                  fill="white", font=font(14))
    for facing in range(8):
        y0 = (margin + label_h + facing * cell_h) * scale
        draw.text((0, y0 + 10), str(facing), fill="white", font=font(16))
        for phase in range(8):
            image = frames[facing][phase]
            x0 = (margin + phase * cell_w) * scale
            tile = Image.new("RGBA", (cell_w, cell_h), (*GAME, 255))
            tile.alpha_composite(image, ((cell_w - image.width) // 2,
                                         cell_h - image.height - 4))
            sheet.paste(tile.convert("RGB").resize((cell_w * scale, cell_h * scale),
                                                  Image.Resampling.NEAREST), (x0, y0))
    REVIEW.mkdir(exist_ok=True)
    target = REVIEW / f"b4_melee_reach_{pitch}_all_facings.png"
    sheet.save(target)
    print(target)


def make_comparison():
    columns = (("B3 drive", "b3", 2), ("B3 thrust", "b3", 3),
               ("B4 drive", "b4_melee", 2), ("B4 thrust", "b4_melee", 3))
    scale, tile_w, tile_h = 3, 220, 130
    canvas = Image.new("RGB", (4 * tile_w * scale + 100,
                               3 * tile_h * scale + 95), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 8), "Facing 1: longer but balanced underarm reach (native pixels x3)",
              font=font(21), fill="white")
    for ci, (label, _, _) in enumerate(columns):
        draw.text((65 + ci * tile_w * scale, 45), label,
                  font=font(17), fill="white")
    for ri, pitch in enumerate(PITCHES):
        draw.text((5, 85 + ri * tile_h * scale), pitch, font=font(16), fill="white")
        for ci, (_, version, index) in enumerate(columns):
            folder = (ROOT / "_work" / "b3" / PITCHES[pitch] if version == "b3"
                      else WORK / f"b4_melee_{pitch}")
            frame = Image.open(folder / f"phase_g1_{index:02d}.png").convert("RGBA")
            tile = Image.new("RGBA", (tile_w, tile_h), (*GAME, 255))
            tile.alpha_composite(frame, ((tile_w - frame.width) // 2,
                                         tile_h - frame.height - 4))
            canvas.paste(tile.convert("RGB").resize((tile_w * scale, tile_h * scale),
                                                   Image.Resampling.NEAREST),
                         (65 + ci * tile_w * scale, 85 + ri * tile_h * scale))
    target = REVIEW / "b4_melee_reach_before_after.png"
    canvas.save(target)
    print(target)


if __name__ == "__main__":
    for pitch in PITCHES:
        make_sheet(pitch)
    make_comparison()
