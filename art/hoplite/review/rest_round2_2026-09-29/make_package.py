"""Assemble the round-2 Hoplite rest review package: Sol's candidate C against candidate D (options A and B).

  py -3 make_package.py --frames DIR      DIR holds render_review.py's frames and metrics.json

Outputs beside this script: the game-camera loops (facings 2 and 5, C | A | B, game timing), the
three-quarter clips, the arm-chain sheet (with the shield-hidden diagnostic views), the hand-transfer
strip, the true-side proof (wrist and elbow), the facing-2 proof (heels), and the 1x/4x strips.
Every input is read only.
"""

import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
VERSIONS = ("C", "A")                  # one option this round (the lead, 2026-09-29)
LABELS = {"C": "C (Sol, packed, not installed)", "A": "D option A", "B": "D option B"}
SHORT = {"C": "C", "A": "D-A", "B": "D-B"}
TINT = {"C": (215, 215, 215), "A": (245, 190, 105), "B": (150, 210, 255)}
FACING_NAMES = ("right-back", "right", "right-front", "front", "left-front", "left", "left-back", "back")
STRIP_PHASES = (1, 6, 8, 12, 22, 32)
TRANSFER_PHASES = (5, 6, 7, 8, 9, 10, 11, 12)
PROOF_PHASE = 22
HEEL_PHASE = 12
BG = (58, 60, 63)
GIF_LIMIT = 4.5e6


def font(size):
    try:
        return ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", size)
    except OSError:
        return ImageFont.load_default()


def game_sequence():
    """(phase, sub-state) per 75 ms entry, CARRIER_PIKEMAN.md 'Sit down and rest': sit down from entry 2
    (phase 3), rest A, rest B, stand up 12..1; phases 1-2 appear only at the end of stand up."""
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
    out = [80 if i % 2 == 0 else 70 for i in range(n)]      # 75 ms an entry; GIF delays are whole centiseconds
    if hold_last_ms:
        out[-1] = hold_last_ms
    return out


def with_bands(image, header, footer, footer_h=26):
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
    size = save_gif(path, frames_rgb, delays)
    while size > GIF_LIMIT:
        w, h = frames_rgb[0].size
        frames_rgb = [f.resize((int(w * 0.8), int(h * 0.8)), Image.Resampling.LANCZOS) for f in frames_rgb]
        size = save_gif(path, frames_rgb, delays)


class Frames:
    def __init__(self, root):
        self.root = root
        self.metrics = json.loads((root / "metrics.json").read_text(encoding="utf-8"))

    def image(self, version, view, phase):
        return Image.open(self.root / version / f"{view}_{phase:02d}.png").convert("RGB")

    def marks(self, version, view, phase):
        return self.metrics["versions"][version]["screen"][view][str(phase)]

    def numbers(self, version, phase):
        return self.metrics["versions"][version]["phases"][phase - 1]


def row_of(images, labels, gap=10, label_h=22):
    w = sum(im.width for im in images) + gap * (len(images) - 1)
    h = max(im.height for im in images) + label_h
    out = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(out)
    x = 0
    for im, (text, fill) in zip(images, labels):
        out.paste(im, (x, label_h))
        d.text((x + 4, 3), text, font=font(15), fill=fill)
        x += im.width + gap
    return out


def scale_of(fr, view):
    return fr.metrics["views"][view]["ppm"] / fr.metrics["native_ppm"]


def loops(fr):
    seq = game_sequence()
    for facing, view in ((2, "g2"), (5, "g5")):
        frames = []
        for p, sub in seq:
            row = row_of([fr.image(v, view, p) for v in VERSIONS], [(LABELS[v], TINT[v]) for v in VERSIONS])
            frames.append(with_bands(row, f"C | D-A   game camera, facing {facing} {FACING_NAMES[facing]}   game timing, "
                                          f"{scale_of(fr, view):.0f}x native", f"phase {p}  {sub}"))
        save_gif_fitting(HERE / f"hoplite_rest_C_vs_D_f{facing}.gif", frames, durations(len(seq)))
    for v in VERSIONS:
        frames = [with_bands(fr.image(v, "3q", p), f"{LABELS[v]}  |  3/4 view from his front-left  |  75 ms a phase, phase 32 held",
                             f"phase {p}") for p in range(1, 33)]
        save_gif_fitting(HERE / f"hoplite_rest_{SHORT[v].replace('-', '_')}_3q.gif", frames, durations(32, hold_last_ms=900))


