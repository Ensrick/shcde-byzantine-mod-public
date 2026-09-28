"""The banner's team-colour sheet (system Python 3 with Pillow and numpy), after team_colour_test.ps1's renders, finish,
test pack and TeamMaskChecks:

  py -3 art/icon_bearer/banner/banner_tint_sheet.py

Reads art/icon_bearer/_work/banner_tc/ (the finished frames, the test atlas's manifest and teammask.txt) and writes
art/icon_bearer/review/ib_banner_team_colour.png: each frame in the game's palettes 1 (red) and 2 (blue) by its shader
equation, colour x ((1 - m) + m x team) with m the mask's red x the packed strength, as the atlas stores it (neutral)
and its team mask.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "runtime" / "preview" / "tools"))
from preview_hoplite_team_colour import PALETTE  # noqa: E402  (the game's palette, read from the installed game)

WORK = REPO / "art" / "icon_bearer" / "_work" / "banner_tc"
OUT = REPO / "art" / "icon_bearer" / "review" / "ib_banner_team_colour.png"
STRENGTH = 0.76
SCALE, MAX_W = 3, 1900
GROUND, BG, TEXT, MUTED, ACCENT = (128, 112, 80), (20, 20, 22), (236, 236, 236), (172, 174, 180), (242, 196, 92)
ROWS = [("idle, phase 1", ["idle_p01_f1", "idle_p01_f3", "idle_p01_f6"]),
        ("walk and run", ["walk_p00_f3", "walk_p04_f5", "walk_p08x_f7", "run_p00_f1", "run_p06_f3"]),
        ("blessing, the standard raised (16)", ["bless_p16_f2", "bless_p16_f6"]),
        ("deaths: arrow and doubled lying (24), struck falling (12)",
         ["death_arrow_p24_f1", "death_struck_p12_f3", "death_doubled_p24_f5"])]


def font(size, bold=False):
    for name in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY, F_SMALL = font(28, True), font(20, True), font(16), font(14)


def frame(key):
    group = key.rsplit("_p", 1)[0]
    d = WORK / "frames" / group
    return (np.asarray(Image.open(d / f"{key}.png").convert("RGBA"), dtype=np.float64),
            np.asarray(Image.open(d / f"{key}_m.png").convert("RGBA"), dtype=np.float64))


def tinted(colour, mask, team):
    """The game's shader: colour x ((1 - m) + m x team), m = the mask's red x the packed strength."""
    red = np.rint(mask[:, :, 0:1] * STRENGTH) / 255.0
    out = colour.copy()
    out[:, :, :3] = np.rint(colour[:, :, :3] * ((1.0 - red) + red * np.array(team)))
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def crop_box(images, pad=4):
    boxes = [b for b in (im.getchannel("A").getbbox() for im in images) if b]
    x0, y0 = min(b[0] for b in boxes) - pad, min(b[1] for b in boxes) - pad
    x1, y1 = max(b[2] for b in boxes) + pad, max(b[3] for b in boxes) + pad
    w, h = images[0].size
    return max(0, x0), max(0, y0), min(w, x1), min(h, y1)


def on_ground(im, scale):
    tile = Image.new("RGBA", im.size, GROUND + (255,))
    tile.alpha_composite(im)
    return tile.resize((im.width * scale, im.height * scale), Image.NEAREST)


def quad(key):
    """One frame four ways, side by side: red, blue, neutral, the mask."""
    colour, mask = frame(key)
    base = Image.fromarray(colour.astype(np.uint8), "RGBA")
    shown = Image.fromarray(np.dstack([mask[:, :, 0], np.zeros_like(mask[:, :, 0]), np.zeros_like(mask[:, :, 0]),
                                       mask[:, :, 3]]).astype(np.uint8), "RGBA")
    ims = [tinted(colour, mask, PALETTE[1]), tinted(colour, mask, PALETTE[2]), base, shown]
    box = crop_box([base])
    tiles = [on_ground(im.crop(box), SCALE) for im in ims]
    w = sum(t.width for t in tiles) + 4 * (len(tiles) - 1)
    out = Image.new("RGBA", (w, tiles[0].height + 24), BG + (255,))
    d = ImageDraw.Draw(out)
    phase, facing = key.rsplit("_f", 1)
    d.text((2, 2), f"{phase.replace('_p', ' phase ')}, facing {facing}", font=F_SMALL, fill=MUTED)
    x = 0
    for t in tiles:
        out.alpha_composite(t, (x, 24))
        x += t.width + 4
    return out


def main():
    manifest = json.loads((WORK / "units" / "IconBearer" / "body_bedouin_healer" / "manifest.json").read_text(
        encoding="utf-8"))
    teammask = (WORK / "teammask.txt").read_text(encoding="utf-8").splitlines()
    checks = [ln for ln in teammask if ln.startswith(("PASS ", "FAIL "))]
    rows = []
    for label, keys in ROWS:                          # each row's frames flowed into lines no wider than MAX_W
        lines = [[]]
        for t in (quad(k) for k in keys):
            if lines[-1] and sum(q.width + 16 for q in lines[-1]) + t.width > MAX_W:
                lines.append([])
            lines[-1].append(t)
        rows.append((label, lines))
    width = max(1200, max(sum(t.width for t in line) + 16 * (len(line) - 1) for _l, lines in rows for line in lines) + 48)
    notes = [
        "The field is team colour (IB_Banner_Team, neutral albedo 0.67, team_colour on the material); the cross and the "
        "four discs are gold (IB_Banner_Gold) and never tinted.",
        f"Test atlas: build_preview_assets.py --preserve-team-colour --team-mask-strength {STRENGTH}; manifest "
        f"teamColour '{manifest.get('teamColour')}', teamMaskRedPixels {manifest.get('teamMaskRedPixels')}.",
        *[f"TeamMaskChecks: {ln}" for ln in checks],
        "Each frame: palette 1 (red) and palette 2 (blue) by the game's shader equation, as the atlas stores it "
        "(neutral), and its team mask (red: team colour). Game scale x3."]
    head = 60 + 24 * len(notes)
    height = head + sum(36 + sum(max(t.height for t in line) + 16 for line in lines) for _l, lines in rows) + 16
    sheet = Image.new("RGBA", (width, height), BG + (255,))
    d = ImageDraw.Draw(sheet)
    d.text((24, 14), "Icon Bearer banner: team colour test", font=F_TITLE, fill=TEXT)
    y = 56
    for ln in notes:
        d.text((24, y), ln, font=F_SMALL, fill=MUTED if not ln.startswith("TeamMaskChecks: FAIL") else (255, 96, 96))
        y += 24
    y = head
    for label, lines in rows:
        d.text((24, y), label, font=F_HEAD, fill=ACCENT)
        y += 36
        for line in lines:
            x = 24
            for t in line:
                sheet.alpha_composite(t, (x, y))
                x += t.width + 16
            y += max(t.height for t in line) + 16
    if OUT.exists():
        n = 1
        while OUT.with_name(f"{OUT.stem}.bak.v{n}.png").exists():
            n += 1
        OUT.rename(OUT.with_name(f"{OUT.stem}.bak.v{n}.png"))
    sheet.convert("RGB").save(OUT)
    print(OUT)
    if any(ln.startswith("FAIL ") for ln in checks) or not checks:
        raise SystemExit("TeamMaskChecks did not pass")


if __name__ == "__main__":
    main()
