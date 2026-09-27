"""The helmet check image from helmet_check.py's renders (system Python 3 with Pillow):

  py -3 art/sentinel/gear/compose_helmet.py

writes art/sentinel/review/helmet_steel_check.png: Sol's iron helmet and the steel override, close up (600 px/m) and at
the game's 57.37 px/m (enlarged 5x), facings 3 and 1, lit as the in-game atlas is, with the helmet's brightest pixels.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "_work" / "helmet"
OUT = HERE.parent / "review" / "helmet_steel_check.png"
BG, TEXT, MUTED, ACCENT, GAME = (18, 18, 20), (236, 236, 236), (170, 172, 178), (242, 196, 92), (128, 112, 80)
PAD = 10


def font(size, bold=False):
    for name in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY = font(22, True), font(15, True), font(13)


def on(path, crop=None, scale=1):
    im = Image.open(path).convert("RGBA")
    if crop:
        box = im.getbbox()
        im = im.crop((box[0] - 4, box[1] - 4, box[2] + 4, box[1] + crop))
    bg = Image.new("RGBA", im.size, GAME + (255,))
    bg.alpha_composite(im)
    return bg.resize((bg.width * scale, bg.height * scale), Image.NEAREST) if scale > 1 else bg


def main():
    rep = json.loads((SRC / "helmet.json").read_text(encoding="utf-8"))
    st = rep["steel"]
    iron = next(iter(rep["sol_iron"].values()))
    cols = []
    for label, name in (("before", f"Before: Sol's iron, metallic {iron['Metallic']}, roughness {iron['Roughness']}"),
                        ("after", f"Now: steel, metallic {st['metallic']}, roughness {st['roughness']}")):
        for facing in (3, 1):
            cols.append((name if facing == 3 else "", facing, on(SRC / f"{label}_f{facing}_close.png"),
                         on(SRC / f"{label}_f{facing}_game.png", crop=62, scale=5), rep["frames"][f"{label}_f{facing}"]))
    peaks = {lab: max(max(v["max_rgb8"]) for k, v in rep["frames"].items() if k.startswith(lab)) for lab in ("before", "after")}
    clipped = sum(v["clipped_px"] for k, v in rep["frames"].items() if k.startswith("after"))
    notes = [f"Lit as the in-game atlas is (Cycles, sprite_config.json preset {rep['lights']}), the idle's guard. "
             f"Brightest helmet pixel over all 8 facings at 57.37 px/m: before {peaks['before']}, now {peaks['after']} of 255; "
             f"clipped pixels now {clipped}.",
             "Roughness 0.55, not 0.3: under this key light every roughness below 0.5 blew the bowl's highlight out to "
             "pure white (the sweep in helmet_check.py)."]
    col_w = max(max(c[2].width, c[3].width) for c in cols)
    width = PAD + len(cols) * (col_w + PAD)
    height = 40 + 18 * len(notes) + 30 + max(c[2].height for c in cols) + 24 + max(c[3].height for c in cols) + 40
    img = Image.new("RGBA", (width, height), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((PAD, 8), "Sentinel helmet: steel sheen, as the atlas renders it", font=F_TITLE, fill=TEXT)
    y = 40
    for t in notes:
        d.text((PAD, y), t, font=F_BODY, fill=MUTED)
        y += 18
    y += 6
    x = PAD
    top = y + 24
    for name, facing, close, game, stats in cols:
        if name:
            d.text((x, y), name, font=F_HEAD, fill=ACCENT)
        img.alpha_composite(close, (x, top))
        d.text((x, top + close.height + 4), f"facing {facing}, 600 px/m", font=F_BODY, fill=MUTED)
        gy = top + close.height + 24
        img.alpha_composite(game, (x, gy))
        d.text((x, gy + game.height + 4), f"57.37 px/m (5x): peak {max(stats['max_rgb8'])}, mean {stats['mean_luminance8']}",
               font=F_BODY, fill=MUTED)
        x += col_w + PAD
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