def sheet(title, subtitle, rows, row_labels, col_labels, path, cell_gap=8):
    """rows: list of lists of RGB images (equal count per row); labels drawn left and above."""
    cw = max(im.width for r in rows for im in r)
    ch = max(im.height for r in rows for im in r)
    label_w, top = 150, 78
    W = label_w + len(rows[0]) * (cw + cell_gap) + 8
    H = top + len(rows) * (ch + cell_gap) + 8
    out = Image.new("RGB", (W, H), (24, 25, 27))
    d = ImageDraw.Draw(out)
    d.text((8, 6), title, font=font(20), fill=(255, 255, 255))
    d.text((8, 34), subtitle, font=font(14), fill=(200, 200, 200))
    for ci, text in enumerate(col_labels):
        d.text((label_w + ci * (cw + cell_gap) + 4, top - 22), text, font=font(14), fill=(240, 194, 100))
    for ri, (row, (label, fill)) in enumerate(zip(rows, row_labels)):
        y = top + ri * (ch + cell_gap)
        d.text((8, y + 6), label, font=font(15), fill=fill)
        for ci, im in enumerate(row):
            out.paste(im, (label_w + ci * (cw + cell_gap) + (cw - im.width) // 2, y + (ch - im.height) // 2))
    out.save(path)
    print(f"{path.name}: {out.width}x{out.height}, {path.stat().st_size / 1e6:.2f} MB")


def arm_sheets(fr):
    views = ["arm_front", "arm_side", "arm_3q", "armx_front", "armx_side", "armx_3q"]
    rows = [[fr.image(v, view, PROOF_PHASE) for view in views] for v in VERSIONS]
    sheet(f"The left arm chain at phase {PROOF_PHASE}: C above D-A",
          "Level cameras: front, true side from his left, three-quarter front-left; then the same three with the shield hidden (diagnostic). Workbench, motion only.",
          rows, [(LABELS[v], TINT[v]) for v in VERSIONS],
          ["front", "true side (left)", "3/4 front-left", "front, no shield", "side, no shield", "3/4, no shield"],
          HERE / "hoplite_rest_arm_chain.png")
    rows = [[fr.image(v, "arm_3q", p) for p in TRANSFER_PHASES] for v in VERSIONS]
    sheet("The hand's move onto the rim, phases 5 to 12: C above D-A",
          "Three-quarter front-left, consecutive phases (75 ms apart in the game). C's elbow jumps between 7 and 8; D's hand rises over the rim and comes down onto it.",
          rows, [(LABELS[v], TINT[v]) for v in VERSIONS], [f"phase {p}" for p in TRANSFER_PHASES],
          HERE / "hoplite_rest_transfer.png")


STEP_PHASES = (1, 2, 3, 4, 5, 6, 7, 8, 9)


def hand_proof(fr):
    """Close crops of the left fist on the rim, front and true side, the thumb, index and pinky knuckles ringed."""
    ph = PROOF_PHASE
    tiles, texts = [], []
    for v in [v for v in VERSIONS if v != "C"]:
        for view, where in (("hand_front", "from the front"), ("hand_side", "from his left side"), ("hand_3q", "three-quarter")):
            im = fr.image(v, view, ph)
            d = ImageDraw.Draw(im)
            s = fr.marks(v, view, ph)
            for key, col, label, rad in (("thumb", (255, 230, 60), "thumb base", 8), ("thumb_tip", (255, 230, 60), "thumb tip", 5),
                                         ("index", (255, 255, 255), "index knuckle", 7), ("pinky", (255, 150, 60), "pinky knuckle", 7),
                                         ("wrist", (120, 220, 255), "wrist", 7)):
                x, y = s[key]
                d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=col, width=3)
                d.text((x + rad + 3, y - 8), label, font=font(14), fill=col)
            n = fr.numbers(v, ph)
            tiles.append(im)
            texts.append([(f"{LABELS[v]}, {where}", TINT[v]),
                          (f"thumb base {n['thumb_base_above_pinky_mm']:.0f} mm above the pinky knuckle", (255, 255, 255)),
                          (f"index knuckle {n['index_above_pinky_mm']:.0f} mm above the pinky's", (255, 255, 255)),
                          (f"palm faces {n['palm_faces']} ({n['palm_toward_body']:+.2f} toward it)", (255, 255, 255)),
                          ("the back of the hand faces outward" if n["palm_faces"] == "the body" else "the back of the hand faces the body",
                           (255, 255, 255)),
                          (f"wrist bend {n['wrist_bend_l_deg']:.1f} deg", (255, 255, 255))])
    compose_proof(tiles, texts, f"Proof frame, the left hand on the rim at phase {ph}: thumb on top, palm to the body",
                  "Yellow: the thumb's base (large) and tip (small; in this fist the thumb folds down over the fingers). White: index knuckle. "
                  "Orange: pinky knuckle. Blue: wrist. Workbench, motion only.", HERE / "hoplite_rest_hand_proof.png")


def figure_sheet(fr):
    views = ["fig_front", "fig_side", "fig_3q", "fig_back"]
    for ph in (12, 22):
        rows = [[fr.image(v, view, ph) for view in views] for v in VERSIONS]
        sheet(f"The whole figure at phase {ph}: C above D-A",
              "Level cameras: front, true side from his left, three-quarter front-left, back. Workbench, motion only.",
              rows, [(LABELS[v], TINT[v]) for v in VERSIONS], ["front", "true side (left)", "3/4 front-left", "back"],
              HERE / f"hoplite_rest_figure_p{ph}.png")
    views = ["figx_front", "figx_side", "figx_3q", "figx_back"]
    rows = [[fr.image(v, view, 22) for view in views] for v in VERSIONS]
    sheet("The whole figure at phase 22 with the shield hidden: C above D-A",
          "The same four cameras, the shield hidden only for this render, so the legs and the left arm are unobstructed. Workbench, motion only.",
          rows, [(LABELS[v], TINT[v]) for v in VERSIONS], ["front", "true side (left)", "3/4 front-left", "back"],
          HERE / "hoplite_rest_figure_p22_no_shield.png")
    # the same rig's approved dig beside D: what its skinning does under a big left-arm move
    if (fr.root / "DIG").exists():
        rows = [[fr.image("A", view, 22) for view in views]] + [[fr.image("DIG", view, p) for view in views] for p in (4, 8, 12)]
        labels = [("D option A, phase 22", TINT["A"])] + [(f"dig (approved, in the game), phase {p}", (200, 200, 200)) for p in (4, 8, 12)]
        sheet("Skinning reference: D-A's rest against the approved dig, shield hidden",
              "The same rig, the same skinning, the same cameras. The dig is in the game since 2026-09-27 and the author accepted it; "
              "its left arm turns as far from the rig's rest as D's does.",
              rows, labels, ["front", "true side (left)", "3/4 front-left", "back"], HERE / "hoplite_rest_skinning_reference.png")
        aviews = ["armx_front", "armx_side", "armx_3q"]
        rows = [[fr.image("A", view, 22) for view in aviews]] + [[fr.image("DIG", view, p) for view in aviews] for p in (4, 8, 12)]
        sheet("Skinning reference, the left arm close: D-A's rest against the approved dig, shield hidden",
              "Level cameras on the left arm: front, true side from his left, three-quarter front-left.",
              rows, labels, ["front, no shield", "side, no shield", "3/4, no shield"], HERE / "hoplite_rest_skinning_reference_arm.png")


def step_sheet(fr):
    """The right foot's step, phases 1-9, from the game camera at facing 2 and from the three-quarter."""
    ds = [v for v in VERSIONS if v != "C"]
    rows = [[fr.image(v, view, p) for p in STEP_PHASES] for view in ("g2", "3q") for v in ds]
    labels = [(f"{LABELS[v]}, {name}", TINT[v]) for name in ("game camera, facing 2", "three-quarter") for v in ds]
    sheet("The step into the stance, phases 1 to 9, consecutive (75 ms apart in the game)",
          "The right (rear) foot: heel off at 3, swings 4-6, heel strike at 7, flat at 8; the left foot stays planted. "
          "The game camera at facing 2, then the three-quarter view.",
          rows, labels, [f"phase {p}" for p in STEP_PHASES], HERE / "hoplite_rest_step.png")


def dashed_v(d, x, y0, y1, fill, dash=8):
    y = y0
    while y < y1:
        d.line([(x, y), (x, min(y + dash, y1))], fill=fill, width=2)
        y += 2 * dash


def side_proof(fr):
    ph = PROOF_PHASE
    tiles, texts = [], []
    for v in VERSIONS:
        im = fr.image(v, "arm_side", ph)
        d = ImageDraw.Draw(im)
        s = fr.marks(v, "arm_side", ph)
        for key, col in (("shoulder", (255, 255, 255)), ("elbow", (255, 150, 60)), ("wrist", (120, 220, 255))):
            x, y = s[key]
            d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=col, width=3)
        d.line([tuple(s["shoulder"]), tuple(s["elbow"]), tuple(s["wrist"])], fill=(255, 255, 255), width=1)
        d.line([(0, s["shoulder"][1]), (im.width, s["shoulder"][1])], fill=(140, 140, 140), width=1)
        n = fr.numbers(v, ph)
        tiles.append(im)
        texts.append([(LABELS[v], TINT[v]),
                      (f"elbow {n['elbow_below_shoulder_mm']:.0f} mm below the shoulder line", (255, 255, 255)),
                      (f"elbow {n['elbow_outside_shoulder_mm']:.0f} mm outside the shoulder", (255, 255, 255)),
                      (f"wrist bend {n['wrist_bend_l_deg']:.1f} deg (grip standard 8)", (255, 255, 255)),
                      (f"elbow bend {n['elbow_bend_l_deg']:.0f} deg", (255, 255, 255))])
    compose_proof(tiles, texts, f"Proof frame, true side at phase {ph}: the wrist and the elbow",
                  "White ring: shoulder. Orange: elbow. Blue: wrist. Grey line: the shoulder's height. Workbench, motion only.",
                  HERE / "hoplite_rest_side_proof.png")


