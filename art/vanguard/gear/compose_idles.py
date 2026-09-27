"""The relaxed idles' review (idles_review.py's renders): review/idles_relaxed_sheet.png and
review/idles_relaxed_game_timing_40fps.mp4.

The sheet: for each action, a row per facing (front, his right, his left, back) of its phases at game scale shown 3x
(the 33-phase clips every other phase), each row ending on loop B's first pose so the seam shows; the seam angles
and the largest step between phases in the captions. The movie: the four facings side by side at the game's idle
timing (5 updates of 40 per second a phase): in the javelin kit loop B twice, the spin, loop B; in the sword kit loop
B twice, the glance, loop B, the swing, loop B twice; a bar across the top marks each seam's phase.

  py -3 art/vanguard/gear/compose_idles.py
"""
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WORK = HERE.parent / "_work" / "idles"
REVIEW = HERE.parent / "review"
FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
BIG = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 26)
SMALL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 16)
BG, PAPER, INK, SOFT, SEAM = (34, 37, 42), (118, 122, 128), (236, 232, 221), (205, 200, 190), (242, 196, 92)
FACING_NAMES = {3: "front", 1: "his right", 5: "his left", 7: "back"}
ACTIONS = (("Vanguard_Idle_Javelin_Relaxed", "Javelin kit, loop B (phases 17-32): relaxed, the ready javelin upright at his side"),
           ("Vanguard_Idle_Javelin_Spin", "Javelin kit, clip: the javelin spin"),
           ("Vanguard_Idle_Sword_Relaxed", "Sword kit, loop B (phases 17-32): relaxed, the sword pointed down at his side"),
           ("Vanguard_Idle_Sword_Glance", "Sword kit, clip: a glance at the sword"),
           ("Vanguard_Idle_Sword_Swing", "Sword kit, clip: a practice swing"))
PHASE_UPDATES, FPS = 5, 40


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def load(name):
    return json.loads((WORK / f"{name}.json").read_text(encoding="utf-8"))


def boxes(reports):
    """Per facing, the union of the frames' alpha boxes over every action of the same kit (one framing)."""
    out = {}
    for rep in reports.values():
        for key, path in rep["paths"].items():
            facing = int(key.split("_")[1])
            with Image.open(REPO / path) as im:
                bb = im.getchannel("A").getbbox()
            if bb:
                k = (rep["kit"], facing)
                a = out.get(k, bb)
                out[k] = (min(a[0], bb[0]), min(a[1], bb[1]), max(a[2], bb[2]), max(a[3], bb[3]))
    return {k: (max(0, b[0] - 4), max(0, b[1] - 4), b[2] + 4, b[3] + 4) for k, b in out.items()}


def cell(path, box, scale):
    with Image.open(REPO / path) as src:
        im = src.convert("RGBA").crop(box)
    back = Image.new("RGBA", im.size, PAPER + (255,))
    back.alpha_composite(im)
    return back.convert("RGB").resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)


def sheet(reports, frame_boxes):
    scale, pad = 3, 8
    blocks = []
    for name, caption in ACTIONS:
        rep = reports[name]
        n = rep["frames"]
        phases = list(range(1, n)) if n <= 17 else list(range(1, n, 2))
        loop_b = reports[f"Vanguard_Idle_{rep['kit'].capitalize()}_Relaxed"]
        rows = []
        for facing in rep["facings"]:
            box = frame_boxes[(rep["kit"], facing)]
            cells = [(str(p), cell(rep["paths"][f"{p}_{facing}"], box, scale)) for p in phases]
            cells.append(("seam: loop B's first", cell(loop_b["paths"][f"1_{facing}"], box, scale)))
            rows.append((FACING_NAMES[facing], cells))
        seams = rep["seams_deg"]
        text = (f"{caption}. {n - 1} phases{' (every other shown)' if n > 17 else ''}; the last phase to loop B's first "
                f"{seams['last_to_first']} deg, its first to loop B's first {seams['first_to_loop_b_first']} deg; the "
                f"largest step between phases {rep['largest_step_deg']['deg']} deg")
        blocks.append((text, rows))
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    width = max(pad + sum(im.width + pad for _t, im in cells) + 110 for _c, rows in blocks for _f, cells in rows)
    title = "Vanguard: the relaxed idles for review (look 2), game scale shown 3x, in Cycles as the game renders"
    width = max(width, int(probe.textlength(title, font=BIG)) + 2 * pad,
                max(int(probe.textlength(t, font=FONT)) for t, _r in blocks) + 2 * pad)
    height = 60 + sum(34 + sum(max(im.height for _t, im in cells) + 26 for _f, cells in rows) + 20 for _c, rows in blocks)
    out = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(out)
    d.text((pad, 14), title, font=BIG, fill=INK)
    y = 60
    for text, rows in blocks:
        d.text((pad, y), text, font=FONT, fill=INK)
        y += 34
        for facing, cells in rows:
            d.text((pad, y + 4), facing, font=SMALL, fill=SOFT)
            x = pad + 102
            h = max(im.height for _t, im in cells)
            for label, im in cells:
                if label.startswith("seam"):
                    d.rectangle((x - 3, y - 3, x + im.width + 2, y + h + 2), outline=SEAM, width=3)
                out.paste(im, (x, y + h - im.height))
                d.text((x, y + h + 3), label, font=SMALL, fill=SEAM if label.startswith("seam") else SOFT)
                x += im.width + pad
            y += h + 26
        y += 20
    path = REVIEW / "idles_relaxed_sheet.png"
    _aside(path)
    out.save(path)
    return path, out.size


