"""The sword attacks' review (melee_review.py's renders, now and new): review/sword_attacks_now_new_sheet.png and
review/sword_attacks_now_new_game_timing_40fps.mp4.

The sheet: for each attack, per facing (front, his right, his left, back), a row now and a row new of its 16 phases at
game scale shown 2x, the contact phase (the hit sound) boxed; the largest steps in the captions. The movie: the four
facings side by side, now above new, at the game's melee timing (4 updates of 40 per second a phase) in the order the
game plays them (CARRIER_SKIRMISHER.md: variant A, then B twice, repeating), twice round; a bar marks the contact.

  py -3 art/vanguard/gear/compose_melee.py
"""
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WORK = HERE.parent / "_work" / "melee"
REVIEW = HERE.parent / "review"
FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
BIG = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 26)
SMALL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
BG, PAPER, INK, SOFT, MARK = (34, 37, 42), (118, 122, 128), (236, 232, 221), (205, 200, 190), (242, 196, 92)
FACING_NAMES = {3: "front", 1: "his right", 5: "his left", 7: "back"}
ATTACKS = (("thrust", "The thrust (variant A, phases 1-16)", 12),
           ("swing", "The swing (variant B, phases 17-32)", 28))
ORDER = ("thrust", "swing", "swing") * 2
PHASE_UPDATES, FPS = 4, 40


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def boxes(reports):
    """Per facing, the union of the frames' alpha boxes over both sides (one framing)."""
    out = {}
    for rep in reports.values():
        for key, path in rep["paths"].items():
            facing = int(key.split("_")[1])
            with Image.open(REPO / path) as im:
                bb = im.getchannel("A").getbbox()
            if bb:
                a = out.get(facing, bb)
                out[facing] = (min(a[0], bb[0]), min(a[1], bb[1]), max(a[2], bb[2]), max(a[3], bb[3]))
    return {k: (max(0, b[0] - 4), max(0, b[1] - 4), b[2] + 4, b[3] + 4) for k, b in out.items()}


def cell(path, box, scale):
    with Image.open(REPO / path) as src:
        im = src.convert("RGBA").crop(box)
    back = Image.new("RGBA", im.size, PAPER + (255,))
    back.alpha_composite(im)
    return back.convert("RGB").resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)


