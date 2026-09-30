"""Assemble atlas_clip.py's frames into author-facing clips and stills: the game's tint applied (red team by
default: RGB x (1 - R + R x team) with the raw mask's R, make_preview.py's convention), the frame cropped to one
window over every phase, the sprite pixels enlarged by a whole factor (nearest neighbour), a header and footer band.

  py -3 atlas_gif.py --frames DIR --out DIR [--facings 2 5] [--sequence sit|loop] [--scale 2] [--team red|blue]
      [--title "..."] [--name hoplite_rest_D3]

--sequence sit plays CARRIER_PIKEMAN.md's 'Sit down and rest' entries (166 x 75 ms); loop plays every phase once,
the last held. Also writes a still of --still-phase (default: the last phase) at 1x and 4x.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FACING_NAMES = ("right-back", "right", "right-front", "front", "left-front", "left", "left-back", "back")
TEAMS = {"red": np.array((220, 57, 46), dtype=np.float64) / 255.0, "blue": np.array((70, 123, 220), dtype=np.float64) / 255.0}
GROUND_BG = (102, 95, 84)
BAND = (58, 60, 63)
GIF_LIMIT = 4.5e6


def font(size):
    try:
        return ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", size)
    except OSError:
        return ImageFont.load_default()


def sit_sequence():
    """(phase, sub-state) per 75 ms entry, CARRIER_PIKEMAN.md 'Sit down and rest'."""
    sit = list(range(3, 16)) + [14, 13, 12]
    rest_a = list(range(12, 18)) + [17, 17] + list(range(18, 28)) + [27] * 3 + list(range(28, 33)) + [32] * 34
    rest_b = (list(range(12, 23)) + [22] * 6 + list(range(23, 27)) + list(range(28, 33))
              + list(range(12, 18)) + [17] * 5 + list(range(18, 27)) + list(range(28, 33)) + [32]
              + [12, 12, 12] + list(range(13, 28)) + [27] * 3 + list(range(28, 33)))
    stand = list(range(12, 0, -1))
    return ([(p, "sit down") for p in sit] + [(p, "rest A") for p in rest_a]
            + [(p, "rest B") for p in rest_b] + [(p, "stand up") for p in stand])


def durations(n, hold_last_ms=None):
    out = [80 if i % 2 == 0 else 70 for i in range(n)]      # 75 ms an entry; GIF delays are whole centiseconds
    if hold_last_ms:
        out[-1] = hold_last_ms
    return out


def tinted(beauty, mask, team):
    src = np.asarray(beauty.convert("RGBA"), dtype=np.float64)
    amt = np.asarray(mask.convert("RGBA"), dtype=np.float64)[:, :, 0:1] / 255.0
    src[:, :, :3] = np.rint(src[:, :, :3] * (1.0 - amt + amt * team))
    im = Image.fromarray(src.astype(np.uint8), "RGBA")
    tile = Image.new("RGBA", im.size, GROUND_BG + (255,))
    tile.alpha_composite(im)
    return tile.convert("RGB")


def with_bands(image, header, footer):
    f16, f15 = font(16), font(15)
    width = max(image.width, int(f16.getlength(header)) + 12, int(f15.getlength(footer)) + 12)
    out = Image.new("RGB", (width, image.height + 30 + 26), BAND)
    out.paste(image, ((width - image.width) // 2, 30))
    d = ImageDraw.Draw(out)
    d.text((6, 6), header, font=f16, fill=(255, 255, 255))
    d.text((6, image.height + 34), footer, font=f15, fill=(200, 200, 200))
    return out


def save_gif(path, frames, delays):
    picks = frames[:: max(1, len(frames) // 8)][:8]
    montage = Image.new("RGB", (picks[0].width * len(picks), picks[0].height))
    for i, f in enumerate(picks):
        montage.paste(f, (i * f.width, 0))
    palette = montage.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    pal = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=list(delays), loop=0, optimize=False)
    size = path.stat().st_size
    print(f"{path.name}: {len(pal)} frames, {pal[0].width}x{pal[0].height}, {size / 1e6:.2f} MB")
    return size


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--frames", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--facings", nargs="*", type=int, default=None)
    p.add_argument("--sequence", choices=("sit", "loop"), default="loop")
    p.add_argument("--scale", type=int, default=2)
    p.add_argument("--team", choices=tuple(TEAMS), default="red")
    p.add_argument("--title", default="")
    p.add_argument("--name", required=True)
    p.add_argument("--still-phase", type=int, default=None)
    args = p.parse_args()
    root, out = args.frames.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    clip = json.loads((root / "clip.json").read_text(encoding="utf-8"))
    phases = clip["phases"]
    facings = args.facings or clip["facings"]
    team = TEAMS[args.team]
    look = (f"atlas path: Cycles {clip['render']['samples']} samples, lighting {clip['lighting']['preset']}, {args.team} team tint, "
            f"helmet {'metal (HOPLITE_HELMET=metal)' if clip.get('helmet_flag', {}).get('applied') else 'the model file as it is'}")
    for facing in facings:
        tiles = {}
        for ph in phases:
            key = f"p{ph:02d}_f{facing}"
            tiles[ph] = (Image.open(root / f"{key}.png"), Image.open(root / f"{key}_raw_m.png"))
        boxes = [b.convert("RGBA").getbbox() for b, _m in tiles.values()]
        x0, y0 = max(0, min(b[0] for b in boxes) - 6), max(0, min(b[1] for b in boxes) - 6)
        x1, y1 = max(b[2] for b in boxes) + 6, max(b[3] for b in boxes) + 6
        crop = {ph: tinted(b, m, team).crop((x0, y0, x1, y1)) for ph, (b, m) in tiles.items()}
        if args.scale != 1:
            crop = {ph: im.resize((im.width * args.scale, im.height * args.scale), Image.Resampling.NEAREST) for ph, im in crop.items()}
        seq = sit_sequence() if args.sequence == "sit" else [(ph, "") for ph in phases]
        header = f"{args.title}  |  game camera, facing {facing} {FACING_NAMES[facing]}, {args.scale}x the sprite  |  {look}"
        frames = [with_bands(crop[ph], header, f"phase {ph}  {sub}".rstrip()) for ph, sub in seq if ph in crop]
        delays = durations(len(frames), hold_last_ms=900 if args.sequence == "loop" else None)
        path = out / f"{args.name}_f{facing}.gif"
        size = save_gif(path, frames, delays)
        while size > GIF_LIMIT:
            w, h = frames[0].size
            frames = [f.resize((int(w * 0.8), int(h * 0.8)), Image.Resampling.LANCZOS) for f in frames]
            size = save_gif(path, frames, delays)
        still = args.still_phase or phases[-1]
        for s in (1, 4):
            im = tinted(*tiles[still], team).crop((x0, y0, x1, y1))
            if s != 1:
                im = im.resize((im.width * s, im.height * s), Image.Resampling.NEAREST)
            with_bands(im, f"{args.title}  |  phase {still}, facing {facing} {FACING_NAMES[facing]}, {s}x", look).save(out / f"{args.name}_p{still:02d}_f{facing}_{s}x.png")


if __name__ == "__main__":
    main()