def _aside(path):
    if path.exists():
        n = 1
        while path.with_name(path.name + f".bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(path.name + f".bak.v{n}"))


def movie(reports, frame_boxes):
    """The four facings side by side at the game's idle timing, each segment captioned; a bar marks the seams."""
    frames_dir = WORK / "movie"
    frames_dir.mkdir(parents=True, exist_ok=True)
    scale = 2
    plan = []
    for kit, segments in (("javelin", (("Relaxed", 2), ("Spin", 1), ("Relaxed", 1))),
                          ("sword", (("Relaxed", 2), ("Glance", 1), ("Relaxed", 1), ("Swing", 1), ("Relaxed", 2)))):
        for seg, times in segments:
            rep = reports[f"Vanguard_Idle_{kit.capitalize()}_{seg}"]
            for _ in range(times):
                for p in range(1, rep["frames"]):
                    plan.append((kit, seg, rep, p, p == 1))
    lines = []
    for i, (kit, seg, rep, p, seam) in enumerate(plan):
        cells = [cell(rep["paths"][f"{p}_{f}"], frame_boxes[(kit, f)], scale) for f in rep["facings"]]
        w = sum(im.width for im in cells) + 10 * (len(cells) + 1)
        h = max(im.height for im in cells) + 44
        frame = Image.new("RGB", (w + w % 2, h + h % 2), BG)
        d = ImageDraw.Draw(frame)
        label = {"Relaxed": "loop B", "Spin": "the javelin spin", "Glance": "a glance at the sword",
                 "Swing": "a practice swing"}[seg]
        d.text((10, 10), f"{kit} kit: {label}, phase {p}", font=FONT, fill=INK)
        if seam:
            d.rectangle((0, 0, frame.width, 5), fill=SEAM)
        x = 10
        for im in cells:
            frame.paste(im, (x, 40))
            x += im.width + 10
        path = frames_dir / f"f{i:04d}.png"
        frame.save(path)
        lines.append(f"file '{path.as_posix()}'\nduration {PHASE_UPDATES / FPS}")
    lines.append(f"file '{(frames_dir / f'f{len(plan) - 1:04d}.png').as_posix()}'")
    listing = frames_dir / "list.txt"
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
    out = REVIEW / "idles_relaxed_game_timing_40fps.mp4"
    _aside(out)
    sizes = {Image.open(frames_dir / f"f{i:04d}.png").size for i in range(len(plan))}
    size = max(sizes)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-vf", f"pad={size[0]}:{size[1]}:0:0:color=0x22252a,fps={FPS}", "-pix_fmt", "yuv420p",
                    "-c:v", "libx264", "-crf", "18", str(out)], check=True)
    return out, len(plan)


def main():
    reports = {name: load(name) for name, _c in ACTIONS}
    frame_boxes = boxes(reports)
    path, size = sheet(reports, frame_boxes)
    print(path, size)
    mp4, phases = movie(reports, frame_boxes)
    print(mp4, phases, "phases,", phases * PHASE_UPDATES, "frames at", FPS, "fps")


if __name__ == "__main__":
    main()