def heels_proof(fr):
    ph = HEEL_PHASE
    tiles, texts = [], []
    for v in VERSIONS:
        im = fr.image(v, "g2", ph)
        d = ImageDraw.Draw(im)
        s = fr.marks(v, "g2", ph)
        for key, col in (("heel_l", (255, 255, 255)), ("heel_r", (255, 150, 60)), ("ball_l", (255, 255, 255)), ("ball_r", (255, 150, 60))):
            x, y = s[key]
            d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=col, width=2)
        d.line([tuple(s["heel_l"]), tuple(s["ball_l"])], fill=(255, 255, 255), width=1)
        d.line([tuple(s["heel_r"]), tuple(s["ball_r"])], fill=(255, 150, 60), width=1)
        n = fr.numbers(v, ph)
        hl, hr = n["heel_l"], n["heel_r"]
        tiles.append(im)
        texts.append([(LABELS[v], TINT[v]),
                      (f"heels {abs(hl[0] - hr[0]) * 100:.0f} cm apart sideways", (255, 255, 255)),
                      (f"left heel {(hr[1] - hl[1]) * 100:.0f} cm ahead of the right", (255, 255, 255)),
                      (f"heel to heel {math.hypot(hl[0] - hr[0], hl[1] - hr[1]) * 100:.0f} cm", (255, 255, 255))])
    compose_proof(tiles, texts, f"Proof frame, the game camera at facing 2 (the one the author looked at), phase {ph}: the heels",
                  f"White: left foot (heel to ball). Orange: right foot. {scale_of(fr, 'g2'):.0f}x the native scale.",
                  HERE / "hoplite_rest_heels_proof.png")


