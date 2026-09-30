"""Assemble the round-5 Hoplite rest review package: Sol's candidate C against candidate D3.

  py -3 make_package.py --frames DIR [--cycles DIR]
      DIR holds render_review.py's frames and metrics.json; --cycles holds render_cycles_proof.py's frames

Outputs beside this script: the game-camera loops (facings 2 and 5, C | D3, game timing), the three-quarter
clips (front-left, and D3 from the reference angle), the unbend sheet (phases 2-12, the elbow and wrist numbers
on every tile), the arm-chain sheet, the hand proof (the open hand on the rim), the reference-angle proof
frame, the whole-figure sheets with and without the shield, the step sheet, the true-side and heel proofs,
the 1x/4x strips, and the Cycles proof sheets (the atlas path, team-tinted). Every input is read only.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
VERSIONS = ("C", "D3")
LABELS = {"C": "C (Sol, packed, not installed)", "D3": "D3 (shield upright in front of the leg, hand on the rim, C's stance)"}
SHORT = {"C": "C", "D3": "D3"}
TINT = {"C": (215, 215, 215), "D3": (245, 190, 105)}
FACING_NAMES = ("right-back", "right", "right-front", "front", "left-front", "left", "left-back", "back")
STRIP_PHASES = (1, 6, 8, 12, 22, 32)
TRANSFER_PHASES = (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)
STEP_PHASES = (1, 2, 3, 4, 5, 6, 7, 8, 9)
PROOF_PHASE = 22
HEEL_PHASE = 12
BG = (58, 60, 63)
GIF_LIMIT = 4.5e6
# the game's tint (make_preview.py's convention): RGB x (1 - R/255 + R/255 x team), on the sprite-sheet ground colour
TEAM_RED = np.array((220, 57, 46), dtype=np.float64) / 255.0
TEAM_BLUE = np.array((70, 123, 220), dtype=np.float64) / 255.0
GROUND_BG = (102, 95, 84)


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


def annotate(im, lines, size=13):
    """Small text at the tile's top-left, outlined for legibility."""
    d = ImageDraw.Draw(im)
    f = font(size)
    for i, (text, fill) in enumerate(lines):
        x, y = 4, 3 + i * (size + 3)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            d.text((x + dx, y + dy), text, font=f, fill=(0, 0, 0))
        d.text((x, y), text, font=f, fill=fill)
    return im


def loops(fr):
    seq = game_sequence()
    for facing, view in ((2, "g2"), (5, "g5")):
        frames = []
        for p, sub in seq:
            row = row_of([fr.image(v, view, p) for v in VERSIONS], [(LABELS[v], TINT[v]) for v in VERSIONS])
            frames.append(with_bands(row, f"C | D3   game camera, facing {facing} {FACING_NAMES[facing]}   game timing, "
                                          f"{scale_of(fr, view):.0f}x native", f"phase {p}  {sub}"))
        save_gif_fitting(HERE / f"hoplite_rest_C_vs_D3_f{facing}.gif", frames, durations(len(seq)))
    for v in VERSIONS:
        frames = [with_bands(fr.image(v, "3q", p), f"{LABELS[v]}  |  3/4 view from his front-left  |  75 ms a phase, phase 32 held",
                             f"phase {p}") for p in range(1, 33)]
        save_gif_fitting(HERE / f"hoplite_rest_{v}_3q.gif", frames, durations(32, hold_last_ms=900))
    frames = [with_bands(fr.image("D3", "3qr", p), "D3  |  3/4 view from his front-right (the reference photo's angle)  |  75 ms a phase, phase 32 held",
                         f"phase {p}") for p in range(1, 33)]
    save_gif_fitting(HERE / "hoplite_rest_D3_3q_reference_angle.gif", frames, durations(32, hold_last_ms=900))


