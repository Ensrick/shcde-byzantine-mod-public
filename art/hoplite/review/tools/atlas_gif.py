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
    p.add_argument("--sequence", choices=("sit", "loop", "walk"), default="loop",
                   help="walk: each phase for two 25 ms updates, then its x alternate (from --x-frames) for one")
    p.add_argument("--x-frames", type=Path, default=None, help="atlas_clip frames of the walk's x alternates (keys p00x_f2 ...)")
    p.add_argument("--sequence-file", type=Path, default=None,
                   help="JSON [[phase, ms, label], ...] played in that order instead of --sequence (the game's own tables)")
    p.add_argument("--facing-sheet", type=int, default=None, help="also a sheet of every rendered facing at this phase, 1x and 4x")
    p.add_argument("--scale", type=int, default=2)
    p.add_argument("--team", choices=tuple(TEAMS), default="red")
    p.add_argument("--title", default="")
    p.add_argument("--name", required=True)
    p.add_argument("--still-phase", type=int, default=None)
    p.add_argument("--stills-only", action="store_true", help="write proof stills and facing sheets without a motion clip")
    args = p.parse_args()
    root, out = args.frames.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    clip = json.loads((root / "clip.json").read_text(encoding="utf-8"))
    phases = clip["phases"]
    facings = args.facings or clip["facings"]
    team = TEAMS[args.team]
    look = (f"atlas path: Cycles {clip['render']['samples']} samples, lighting {clip['lighting']['preset']}, {args.team} team tint, "
            f"helmet {'metal (HOPLITE_HELMET=metal)' if clip.get('helmet_flag', {}).get('applied') else 'the model file as it is'}")
    zoom = clip.get("zoom", 1)
    suffix = clip.get("key_suffix", "")
    facing_tiles = {}
    for facing in facings:
        tiles = {}
        for ph in phases:
            key = f"p{ph:02d}{suffix}_f{facing}"
            tiles[ph] = (Image.open(root / f"{key}.png"), Image.open(root / f"{key}_raw_m.png"))
        if args.sequence == "walk":
            xroot = args.x_frames.resolve()
            for ph in phases:
                key = f"p{ph:02d}x_f{facing}"
                tiles[f"{ph}x"] = (Image.open(xroot / f"{key}.png"), Image.open(xroot / f"{key}_raw_m.png"))
        boxes = [b.convert("RGBA").getbbox() for b, _m in tiles.values()]
        x0, y0 = max(0, min(b[0] for b in boxes) - 6 * zoom), max(0, min(b[1] for b in boxes) - 6 * zoom)
        x1, y1 = max(b[2] for b in boxes) + 6 * zoom, max(b[3] for b in boxes) + 6 * zoom
        crop = {ph: tinted(b, m, team).crop((x0, y0, x1, y1)) for ph, (b, m) in tiles.items()}
        if args.scale != 1:
            crop = {ph: im.resize((im.width * args.scale, im.height * args.scale), Image.Resampling.NEAREST) for ph, im in crop.items()}
        facing_tiles[facing] = (tiles, (x0, y0, x1, y1))
        if args.sequence_file:
            rows = json.loads(args.sequence_file.read_text(encoding="utf-8"))
            seq, delays = [(r[0], r[2] if len(r) > 2 else "") for r in rows], [int(r[1]) for r in rows]
        elif args.sequence == "sit":
            seq, delays = sit_sequence(), None
        elif args.sequence == "walk":
            seq = [item for ph in phases for item in ((ph, "two updates"), (f"{ph}x", "the x alternate, one update"))]
            delays = [50 if i % 2 == 0 else 30 for i in range(len(seq))]       # 2 + 1 updates of 25 ms (GIF delays are whole centiseconds)
        else:
            seq, delays = [(ph, "") for ph in phases], None
        scale_note = f"{args.scale}x the sprite" if zoom == 1 else f"rendered at {zoom}x the sprite's resolution, shown {args.scale * zoom}x"
        header = f"{args.title}  |  game camera, facing {facing} {FACING_NAMES[facing]}, {scale_note}  |  {look}"
        frames = [with_bands(crop[ph], header, f"phase {ph}  {sub}".rstrip()) for ph, sub in seq if ph in crop]
        if delays is None:
            delays = durations(len(frames), hold_last_ms=900 if args.sequence == "loop" else None)
        if not args.stills_only:
            path = out / f"{args.name}_f{facing}.gif"
            size = save_gif(path, frames, delays)
            while size > GIF_LIMIT:
                w, h = frames[0].size
                frames = [f.resize((int(w * 0.8), int(h * 0.8)), Image.Resampling.LANCZOS) for f in frames]
                size = save_gif(path, frames, delays)
        still = args.still_phase if args.still_phase is not None else phases[-1]
        for s in (1, 4):
            im = tinted(*tiles[still], team).crop((x0, y0, x1, y1))
            if s != 1:
                im = im.resize((im.width * s, im.height * s), Image.Resampling.NEAREST)
            with_bands(im, f"{args.title}  |  phase {still}, facing {facing} {FACING_NAMES[facing]}, {s}x", look).save(out / f"{args.name}_p{still:02d}_f{facing}_{s}x.png")
    if args.facing_sheet is not None:
        ph = args.facing_sheet
        for s in (1, 4):
            ims = []
            for facing in facings:
                tiles, box = facing_tiles[facing]
                im = tinted(*tiles[ph], team).crop(box)
                if s != 1:
                    im = im.resize((im.width * s, im.height * s), Image.Resampling.NEAREST)
                ims.append((facing, im))
            gap, label_h = 8 * s, 18 + 4 * s
            w = sum(im.width for _f, im in ims) + gap * (len(ims) - 1)
            h = max(im.height for _f, im in ims) + label_h
            sheet = Image.new("RGB", (w, h), BAND)
            d = ImageDraw.Draw(sheet)
            x = 0
            for facing, im in ims:
                sheet.paste(im, (x, label_h))
                d.text((x + 3, 2), f"facing {facing} {FACING_NAMES[facing]}", font=font(12 + 2 * s), fill=(240, 194, 100))
                x += im.width + gap
            with_bands(sheet, f"{args.title}  |  phase {ph}, every facing, {s}x", look).save(out / f"{args.name}_p{ph:02d}_facings_{s}x.png")


if __name__ == "__main__":
    main()