def compose_proof(tiles, texts, title, subtitle, path):
    col_w = max(max(t.width for t in tiles) + 16, 330)
    th = max(t.height for t in tiles)
    lines = max(len(t) for t in texts)
    text_h = lines * 19 + 14
    top = 62
    out = Image.new("RGB", (len(tiles) * (col_w + 8) + 8, top + th + text_h + 8), (24, 25, 27))
    d = ImageDraw.Draw(out)
    d.text((8, 6), title, font=font(20), fill=(255, 255, 255))
    d.text((8, 34), subtitle, font=font(14), fill=(200, 200, 200))
    for i, (tile, text) in enumerate(zip(tiles, texts)):
        x = 8 + i * (col_w + 8)
        out.paste(tile, (x + (col_w - tile.width) // 2, top))
        for li, (line, fill) in enumerate(text):
            d.text((x + 4, top + th + 8 + li * 19), line, font=font(14), fill=fill)
    out.save(path)
    print(f"{path.name}: {out.width}x{out.height}, {path.stat().st_size / 1e6:.2f} MB")


def strips(fr):
    size = fr.metrics["views"]["n_g0"]["size"]
    for scale, blocks, name in ((1, [range(8)], "hoplite_rest_strip_1x.png"), (4, [range(0, 4), range(4, 8)], "hoplite_rest_strip_4x.png")):
        cw, ch = size[0] * scale + 2, size[1] * scale + 2
        pad, label_w = 3 * scale, 100 + 60 * scale
        title_h, head_h = 28 + 8 * scale, 18 + 6 * scale
        big, small = font(14 + 4 * scale), font(10 + 3 * scale)
        block_w = label_w + len(STRIP_PHASES) * (cw + pad)
        rows = max(len(VERSIONS) * len(b) for b in blocks)
        title = (f"Hoplite rest, all eight facings: C above D-A, the game camera at native scale, {scale}x nearest "
                 f"neighbour, phases {', '.join(str(p) for p in STRIP_PHASES)} (Workbench renders, not sprites)")
        width = max(len(blocks) * block_w + (len(blocks) - 1) * 10 * scale, int(big.getlength(title)) + 16)
        out = Image.new("RGB", (width, title_h + head_h + rows * (ch + pad) + pad), (24, 25, 27))
        d = ImageDraw.Draw(out)
        d.text((8, 6), title, font=big, fill=(255, 255, 255))
        for bi, facings in enumerate(blocks):
            x0 = bi * (block_w + 10 * scale)
            for ci, p in enumerate(STRIP_PHASES):
                d.text((x0 + label_w + ci * (cw + pad) + 4, title_h + 2), f"phase {p}", font=small, fill=(240, 194, 100))
            for ri, facing in enumerate(facings):
                for vi, v in enumerate(("C", "A", "B")):
                    y = title_h + head_h + (len(VERSIONS) * ri + vi) * (ch + pad)
                    d.text((x0 + 6, y + 6), f"facing {facing} {FACING_NAMES[facing]}", font=small, fill=(235, 235, 235))
                    d.text((x0 + 6, y + 10 + 12 + 3 * scale), SHORT[v], font=small, fill=TINT[v])
                    for ci, p in enumerate(STRIP_PHASES):
                        im = fr.image(v, f"n_g{facing}", p)
                        if scale != 1:
                            im = im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)
                        out.paste(im, (x0 + label_w + ci * (cw + pad) + 1, y + 1))
        out.save(HERE / name)
        print(f"{name}: {out.width}x{out.height}, {(HERE / name).stat().st_size / 1e6:.2f} MB")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--only", nargs="*", default=None)
    args = parser.parse_args()
    fr = Frames(args.frames.resolve())
    steps = {"loops": loops, "arm": arm_sheets, "hand": hand_proof, "figure": figure_sheet, "step": step_sheet,
             "side": side_proof, "heels": heels_proof, "strips": strips}
    for name, fn in steps.items():
        if not args.only or name in args.only:
            fn(fr)


if __name__ == "__main__":
    main()