def sheet(title, subtitle, rows, row_labels, col_labels, path, cell_gap=8, label_w=150):
    """rows: list of lists of RGB images (equal count per row); labels drawn left and above."""
    cw = max(im.width for r in rows for im in r)
    ch = max(im.height for r in rows for im in r)
    top = 78
    W = label_w + len(rows[0]) * (cw + cell_gap) + 8
    H = top + len(rows) * (ch + cell_gap) + 8
    out = Image.new("RGB", (max(W, int(font(20).getlength(title)) + 16, int(font(14).getlength(subtitle)) + 16), H), (24, 25, 27))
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
    sheet(f"The left arm chain at phase {PROOF_PHASE}: C above D3",
          "Level cameras: front, true side from his left, three-quarter front-left; then the same three with the shield hidden (diagnostic). Workbench, motion only.",
          rows, [(LABELS[v], TINT[v]) for v in VERSIONS],
          ["front", "true side (left)", "3/4 front-left", "front, no shield", "side, no shield", "3/4, no shield"],
          HERE / "hoplite_rest_arm_chain.png")
    rows = []
    for v in VERSIONS:
        row = []
        for p in TRANSFER_PHASES:
            n = fr.numbers(v, p)
            row.append(annotate(fr.image(v, "arm_3q", p), [(f"elbow bend {n['elbow_bend_l_deg']:.0f}", (255, 255, 255)),
                                                            (f"wrist {n['wrist_anatomical_deg']:.0f}", (255, 255, 255)),
                                                            (f"elbow {-n['elbow_behind_shoulder_mm']:.0f} mm ahead", (200, 200, 200))]))
        rows.append(row)
    sheet("The move onto the rim, phases 2 to 12, phase by phase: C above D3",
          "Three-quarter front-left, consecutive phases (75 ms apart in the game). On every tile: the elbow's bend (0 = straight), the wrist's bend "
          "(the hand's line against the forearm's, 0 = straight; this rig's carry holds it cocked 118), the elbow ahead of the shoulder line (negative = behind).",
          rows, [(LABELS[v], TINT[v]) for v in VERSIONS], [f"phase {p}" for p in TRANSFER_PHASES],
          HERE / "hoplite_rest_transfer.png")


def hand_proof(fr):
    """Close crops of the open left hand on the rim: front, true side, three-quarter and from above."""
    ph = PROOF_PHASE
    tiles, texts = [], []
    for v in [v for v in VERSIONS if v != "C"]:
        for view, where in (("hand_front", "from the front"), ("hand_side", "from his left side"), ("hand_3q", "three-quarter"), ("hand_top", "from above")):
            im = fr.image(v, view, ph)
            d = ImageDraw.Draw(im)
            s = fr.marks(v, view, ph)
            for key, col, label, rad in (("thumb", (255, 230, 60), "thumb base", 8), ("thumb_tip", (255, 230, 60), "thumb tip", 5),
                                         ("index", (255, 255, 255), "index knuckle", 7), ("pinky", (255, 150, 60), "pinky knuckle", 7),
                                         ("middle_tip", (120, 255, 120), "middle fingertip", 5), ("wrist", (120, 220, 255), "wrist", 7)):
                x, y = s[key]
                d.ellipse([x - rad, y - rad, x + rad, y + rad], outline=col, width=3)
                d.text((x + rad + 3, y - 8), label, font=font(14), fill=col)
            n = fr.numbers(v, ph)
            tiles.append(im)
            texts.append([(f"{LABELS[v]}, {where}", TINT[v]),
                          (f"palm faces {n['palm_faces']} ({n['palm_down']:+.2f} of straight down)", (255, 255, 255)),
                          (f"wrist bend {n['wrist_anatomical_deg']:.1f} deg (hand's line vs forearm's)", (255, 255, 255)),
                          (f"wrist {n['wrist_above_shield_top_mm']:.0f} mm above the rim's top point", (255, 255, 255)),
                          (f"middle fingertip {n['middle_tip_ahead_of_shield_top_mm']:.0f} mm over the front, {n['middle_tip_below_wrist_mm']:.0f} mm below the wrist", (255, 255, 255)),
                          (f"hand to board: {n['hand_board_nearest_mm']:.1f} mm at the closest, {n['hand_vertices_touching']} vertices within 3 mm", (255, 255, 255)),
                          (f"  palm {n['palm_board_nearest_mm']:.1f} mm, fingers {n['fingers_board_nearest_mm']:.1f} mm; wrist {n['wrist_behind_shield_top_mm']:.0f} mm behind the rim", (255, 255, 255)),
                          (f"elbow bend {n['elbow_bend_l_deg']:.0f} deg", (255, 255, 255))])
    compose_proof(tiles, texts, f"Proof frame, the left hand on the rim at phase {ph}: palm down, fingers curled over the front edge",
                  "Yellow: the thumb's base (large) and tip (small). White: index knuckle. Orange: pinky knuckle. Green: middle fingertip. Blue: wrist. Workbench, motion only.",
                  HERE / "hoplite_rest_hand_proof.png")


