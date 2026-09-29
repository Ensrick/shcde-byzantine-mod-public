"""Assemble the Hoplite rest preview package of 2026-09-29: INSTALLED (B4) against candidate C.

  py -3 make_package.py sprites              the game-camera GIFs, the side-by-side GIF and the 1x/4x strips,
                                             cropped from the installed pages and the packed C atlas
  py -3 make_package.py clips --frames DIR   the three-quarter clips and the true-side proof frame, from the
                                             Workbench frames render_3d_frames.py wrote to DIR

Every input is read only. Output lands beside this script. Sprites are shown at 4x nearest neighbour with
the red team paint the pages carry (the game tints it per player through the mask page).
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
GAME = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition")
INSTALLED = GAME / "BepInEx" / "plugins" / "ByzantinePreview" / "units" / "Hoplite" / "body_pikeman_rest"
INSTALLED_PAGE_SHA256 = "E0B71933CCCDC1A5F0E1C6C5EB7D52BC418B0E6678DFA735AED85A252100031A"  # runtime/preview/installed.json
CANDIDATE = REPO / "runtime" / "preview" / "out" / "hoplite_rest_b5_lateral_candidate" / "units" / "Hoplite" / "body_pikeman_rest"
ATLASES = {"installed": INSTALLED, "C": CANDIDATE}
LABELS = {"installed": "INSTALLED (B4)", "C": "CANDIDATE C (not installed)"}
TINT = {"installed": (215, 215, 215), "C": (245, 190, 105)}
FACING_NAMES = ("right-back", "right", "right-front", "front", "left-front", "left", "left-back", "back")  # carrier.py
FR, LEFT = 2, 5
SCALE = 4
BG = (58, 60, 63)
STRIP_PHASES = (1, 6, 8, 12, 22, 32)
PROOF_PHASE = 22
GIF_LIMIT = 4.5e6


def font(size):
    try:
        return ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", size)
    except OSError:
        return ImageFont.load_default()


def game_sequence():
    """(phase, sub-state) per 75 ms entry (delay 2 = 3 updates at 40 per second), CARRIER_PIKEMAN.md
    'Sit down and rest': sit down starts at entry 2 (phase 3), then rest A, rest B and stand up 12..1, so
    phases 1-2 appear only at the end of stand up and the loop closes on itself."""
    sit = list(range(3, 16)) + [14, 13, 12]
    rest_a = list(range(12, 18)) + [17, 17] + list(range(18, 28)) + [27] * 3 + list(range(28, 33)) + [32] * 34
    rest_b = (list(range(12, 23)) + [22] * 6 + list(range(23, 27)) + list(range(28, 33))
              + list(range(12, 18)) + [17] * 5 + list(range(18, 27)) + list(range(28, 33)) + [32]
              + [12, 12, 12] + list(range(13, 28)) + [27] * 3 + list(range(28, 33)))
    stand = list(range(12, 0, -1))
    assert (len(sit), len(rest_a), len(rest_b), len(stand)) == (16, 60, 78, 12)
    return ([(p, "sit down") for p in sit] + [(p, "rest A") for p in rest_a]
            + [(p, "rest B") for p in rest_b] + [(p, "stand up") for p in stand])


def durations(n, hold_last_ms=None):
    """75 ms per entry: GIF delays are whole centiseconds, so 80 and 70 alternate."""
    out = [80 if i % 2 == 0 else 70 for i in range(n)]
    if hold_last_ms:
        out[-1] = hold_last_ms
    return out


# --------------------------------------------------------------------------- atlases

def load_atlas(folder):
    """slot -> (RGBA crop, pivot x, pivot y), the pivot in crop pixels from the top-left corner."""
    lines = (folder / "frames.tsv").read_text(encoding="utf-8").splitlines()
    assert lines[0].split("\t") == ["slot", "alt", "page", "x", "y", "w", "h", "pivot_x", "pivot_y", "ppu"], lines[0]
    pages, frames = {}, {}
    for line in lines[1:]:
        if not line.strip():
            continue
        f = line.split("\t")
        slot, alt, page, x, y, w, h = (int(v) for v in f[:7])
        px, py = float(f[7]), float(f[8])
        assert alt == 0, line
        if page not in pages:
            pages[page] = Image.open(folder / f"page{page}.png").convert("RGBA")
        img = pages[page]
        # Sprite.Create rects (PreviewArt.cs) are Unity texture rects: y runs up from the bottom of the page
        crop = img.crop((x, img.height - y - h, x + w, img.height - y))
        frames[slot] = (crop, px * w, h - py * h)
    assert sorted(frames) == list(range(256)), len(frames)
    return frames


def load_atlases():
    got = hashlib.sha256((INSTALLED / "page0.png").read_bytes()).hexdigest().upper()
    print("installed page0.png matches the install receipt:", got == INSTALLED_PAGE_SHA256)
    return {name: load_atlas(folder) for name, folder in ATLASES.items()}


def cell(frames, phase, facing):
    return frames[(phase - 1) * 8 + facing]      # phase-major, carrier.py / render_hoplite_rest.py


def box_of(cells):
    """Canvas extents around the pivot that hold every cell: (left, top, right, bottom), pivot at (0, 0)."""
    return (min(-px for _c, px, _py in cells), min(-py for _c, _px, py in cells),
            max(c.width - px for c, px, _py in cells), max(c.height - py for c, _px, py in cells))


def box_size(box, scale=1):
    return (math.ceil((box[2] - box[0]) * scale) + 2, math.ceil((box[3] - box[1]) * scale) + 2)


def paste_cell(canvas, cellv, box, origin=(0, 0), scale=1):
    crop, px, py = cellv
    big = crop if scale == 1 else crop.resize((crop.width * scale, crop.height * scale), Image.Resampling.NEAREST)
    canvas.alpha_composite(big, (origin[0] + round((-px - box[0]) * scale), origin[1] + round((-py - box[1]) * scale)))


def registered(cellv, box, scale):
    canvas = Image.new("RGBA", box_size(box, scale), BG + (255,))
    paste_cell(canvas, cellv, box, scale=scale)
    return canvas


# --------------------------------------------------------------------------- GIF output

def with_bands(image, header, footer, footer_h=26):
    """The frame between a header and a footer band. A header wider than the frame breaks at its '|'
    separators; the frame widens only if a line still does not fit."""
    f16 = font(16)
    lines = [header] if f16.getlength(header) + 12 <= image.width else [s.strip() for s in header.split("|")]
    header_h = 10 + 20 * len(lines)
    width = max(image.width, max(int(f16.getlength(line)) for line in lines) + 12)
    out = Image.new("RGB", (width, image.height + header_h + footer_h), BG)
    out.paste(image.convert("RGB"), ((width - image.width) // 2, header_h))
    d = ImageDraw.Draw(out)
    for i, line in enumerate(lines):
        d.text((6, 6 + 20 * i), line, font=f16, fill=(255, 255, 255))
    d.text((6, image.height + header_h + 4), footer, font=font(15), fill=(200, 200, 200))
    return out


def save_gif(path, frames_rgb, delays):
    picks = frames_rgb[:: max(1, len(frames_rgb) // 8)][:8]
    montage = Image.new("RGB", (picks[0].width * len(picks), picks[0].height))
    for i, f in enumerate(picks):
        montage.paste(f, (i * f.width, 0))
    palette = montage.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    pal = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames_rgb]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=list(delays), loop=0, optimize=False)
    size = path.stat().st_size
    print(f"{path.name}: {len(pal)} frames, {pal[0].width}x{pal[0].height}, {size / 1e6:.2f} MB")
    return size


def save_gif_fitting(path, frames_rgb, delays):
    """Shrink smoothly shaded clips by steps of 0.8 until the file is under the phone limit."""
    size = save_gif(path, frames_rgb, delays)
    while size > GIF_LIMIT:
        w, h = frames_rgb[0].size
        frames_rgb = [f.resize((int(w * 0.8), int(h * 0.8)), Image.Resampling.LANCZOS) for f in frames_rgb]
        size = save_gif(path, frames_rgb, delays)


# --------------------------------------------------------------------------- sprites

def game_gif(atlases, version, facing, path):
    box = box_of([cell(a, p, facing) for a in atlases.values() for p in range(1, 33)])
    seq = game_sequence()
    header = f"{LABELS[version]}  |  facing {facing} {FACING_NAMES[facing]}  |  game timing, 4x"
    frames = [with_bands(registered(cell(atlases[version], p, facing), box, SCALE), header, f"phase {p}  {sub}")
              for p, sub in seq]
    save_gif(path, frames, durations(len(seq)))


def side_by_side_gif(atlases, facing, path):
    box = box_of([cell(a, p, facing) for a in atlases.values() for p in range(1, 33)])
    w, h = box_size(box, SCALE)
    gap = 16
    seq = game_sequence()
    frames = []
    for p, sub in seq:
        pair = Image.new("RGBA", (2 * w + gap, h + 22), BG + (255,))
        d = ImageDraw.Draw(pair)
        for i, version in enumerate(("installed", "C")):
            x = i * (w + gap)
            pair.alpha_composite(registered(cell(atlases[version], p, facing), box, SCALE), (x, 22))
            d.text((x + 4, 2), LABELS[version], font=font(15), fill=TINT[version])
        frames.append(with_bands(pair, f"INSTALLED against C   facing {facing} {FACING_NAMES[facing]}   game timing, 4x",
                                 f"phase {p}  {sub}"))
    save_gif(path, frames, durations(len(seq)))


def strip(atlases, scale, blocks, path):
    """Rows: for each facing, INSTALLED above C; columns: STRIP_PHASES. `blocks` splits the facings into
    side-by-side column groups. All cells share one pivot-registered canvas."""
    box = box_of([cell(a, p, f) for a in atlases.values() for p in range(1, 33) for f in range(8)])
    cw, ch = box_size(box, scale)
    pad = 3 * scale
    label_w = 100 + 60 * scale
    title_h, head_h = 28 + 8 * scale, 18 + 6 * scale
    block_w = label_w + len(STRIP_PHASES) * (cw + pad)
    rows = max(2 * len(b) for b in blocks)
    big, small = font(14 + 4 * scale), font(10 + 3 * scale)
    title = (f"Hoplite rest, all eight facings: INSTALLED (B4) above CANDIDATE C, {scale}x nearest neighbour, "
             f"red team paint, phases {', '.join(str(p) for p in STRIP_PHASES)}")
    width = max(len(blocks) * block_w + (len(blocks) - 1) * 10 * scale, int(big.getlength(title)) + 16)
    sheet = Image.new("RGBA", (width, title_h + head_h + rows * (ch + pad) + pad), (24, 25, 27, 255))
    d = ImageDraw.Draw(sheet)
    d.text((8, 6), title, font=big, fill=(255, 255, 255))
    for bi, facings in enumerate(blocks):
        x0 = bi * (block_w + 10 * scale)
        for ci, p in enumerate(STRIP_PHASES):
            d.text((x0 + label_w + ci * (cw + pad) + 4, title_h + 2), f"phase {p}", font=small, fill=(240, 194, 100))
        for ri, facing in enumerate(facings):
            for vi, version in enumerate(("installed", "C")):
                y = title_h + head_h + (2 * ri + vi) * (ch + pad)
                d.text((x0 + 6, y + 6), f"facing {facing} {FACING_NAMES[facing]}", font=small, fill=(235, 235, 235))
                d.text((x0 + 6, y + 10 + 12 + 3 * scale), LABELS[version].split(" (")[0], font=small, fill=TINT[version])
                for ci, p in enumerate(STRIP_PHASES):
                    paste_cell(sheet, cell(atlases[version], p, facing), box,
                               origin=(x0 + label_w + ci * (cw + pad), y), scale=scale)
    sheet.convert("RGB").save(path)
    print(f"{path.name}: {sheet.width}x{sheet.height}, {path.stat().st_size / 1e6:.2f} MB")


def sprites():
    atlases = load_atlases()
    for version in ("installed", "C"):
        game_gif(atlases, version, FR, HERE / f"hoplite_rest_{version}_fr.gif")
        game_gif(atlases, version, LEFT, HERE / f"hoplite_rest_{version}_left.gif")
    side_by_side_gif(atlases, FR, HERE / "hoplite_rest_installed_vs_C.gif")
    strip(atlases, 1, [range(8)], HERE / "hoplite_rest_strip_1x.png")
    strip(atlases, 4, [range(0, 4), range(4, 8)], HERE / "hoplite_rest_strip_4x.png")


# --------------------------------------------------------------------------- Blender clips and the proof frame

def clips(frames_dir):
    metrics = json.loads((frames_dir / "metrics.json").read_text(encoding="utf-8"))
    for version in ("C", "installed"):
        pngs = [Image.open(frames_dir / version / f"3q_{i:02d}.png").convert("RGB") for i in range(1, 33)]
        header = f"{LABELS[version]}  |  3/4 view from his front-left  |  75 ms a phase, phase 32 held"
        frames = [with_bands(im, header, f"phase {i}") for i, im in enumerate(pngs, 1)]
        save_gif_fitting(HERE / f"hoplite_rest_{version}_3q.gif", frames, durations(32, hold_last_ms=900))
    proof(frames_dir, metrics, load_atlases())


def dashed_v(d, x, y0, y1, fill, dash=8):
    y = y0
    while y < y1:
        d.line([(x, y), (x, min(y + dash, y1))], fill=fill, width=2)
        y += 2 * dash


def proof(frames_dir, metrics, atlases):
    """Four columns: INSTALLED and C from his left, then INSTALLED and C from his right, each tile with
    both ankles and the shield's lowest point marked and the numbers under it; the game sprites below."""
    ph = PROOF_PHASE
    col_w, gap, margin = 300, 8, 8
    columns = [(version, view) for view in ("side_left", "side_right") for version in ("installed", "C")]
    tiles = {}
    for version, view in columns:
        s = metrics["versions"][version]["phases"][ph - 1]["screen"][view]
        im = Image.open(frames_dir / version / f"{view}_{ph:02d}.png").convert("RGB")
        d = ImageDraw.Draw(im)
        d.line([(0, s["ground"][1]), (im.width, s["ground"][1])], fill=(140, 140, 140), width=1)
        dashed_v(d, s["ankle_r"][0], 0, im.height, (165, 165, 165))
        dashed_v(d, s["ankle_l"][0], 0, im.height, (255, 255, 255))
        d.line([(s["shield_low"][0], 0), (s["shield_low"][0], im.height)], fill=(255, 150, 60), width=2)
        tiles[(version, view)] = im
    tw, th = tiles[columns[0]].size
    line_h, lines_n = 19, 8
    text_h = lines_n * line_h + 14
    box = box_of([cell(a, p, f) for a in atlases.values() for p in range(1, 33) for f in range(8)])
    cw, ch = box_size(box, SCALE)
    title_h = 78
    sprite_h = ch + 44
    sheet = Image.new("RGB", (4 * col_w + 3 * gap + 2 * margin, title_h + th + text_h + sprite_h + 24), (24, 25, 27))
    d = ImageDraw.Draw(sheet)
    d.text((margin, 6), f"Proof frame, the true side at phase {ph}: where the feet stand, and where the shield stands "
                        f"against them", font=font(20), fill=(255, 255, 255))
    d.text((margin, 34), "Workbench, motion only.  White dashes: the left ankle.  Grey dashes: the right ankle.  "
                         "Orange: the shield's lowest point.  Grey line: the ground.", font=font(14), fill=(200, 200, 200))
    d.text((margin, 54), "Left pair: seen from his left, the shield side.  Right pair: from his right.  Bottom: the game "
                         f"sprites at phase {ph}, facing 5 left and facing 1 right, 4x.", font=font(14), fill=(200, 200, 200))
    for ci, (version, view) in enumerate(columns):
        x = margin + ci * (col_w + gap)
        sheet.paste(tiles[(version, view)], (x + (col_w - tw) // 2, title_h))
        m = metrics["versions"][version]["phases"][ph - 1]
        white = (255, 255, 255)
        lines = [(LABELS[version].split(" (")[0], TINT[version]),
                 ("from his left, the shield side" if view == "side_left" else "from his right", (210, 210, 210)),
                 ("the shield's lowest point:", white),
                 (f"   {m['shield_low_ahead_of_left_ankle_m'] * 100:.0f} cm ahead of the left ankle", white),
                 (f"   {m['shield_low_left_of_left_ankle_m'] * 100:.0f} cm to the left of it", white),
                 (f"   rim {m['shield_low_above_ground_mm']:.0f} mm above the ground", white),
                 (f"feet {m['ankle_lateral_spacing_m'] * 100:.0f} cm apart sideways", white),
                 (f"left foot {m['left_ankle_ahead_of_right_m'] * 100:.0f} cm ahead of the right", white)]
        for li, (text, fill) in enumerate(lines):
            d.text((x + 4, title_h + th + 8 + li * line_h), text, font=font(14), fill=fill)
    y = title_h + th + text_h + 12
    for ci, (facing, version) in enumerate([(LEFT, "installed"), (LEFT, "C"), (1, "installed"), (1, "C")]):
        x = margin + ci * (col_w + gap)
        canvas = registered(cell(atlases[version], ph, facing), box, SCALE)
        sheet.paste(canvas.convert("RGB"), (x + (col_w - cw) // 2, y + 36))
        d.text((x + 4, y + 2), LABELS[version].split(" (")[0], font=font(14), fill=TINT[version])
        d.text((x + 4, y + 18), f"game sprite, facing {facing} {FACING_NAMES[facing]}, phase {ph}", font=font(13), fill=(210, 210, 210))
    path = HERE / "hoplite_rest_side_proof.png"
    sheet.save(path)
    print(f"{path.name}: {sheet.width}x{sheet.height}, {path.stat().st_size / 1e6:.2f} MB")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sprites")
    c = sub.add_parser("clips")
    c.add_argument("--frames", type=Path, required=True)
    args = parser.parse_args()
    if args.cmd == "sprites":
        sprites()
    else:
        clips(args.frames.resolve())


if __name__ == "__main__":
    main()
