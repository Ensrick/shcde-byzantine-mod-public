"""The hip quiver's review sheet from quiver_review.py's and quiver_check.py's output (system Python 3 with Pillow):

  py -3 art/sentinel/gear/compose_quiver.py

writes art/sentinel/review/quiver_hip_look2.png: now (look 1, Sol's place) beside new (look 2, the hip quiver) at the
game's 57.37 px/m enlarged 3x, the idle and walk at 4 facings, the shot's draw 1-2 and release 8, the hip close up,
and the checks.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "_work"
SRC = WORK / "quiver_review"
OUT = HERE.parent / "review" / "quiver_hip_look2.png"
BG, TEXT, MUTED, ACCENT, GAME = (18, 18, 20), (236, 236, 236), (170, 172, 178), (242, 196, 92), (128, 112, 80)
PAD, SCALE = 10, 3


def font(size, bold=False):
    for name in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY = font(22, True), font(15, True), font(13)


def tile(path, scale=SCALE):
    im = Image.open(path).convert("RGBA")
    box = im.getbbox()
    im = im.crop((max(box[0] - 3, 0), max(box[1] - 3, 0), min(box[2] + 3, im.width), min(box[3] + 3, im.height)))
    bg = Image.new("RGBA", im.size, GAME + (255,))
    bg.alpha_composite(im)
    return bg.resize((bg.width * scale, bg.height * scale), Image.NEAREST) if scale > 1 else bg


def wrap(d, text, fnt, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if d.textlength(trial, font=fnt) > width and line:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def main():
    st = {k: json.loads((WORK / f"quiver_check_states_look{k}.json").read_text(encoding="utf-8")) for k in "12"}
    sh = {k: json.loads((WORK / f"quiver_check_shot_look{k}.json").read_text(encoding="utf-8")) for k in "12"}

    def crossing(look, state):
        r = st[look][state]
        return f"{r['quiver_frames']}/{r['frames']} frames, at most {r['quiver_max']}"

    notes = [
        "Now (look 1, the installed atlas): Sol's upright case, 0.18 m across, hangs a little behind the right hip with its "
        "arrows up to his lower chest; the right arm and sleeve pass through it in every frame of every state, and from "
        "the side and back it reads as a quiver on his back.",
        "New (look 2, SENTINEL_LOOK=2, not in the atlas): a slimmer case (0.11 x 0.47 m, Sol's case and rim scaled) hung "
        "outside the right thigh, mouth forward and up at the belt so the fletchings show at his side, foot back and out, on "
        "a pale leather strap over the left shoulder, skinned to the coat. Placed clear of his right arm, legs and coat "
        "over the walk, run, idle, rest and celebrate. The shield stays on his back.",
        "Quiver crossing his body (triangle pairs), now | new: walk " + crossing("1", "walk") + " | " + crossing("2", "walk")
        + "; run " + crossing("1", "run") + " | " + crossing("2", "run") + "; idle " + crossing("1", "idle") + " | "
        + crossing("2", "idle") + "; melee " + crossing("1", "melee") + " | " + crossing("2", "melee")
        + " (the axe arm drawn back at phase 3); deaths " + crossing("1", "death_arrow") + " | " + crossing("2", "death_arrow")
        + " (the arrow death).",
        f"The shot's draw 1 takes the arrow from among the fletchings in both: the fist on its target "
        f"{sh['2']['phases']['draw 1']['fist_to_target_mm']} mm, the arm reaching (0 mm short), the wrist "
        f"{sh['2']['phases']['draw 1']['wrist_deg']} deg (now {sh['1']['phases']['draw 1']['wrist_deg']}); draw 2 lifts it "
        f"clear and release 8 brings the hand back toward it as before. Quiver crossing his body over the shot: now "
        f"{sh['1']['quiver_body_max']['pairs']} pairs, new {sh['2']['quiver_body_max']['pairs']}.",
    ]
    rows = [("Idle (the guard), facings 1, 3, 5, 7", [f"idle_f{f}.png" for f in (1, 3, 5, 7)]),
            ("Walk phase 4, facings 1, 3, 5, 7", [f"walk_f{f}.png" for f in (1, 3, 5, 7)]),
            ("Shot: draw 1, draw 2, release 8 (facings 1 and 3)",
             [f"shot_{p}_f{f}.png" for p in ("draw1", "draw2", "release8") for f in (1, 3)])]
    tiles = {look: [[tile(SRC / f"look{look}" / n) for n in names] for _label, names in rows] for look in "12"}
    close = {look: tile(SRC / f"look{look}" / "hip_close.png", scale=2) for look in "12"}
    row_w = [max(sum(t.width + PAD for t in tiles[look][i]) for look in "12") for i in range(len(rows))]
    width = PAD + max(max(row_w), 2 * (max(c.width for c in close.values()) + PAD))
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines = [ln for t in notes for ln in wrap(probe, t, F_BODY, width - 2 * PAD) + [""]]
    height = 40 + 17 * len(lines)
    for i in range(len(rows)):
        height += 24 + sum(max(t.height for t in tiles[look][i]) + 20 for look in "12")
    height += 24 + max(c.height for c in close.values()) + 24
    img = Image.new("RGBA", (width, height), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((PAD, 8), "Sentinel quiver: at the hip, on a strap (look 2, for the author's OK)", font=F_TITLE, fill=TEXT)
    y = 40
    for ln in lines:
        d.text((PAD, y), ln, font=F_BODY, fill=MUTED)
        y += 17
    for i, (label, _names) in enumerate(rows):
        d.text((PAD, y), label, font=F_HEAD, fill=ACCENT)
        y += 22
        for look, name in (("1", "now"), ("2", "new")):
            x = PAD
            d.text((x, y), name, font=F_BODY, fill=TEXT)
            y += 16
            for t in tiles[look][i]:
                img.alpha_composite(t, (x, y))
                x += t.width + PAD
            y += max(t.height for t in tiles[look][i]) + 4
        y += 6
    d.text((PAD, y), "The right hip close up (the walk, from his front right): now, new", font=F_HEAD, fill=ACCENT)
    y += 22
    x = PAD
    for look in "12":
        img.alpha_composite(close[look], (x, y))
        x += close[look].width + PAD
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