def shield_side_proof(fr):
    """The shield's angle at rest: the true side, the board's top-to-foot line against the vertical, the numbers."""
    ph = PROOF_PHASE
    tiles, texts = [], []
    for v in VERSIONS:
        im = fr.image(v, "fig_side", ph)
        d = ImageDraw.Draw(im)
        s = fr.marks(v, "fig_side", ph)
        top, low = s["shield_top"], s["shield_low"]
        d.line([tuple(low), (low[0], top[1] - 20)], fill=(140, 140, 140), width=1)                      # the vertical through its foot
        d.line([tuple(low), tuple(top)], fill=(120, 255, 120), width=2)
        for key, col in (("shield_top", (120, 255, 120)), ("shield_low", (120, 255, 120)), ("wrist", (120, 220, 255)), ("elbow", (255, 150, 60))):
            x, y = s[key]
            d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=col, width=3)
        n = fr.numbers(v, ph)
        tiles.append(im)
        texts.append([(LABELS[v], TINT[v]),
                      (f"board leaning back {n['shield_lean_back_deg']:.1f} deg (its top behind its foot)", (255, 255, 255)),
                      (f"rim's top point {n['shield_top'][2]:.3f} m up, its foot {n['shield_low'][2] * 1000:.0f} mm up", (255, 255, 255)),
                      (f"wrist {n['wrist_above_shield_top_mm']:.0f} mm above and {n['wrist_behind_shield_top_mm']:.0f} mm behind the rim's top point", (255, 255, 255)),
                      (f"hand to board {n['hand_board_nearest_mm']:.1f} mm at the closest", (255, 255, 255))])
    compose_proof(tiles, texts, f"Proof frame, true side from his left at phase {ph}: the shield's angle",
                  "Green: the board's top point and its foot on the ground, joined; grey: the vertical through its foot. Blue: wrist. Orange: elbow. Workbench, motion only.",
                  HERE / "hoplite_rest_shield_side_proof.png")


def figure_sheet(fr):
    views = ["fig_front", "fig_side", "fig_3q", "fig_ref", "fig_back"]
    cols = ["front", "true side (left)", "3/4 front-left", "3/4 front-right (reference angle)", "back"]
    for ph in (12, 22):
        rows = [[fr.image(v, view, ph) for view in views] for v in VERSIONS]
        sheet(f"The whole figure at phase {ph}: C above D3",
              "Level cameras: front, true side from his left, three-quarter front-left, three-quarter front-right (the reference photo's angle), back. Workbench, motion only.",
              rows, [(LABELS[v], TINT[v]) for v in VERSIONS], cols, HERE / f"hoplite_rest_figure_p{ph}.png")
    xviews = ["figx_front", "figx_side", "figx_3q", "figx_ref", "figx_back"]
    rows = [[fr.image(v, view, 22) for view in xviews] for v in VERSIONS]
    sheet("The whole figure at phase 22 with the shield hidden: C above D3",
          "The same five cameras, the shield hidden only for this render, so the legs and the left arm are unobstructed. Workbench, motion only.",
          rows, [(LABELS[v], TINT[v]) for v in VERSIONS], cols, HERE / "hoplite_rest_figure_p22_no_shield.png")
    # the same rig's approved dig beside D3: what its skinning does under a big left-arm move
    if (fr.root / "DIG").exists():
        dviews = ["figx_front", "figx_side", "figx_3q", "figx_back"]
        rows = [[fr.image("D3", view, 22) for view in dviews]] + [[fr.image("DIG", view, p) for view in dviews] for p in (4, 8, 12)]
        labels = [("D3, phase 22", TINT["D3"])] + [(f"dig (approved, in the game), phase {p}", (200, 200, 200)) for p in (4, 8, 12)]
        sheet("Skinning reference: D3's rest against the approved dig, shield hidden",
              "The same rig, the same skinning, the same cameras. The dig is in the game since 2026-09-27 and the author accepted it; "
              "its left arm turns as far from the rig's rest as D3's does.",
              rows, labels, ["front", "true side (left)", "3/4 front-left", "back"], HERE / "hoplite_rest_skinning_reference.png")
        aviews = ["armx_front", "armx_side", "armx_3q"]
        rows = [[fr.image("D3", view, 22) for view in aviews]] + [[fr.image("DIG", view, p) for view in aviews] for p in (4, 8, 12)]
        sheet("Skinning reference, the left arm close: D3's rest against the approved dig, shield hidden",
              "Level cameras on the left arm: front, true side from his left, three-quarter front-left.",
              rows, labels, ["front, no shield", "side, no shield", "3/4, no shield"], HERE / "hoplite_rest_skinning_reference_arm.png")


