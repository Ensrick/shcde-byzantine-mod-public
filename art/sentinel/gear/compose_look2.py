"""Look 2's review sheet from look2_review.py's, quiver_check.py's, skirt_check.py's, metal_check.py's (helmet2) and
fit_helmet.py's output (system Python 3 with Pillow):

  py -3 art/sentinel/gear/compose_look2.py

writes art/sentinel/review/sentinel_look2.png: now (look 1, the installed atlas) beside new (look 2: the hip quiver and
Faolan's helmet with its leather skirt, as a curtain and as lappets) at the game's 57.37 px/m enlarged 3x: the idle
and walk at 4 facings and the shot's draw 1, 2 and 6 and release 8; the helmet close up from the front, three-quarter,
side and back; the hip close up; and the checks.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WORK = HERE.parent / "_work"
SRC = WORK / "look2_review"
OUT = HERE.parent / "review" / "sentinel_look2.png"
LOOKS = (("look1", "now"), ("look2_curtain", "new, a curtain"), ("look2_lappets", "new, lappets"))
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


def tile(path, scale=SCALE, crop=True):
    im = Image.open(path).convert("RGBA")
    if crop:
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


def load(name):
    return json.loads((WORK / name).read_text(encoding="utf-8"))


def notes():
    st = {k: load(f"quiver_check_states_look{k}.json") for k in "12"}
    sh = {k: load(f"quiver_check_shot_look{k}.json") for k in "12"}
    fit = json.loads((HERE / "data" / "helmet_fit.json").read_text(encoding="utf-8"))
    steel = load("metal_check/metal_helmet2.json")
    sk = {k: load(f"skirt_check_states_{k}.json")["result"] for k in ("look1", "curtain", "lappets")}
    ss = {k: load(f"skirt_check_shot_{k}.json")["result"] for k in ("look1", "curtain", "lappets")}

    def crossing(look, state):
        r = st[look][state]
        return f"{r['quiver_frames']}/{r['frames']} frames, at most {r['quiver_max']}"

    def skirt(state):
        parts = []
        for k in ("look1", "curtain", "lappets"):
            r = sk[k][state]
            parts.append("none" if not r["skirt_frames"] else
                         f"{r['skirt_frames']}/{r['frames']} frames, at most {r['skirt_max']:,}")
        return " | ".join(parts)
    calm = ("walk", "run", "idle", "rest", "melee", "celebrate")
    now_calm = max(sk["look1"][s]["skirt_max"] for s in calm)
    own, chosen = steel[0]["helmet"], next(r for r in steel if r["candidate"]["rough"] == [0.45, 0.9]
                                          and r["candidate"]["tone"] == 1.0)["helmet"]
    shot = " | ".join("none" if not ss[k]["skirt_frames"] else
                      f"{ss[k]['skirt_frames']}/{ss[k]['frames']} phases, at most {ss[k]['skirt_max']:,}"
                      for k in ("look1", "curtain", "lappets"))
    anchor = json.loads((HERE / "data" / "draw_anchor.json").read_text(encoding="utf-8"))
    arms = {"shot": (ss["look1"]["arms_head_frames"], ss["look1"]["arms_head_max"], ss["lappets"]["arms_head_frames"]),
            "celebrate": (sk["look1"]["celebrate"]["arms_head_frames"], sk["look1"]["celebrate"]["arms_head_max"],
                          sk["lappets"]["celebrate"]["arms_head_frames"])}
    return [
        "Now (look 1, the installed atlas): Sol's upright quiver case hangs a little behind the right hip with its arrows "
        "up to his lower chest, crossing his right arm and sleeve in every frame of every state; his helmet is the "
        "Hoplite's, its mail hanging to his shoulders.",
        "New (look 2, SENTINEL_LOOK=2, not in the atlas). The quiver: a slimmer case (0.11 x 0.47 m) hung outside the "
        "right thigh, mouth forward and up at the belt, on a pale leather strap over the left shoulder. Quiver crossing "
        "his body (triangle pairs), now | new: walk " + crossing("1", "walk") + " | " + crossing("2", "walk")
        + "; idle " + crossing("1", "idle") + " | " + crossing("2", "idle") + "; melee " + crossing("1", "melee")
        + " | " + crossing("2", "melee") + f"; the shot {sh['1']['quiver_body_max']['pairs']} | "
        f"{sh['2']['quiver_body_max']['pairs']}.",
        f"The helmet: Faolan's \"Helmet test\" (Sketchfab, CC BY 4.0) fitted on his own head. Its rim is drawn to his "
        f"head's outline all round, standing {fit['rim_gap_mm']['mean']} mm off it on average (at most "
        f"{fit['rim_gap_mm']['max']}, at the temples), its front {fit['rim_front_above_eyebrows_mm']} mm above his "
        f"eyebrows so his face shows; nothing of his head comes through in any frame of any state (the shell at least "
        f"{fit['least_clearance_mm']} mm off his head over 39 frames). The nasal is turned "
        f"{fit['nasal']['bend_deg']} deg down onto his nose, {fit['nasal_clearance_mm']['fitted']} mm off it. Steel "
        f"on its own maps at the metal standard: {chosen['blown_total']} blown pixels over {chosen['views']} views at "
        f"game scale, the brightest {chosen['brightest']} (its maps as they come, a polish: {own['blown_total']} "
        f"blown, clusters of {own['largest_cluster']}).",
        "The leather skirt: plain brown, near his coat's leather, hung from the brow band round his sides and back to "
        "his neck and the tops of his shoulders, his face and jaw open. At the band it moves with the helmet; further "
        "down it moves with the skin under it, so it lies on his shoulders and his head turns inside it. Crossing his "
        "body, the strap, the quiver or the shield (triangle pairs), now (his mail) | curtain | lappets: walk, run, idle, "
        f"rest, melee and celebrate every frame, up to {now_calm} | none | none; the shot " + shot + "; the arrow death "
        + skirt("death_arrow") + " (most in its last five frames, as he lies).",
        f"The draw: Sol's full draw closes the fist 4.5 cm off his cheek at nose height with the elbow up, and his "
        f"forearm, hand and thumb go into his own head (arms into his head or helmet: now {arms['shot'][0]} of 17 phases, "
        f"up to {arms['shot'][1]:,} pairs; new none). New: the hand anchors under the right of his jaw, touching it "
        f"({anchor['verified']['hand_to_face_mm']} mm) and not in it, thumb and fingers outside his face, the forearm "
        f"down and back to the elbow at shoulder height, clear of his head, helmet and skirt; the bow and arrow come down "
        f"with it so the arrow stays level; the loose's hand goes out past the skirt. Sol's phases and timing kept: the "
        f"arrow still leaves on release 6.",
        f"The celebrate: phases 9-12 raise the bow arm against his head (now {arms['celebrate'][0]} frames, up to "
        f"{arms['celebrate'][1]} pairs into his head or helmet). New: the elbow swung out 45-60 deg about the line from "
        f"shoulder to wrist, the fist and bow where they were: none into his head, helmet or skirt.",
        "Curtain or lappets: at game scale they read alike, the lappets' gaps as faint lines down the leather; close up "
        "the lappets read as leather strips, the curtain as a hood. Our pick: the lappets.",
    ]


def main():
    rows = [("Idle (the guard), facings 1, 3, 5, 7", [f"idle_f{f}.png" for f in (1, 3, 5, 7)], True, SCALE),
            ("Walk phase 4, facings 1, 3, 5, 7", [f"walk_f{f}.png" for f in (1, 3, 5, 7)], True, SCALE),
            ("Shot: draw 1, draw 2, draw 6, release 8 (facings 1 and 3)",
             [f"shot_{p}_f{f}.png" for p in ("draw1", "draw2", "draw6", "release8") for f in (1, 3)], True, SCALE),
            ("Shot, full draw (draw 8) close up (500 px/m, the atlas's camera and light): from his front, from his left",
             ["draw8_front.png", "draw8_left.png"], False, 1),
            ("Celebrate phases 9-12, the bow arm raised (facings 1 and 3)",
             [f"celebrate_p{p:02d}_f{f}.png" for p in (9, 10, 11, 12) for f in (1, 3)], True, SCALE),
            ("Helmet close up (600 px/m, walk phase 4, the atlas's camera and light): front, three-quarter, side, back",
             [f"head_{v}.png" for v in ("front", "three_quarter", "side", "back")], False, 1)]
    tiles = {look: [[tile(SRC / look / n, scale, crop) for n in names] for _l, names, crop, scale in rows]
             for look, _name in LOOKS}
    close = {look: tile(SRC / look / "hip_close.png", scale=2) for look in ("look1", "look2_curtain")}
    row_w = [max(sum(t.width + PAD for t in tiles[look][i]) for look, _n in LOOKS) for i in range(len(rows))]
    width = PAD + max(max(row_w), 2 * (max(c.width for c in close.values()) + PAD))
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines = [ln for t in notes() for ln in wrap(probe, t, F_BODY, width - 2 * PAD) + [""]]
    height = 40 + 17 * len(lines)
    for i in range(len(rows)):
        height += 24 + sum(max(t.height for t in tiles[look][i]) + 20 for look, _n in LOOKS)
    height += 24 + max(c.height for c in close.values()) + 24
    img = Image.new("RGBA", (width, height), BG + (255,))
    d = ImageDraw.Draw(img)
    d.text((PAD, 8), "Sentinel look 2: the hip quiver, and Faolan's helmet with a leather skirt (for the author's OK)",
           font=F_TITLE, fill=TEXT)
    y = 40
    for ln in lines:
        d.text((PAD, y), ln, font=F_BODY, fill=MUTED)
        y += 17
    for i, (label, _names, _crop, _scale) in enumerate(rows):
        d.text((PAD, y), label, font=F_HEAD, fill=ACCENT)
        y += 22
        for look, name in LOOKS:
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
    for look in ("look1", "look2_curtain"):
        img.alpha_composite(close[look], (x, y))
        x += close[look].width + PAD
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
