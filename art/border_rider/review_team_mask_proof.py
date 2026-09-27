"""Native-pixel Border Rider mask/palette contact sheet from eight proof facings.

The neutral beauty and horse are the approved original private frames. The
geometry ID pass is converted to a red-channel mask with exactly their alpha.
The palette preview uses the game's measured multiplicative team-colour rule.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import team_mask_pixels


HERE = Path(__file__).resolve().parent
RAW = HERE / "_work" / "private_frames"
PROOF = HERE / "_work" / "team_mask_proof" / "rider"
OUT = HERE / "review" / "team_mask_proof_native.png"
MASK_STRENGTH = team_mask_pixels.STRENGTH
PALETTE = {"neutral": None, "red": (0.800, 0.109, 0.219),
           "blue": (0.058, 0.572, 0.831), "yellow": (1.000, 0.823, 0.137)}
TILE_W, TILE_H = 190, 184


def mask_for(facing):
    name = f"body_horse_archer_top-{facing}.png"
    beauty = np.asarray(Image.open(RAW / "rider" / name).convert("RGBA"), dtype=np.uint8)
    raw = np.asarray(Image.open(PROOF / name).convert("RGBA"), dtype=np.uint8)
    assert beauty.shape == raw.shape == (256, 256, 4)
    mask = team_mask_pixels.from_id(Image.fromarray(beauty, "RGBA"),
                                    Image.fromarray(raw, "RGBA"), strength=1.0)
    red = np.asarray(mask, dtype=np.uint8)[:, :, 0]
    assert np.any(red > 200), f"no team cloth at facing {facing}"
    assert np.all(red[beauty[:, :, 3] == 0] == 0)
    return beauty, red


def composite(facing, palette, show_mask=False):
    beauty, red = mask_for(facing)
    horse = Image.open(RAW / "horse" / f"body_horse_archer-{facing}.png").convert("RGBA")
    if show_mask:
        upper = np.zeros_like(beauty)
        upper[:, :, 0] = red
        upper[:, :, 3] = beauty[:, :, 3]
    else:
        upper = beauty.copy()
        if palette is not None:
            strength = red[:, :, None].astype(np.float32) * MASK_STRENGTH / 255.0
            multiplier = (1.0 - strength) + strength * np.asarray(palette, dtype=np.float32)
            upper[:, :, :3] = np.rint(beauty[:, :, :3].astype(np.float32) * multiplier).astype(np.uint8)
    return Image.alpha_composite(horse, Image.fromarray(upper, "RGBA")), red


sheet = Image.new("RGB", (TILE_W * 8, TILE_H * 5), (98, 88, 73))
draw = ImageDraw.Draw(sheet)
counts = []
for facing in range(8):
    for row, (label, palette) in enumerate(PALETTE.items()):
        unit, red = composite(facing, palette)
        if row == 0:
            opaque = np.asarray(Image.open(RAW / "rider" / f"body_horse_archer_top-{facing}.png").convert("RGBA"))[:, :, 3] > 200
            counts.append({"facing": facing, "team_px": int(np.count_nonzero((red > 32) & opaque)),
                           "rider_opaque_px": int(np.count_nonzero(opaque))})
        bounds = unit.getchannel("A").getbbox()
        assert bounds is not None
        crop = unit.crop(bounds)
        x = facing * TILE_W + (TILE_W - crop.width) // 2
        y = row * TILE_H + 17 + max(0, 154 - crop.height)
        sheet.paste(crop, (x, y), crop)
        draw.text((facing * TILE_W + 5, row * TILE_H + 3), f"{label} / f{facing}", fill="white")
    unit, _ = composite(facing, None, show_mask=True)
    bounds = unit.getchannel("A").getbbox()
    crop = unit.crop(bounds)
    x = facing * TILE_W + (TILE_W - crop.width) // 2
    y = 4 * TILE_H + 17 + max(0, 154 - crop.height)
    sheet.paste(crop, (x, y), crop)
    draw.text((facing * TILE_W + 5, 4 * TILE_H + 3), f"mask / f{facing}", fill="white")
OUT.parent.mkdir(parents=True, exist_ok=True)
sheet.save(OUT)
print("BORDER_RIDER_TEAM_MASK_REVIEW", counts)
print(OUT)