def reference_proof(fr):
    """The proof frame at the reference photo's angle: the whole figure from his front-right, the arm chain marked."""
    ph = PROOF_PHASE
    tiles, texts = [], []
    for v in VERSIONS:
        im = fr.image(v, "fig_ref", ph)
        d = ImageDraw.Draw(im)
        s = fr.marks(v, "fig_ref", ph)
        for key, col in (("shoulder", (255, 255, 255)), ("elbow", (255, 150, 60)), ("wrist", (120, 220, 255)), ("shield_top", (120, 255, 120))):
            x, y = s[key]
            d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=col, width=3)
        d.line([tuple(s["shoulder"]), tuple(s["elbow"]), tuple(s["wrist"])], fill=(255, 255, 255), width=1)
        n = fr.numbers(v, ph)
        tiles.append(im)
        texts.append([(LABELS[v], TINT[v]),
                      (f"elbow bend {n['elbow_bend_l_deg']:.0f} deg (0 = straight)", (255, 255, 255)),
                      (f"elbow {n['elbow_below_shoulder_mm']:.0f} mm below the shoulder,", (255, 255, 255)),
                      (f"  {n['elbow_outside_shoulder_mm']:.0f} mm outside it, {-n['elbow_behind_shoulder_mm']:.0f} mm ahead of it", (255, 255, 255)),
                      (f"wrist bend {n['wrist_anatomical_deg']:.0f} deg, {n['wrist_above_shield_top_mm']:.0f} mm above the rim", (255, 255, 255)),
                      (f"rim's top point {n['shield_top'][2]:.3f} m up, shoulder {n['shoulder'][2]:.3f} m", (255, 255, 255)),
                      (f"palm faces {n['palm_faces']}", (255, 255, 255))])
    compose_proof(tiles, texts, f"Proof frame at the reference photo's angle (three-quarter from his front-right), phase {ph}",
                  "White ring: shoulder. Orange: elbow. Blue: wrist. Green: the rim's top point. Workbench, motion only; the Cycles proof sheets show the atlas look.",
                  HERE / "hoplite_rest_reference_angle_proof.png")


def step_sheet(fr):
    """The right foot's step, phases 1-9, from the game camera at facing 2 and from the three-quarter."""
    ds = [v for v in VERSIONS if v != "C"]
    rows = [[fr.image(v, view, p) for p in STEP_PHASES] for view in ("g2", "3q") for v in ds]
    labels = [(f"{SHORT[v]}, {name}", TINT[v]) for name in ("game camera, facing 2", "three-quarter") for v in ds]
    sheet("The step into the stance, phases 1 to 9, consecutive (75 ms apart in the game)",
          "The right (rear) foot: heel off at 3, swings 4-6, heel strike at 7, flat at 8; the left foot stays planted. "
          "The game camera at facing 2, then the three-quarter view.",
          rows, labels, [f"phase {p}" for p in STEP_PHASES], HERE / "hoplite_rest_step.png")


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
                      (f"elbow {n['elbow_outside_shoulder_mm']:.0f} mm outside, {-n['elbow_behind_shoulder_mm']:.0f} mm ahead of the shoulder", (255, 255, 255)),
                      (f"wrist bend {n['wrist_anatomical_deg']:.1f} deg (hand's line vs forearm's)", (255, 255, 255)),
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
    compose_proof(tiles, texts, f"Proof frame, the game camera at facing 2, phase {ph}: the heels",
                  f"White: left foot (heel to ball). Orange: right foot. {scale_of(fr, 'g2'):.0f}x the native scale.",
                  HERE / "hoplite_rest_heels_proof.png")