def _aside(path):
    if path.exists():
        n = 1
        while path.with_name(path.name + f".bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(path.name + f".bak.v{n}"))


def _steps(rep, attack, first):
    steps = rep["attacks"][attack]["steps_deg"]
    top = sorted(range(len(steps)), key=lambda i: -steps[i])[:3]
    return ", ".join(f"{first + i}>{first + i + 1} {steps[i]:.0f}" for i in sorted(top))


def sheet(reports, frame_boxes):
    scale, pad = 2, 6
    blocks = []
    for attack, caption, contact in ATTACKS:
        first = reports["new"]["attacks"][attack]["phases"][0]
        rows = []
        for facing in reports["new"]["facings"]:
            for side in ("now", "new"):
                cells = [(p, cell(reports[side]["paths"][f"{p}_{facing}"], frame_boxes[facing], scale))
                         for p in range(first, first + 16)]
                rows.append((f"{side}, {FACING_NAMES[facing]}", cells))
        text = (f"{caption}; the hit at {contact} (boxed). Largest steps between phases (deg): now "
                f"{_steps(reports['now'], attack, first)}; new {_steps(reports['new'], attack, first)}")
        blocks.append((text, rows, contact))
    width = max(pad + 150 + sum(im.width + pad for _p, im in cells) + pad
                for _t, rows, _c in blocks for _l, cells in rows)
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    title = "Vanguard: the sword attacks now and new (look 2), game scale shown 2x, in Cycles as the game renders"
    width = max(width, int(probe.textlength(title, font=BIG)) + 2 * pad,
                max(int(probe.textlength(t, font=FONT)) for t, _r, _c in blocks) + 2 * pad)
    height = 56 + sum(34 + sum(max(im.height for _p, im in cells) + 24 for _l, cells in rows) + 16
                      for _t, rows, _c in blocks)
    out = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(out)
    d.text((pad, 12), title, font=BIG, fill=INK)
    y = 56
    for text, rows, contact in blocks:
        d.text((pad, y), text, font=FONT, fill=INK)
        y += 34
        for label, cells in rows:
            d.text((pad, y + 4), label, font=SMALL, fill=SOFT)
            x = pad + 150
            h = max(im.height for _p, im in cells)
            for p, im in cells:
                if p == contact:
                    d.rectangle((x - 3, y - 3, x + im.width + 2, y + h + 2), outline=MARK, width=3)
                out.paste(im, (x, y + h - im.height))
                d.text((x, y + h + 2), str(p), font=SMALL, fill=MARK if p == contact else SOFT)
                x += im.width + pad
            y += h + 24
        y += 16
    path = REVIEW / "sword_attacks_now_new_sheet.png"
    _aside(path)
    out.save(path)
    return path, out.size


def movie(reports, frame_boxes):
    """The four facings side by side, now above new, at the game's melee timing; a bar marks the contact."""
    frames_dir = WORK / "movie"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scale = 2
    facings = reports["new"]["facings"]
    plan = []
    for attack in ORDER:
        first = reports["new"]["attacks"][attack]["phases"][0]
        contact = dict((a, k) for a, _c, k in ATTACKS)[attack]
        plan += [(attack, p, p == contact) for p in range(first, first + 16)]
    lines = []
    for i, (attack, p, hit) in enumerate(plan):
        rows = [(side, [cell(reports[side]["paths"][f"{p}_{f}"], frame_boxes[f], scale) for f in facings])
                for side in ("now", "new")]
        w = 70 + sum(im.width for im in rows[0][1]) + 10 * (len(facings) + 1)
        h = 44 + sum(max(im.height for im in cells) + 10 for _s, cells in rows)
        frame = Image.new("RGB", (w + w % 2, h + h % 2), BG)
        d = ImageDraw.Draw(frame)
        d.text((10, 10), f"the {attack}, phase {p}" + ("  (the hit)" if hit else ""), font=FONT,
               fill=MARK if hit else INK)
        if hit:
            d.rectangle((0, 0, frame.width, 5), fill=MARK)
        y = 40
        for side, cells in rows:
            d.text((10, y + 6), side, font=FONT, fill=SOFT)
            x = 70
            for im in cells:
                frame.paste(im, (x, y))
                x += im.width + 10
            y += max(im.height for im in cells) + 10
        path = frames_dir / f"f{i:04d}.png"
        frame.save(path)
        lines.append(f"file '{path.as_posix()}'\nduration {PHASE_UPDATES / FPS}")
    lines.append(f"file '{(frames_dir / f'f{len(plan) - 1:04d}.png').as_posix()}'")
    listing = frames_dir / "list.txt"
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out = REVIEW / "sword_attacks_now_new_game_timing_40fps.mp4"
    _aside(out)
    size = max(Image.open(frames_dir / f"f{i:04d}.png").size for i in range(len(plan)))
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-vf", f"pad={size[0]}:{size[1]}:0:0:color=0x22252a,fps={FPS}", "-pix_fmt", "yuv420p",
                    "-c:v", "libx264", "-crf", "18", str(out)], check=True)
    return out, len(plan)


def main():
    reports = {side: json.loads((WORK / f"{side}.json").read_text(encoding="utf-8")) for side in ("now", "new")}
    frame_boxes = boxes(reports)
    path, size = sheet(reports, frame_boxes)
    print(path, size)
    mp4, phases = movie(reports, frame_boxes)
    print(mp4, phases, "phases,", phases * PHASE_UPDATES, "frames at", FPS, "fps")


if __name__ == "__main__":
    main()