def compose_proof(tiles, texts, title, subtitle, path):
    col_w = max(max(t.width for t in tiles) + 16, 330, max(int(font(14).getlength(line)) + 12 for text in texts for line, _f in text))
    th = max(t.height for t in tiles)
    lines = max(len(t) for t in texts)
    text_h = lines * 19 + 14
    top = 62
    out = Image.new("RGB", (max(len(tiles) * (col_w + 8) + 8, int(font(14).getlength(subtitle)) + 16), top + th + text_h + 8), (24, 25, 27))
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
        title = (f"Hoplite rest, all eight facings: C above D3, the game camera at native scale, {scale}x nearest "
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
                for vi, v in enumerate(VERSIONS):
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


# --------------------------------------------------------------------------- the Cycles proof (the atlas path)

def tinted(beauty, mask, team):
    """The game's tint on a raw atlas frame: RGB x (1 - R/255 + R/255 x team) with the raw mask's R, over the ground colour."""
    src = np.asarray(beauty.convert("RGBA"), dtype=np.float64)
    amt = np.asarray(mask.convert("RGBA"), dtype=np.float64)[:, :, 0:1] / 255.0
    src[:, :, :3] = np.rint(src[:, :, :3] * (1.0 - amt + amt * team))
    im = Image.fromarray(src.astype(np.uint8), "RGBA")
    tile = Image.new("RGBA", im.size, GROUND_BG + (255,))
    tile.alpha_composite(im)
    return tile.convert("RGB")


def cycles_sheets(cycles_dir):
    proof = json.loads((cycles_dir / "proof.json").read_text(encoding="utf-8"))
    frames = proof["frames"]
    versions = [v for v in VERSIONS if any(f["version"] == v for f in frames)]
    facings = sorted({f["facing"] for f in frames})
    phase = frames[0]["phase"]
    # one crop window per facing over every version (the atlas canvas is 384 x 384 with the pivot fixed)
    windows = {}
    for facing in facings:
        boxes = [Image.open(cycles_dir / f"{f['key']}.png").convert("RGBA").getbbox() for f in frames if f["facing"] == facing]
        x0, y0 = min(b[0] for b in boxes) - 6, min(b[1] for b in boxes) - 6
        x1, y1 = max(b[2] for b in boxes) + 6, max(b[3] for b in boxes) + 6
        windows[facing] = (max(0, x0), max(0, y0), x1, y1)
    regions = "; ".join(f"{r['object']}: {r.get('material') or 'group ' + r.get('vertex_group', '?')}"
                        + (f" ({r['faces']} faces)" if "faces" in r else "") for r in proof["team_colour"]["regions"])
    helmet = proof.get("helmet_material_override")
    lighting = proof["lighting"]
    for scale in (1, 4):
        rows, row_labels = [], []
        for v in versions:
            for facing in facings:
                rec = next(f for f in frames if f["version"] == v and f["facing"] == facing)
                beauty = Image.open(cycles_dir / f"{rec['key']}.png")
                mask = Image.open(cycles_dir / f"{rec['key']}_raw_m.png")
                w = windows[facing]
                red = tinted(beauty, mask, TEAM_RED).crop(w)
                blue = tinted(beauty, mask, TEAM_BLUE).crop(w)
                raw = Image.new("RGB", beauty.size, GROUND_BG)
                raw.paste(beauty.convert("RGBA"), (0, 0), beauty.convert("RGBA"))
                raw = raw.crop(w)
                m = Image.fromarray(np.asarray(mask.convert("RGBA"))[:, :, 0], "L").convert("RGB").crop(w)
                tiles = [raw, red, blue, m]
                if scale != 1:
                    tiles = [t.resize((t.width * scale, t.height * scale), Image.Resampling.NEAREST) for t in tiles]
                rows.append(tiles)
                row_labels.append((f"{SHORT[v]}, facing {facing} {FACING_NAMES[facing]}", TINT[v]))
        title = (f"Cycles proof through the atlas path, phase {phase}, {scale}x{' nearest neighbour' if scale != 1 else ' (one image pixel per sprite pixel)'}: "
                 f"{proof['config'].split('/')[-1]}, lighting {lighting['preset']}, {proof['render']['samples']} samples")
        subtitle = (f"Raw beauty (no team tint) | red team | blue team | mask R (the team region). The tint is the game's: RGB x (1 - R + R x team). "
                    f"No ground shadow here (finish_sprites adds it). Team regions: {regions}. "
                    f"Helmet material: {'candidate override ' + json.dumps(helmet['after']) if helmet else 'the model file as it is (no override in this config)'}.")
        sheet(title, subtitle, rows, row_labels, ["raw beauty", "red team", "blue team", "mask R"],
              HERE / f"hoplite_rest_cycles_proof_{scale}x.png", label_w=190)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--cycles", type=Path, default=None)
    parser.add_argument("--only", nargs="*", default=None)
    args = parser.parse_args()
    fr = Frames(args.frames.resolve())
    steps = {"loops": loops, "arm": arm_sheets, "hand": hand_proof, "figure": figure_sheet, "reference": reference_proof,
             "shield_side": shield_side_proof, "side": side_proof, "strips": strips}     # no step sheet, no heel proof: the stance is C's
    for name, fn in steps.items():
        if not args.only or name in args.only:
            fn(fr)
    if args.cycles and (not args.only or "cycles" in args.only):
        cycles_sheets(args.cycles.resolve())


if __name__ == "__main__":
    main()
