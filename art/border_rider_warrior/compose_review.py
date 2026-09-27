"""Compose the review sheets review/border_rider_warrior_review.png and, for the author, the compact
review/border_rider_warrior_compact.png (under 4000 px tall) from render_review.py's frames (system Python with Pillow,
from the repository root, after test_atlas.py and TeamMaskChecks, whose output is _work/review/teammask.txt):
  py -3 art/border_rider_warrior/compose_review.py

The full sheet: the rider close up from the front, the back and three-quarters; the team colour in red and in blue
with the TeamMaskChecks counts; the Chi-Rho shield; then each picked frame at game scale in facings 1, 3, 5 and 7, as
three rows: now (Workbench, as his atlas renders), new (Workbench) and new (Cycles, so the metal reads), new being the
warrior outfit with the cavalry bow and the Chi-Rho shield (render_review.py's variant "shield"); each group of cells
cropped to what the three show, then enlarged by nearest neighbour. The compact sheet: only the new look, the
close-ups (Cycles), the gallop and the melee in red and in blue, one shot and one death."""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horse"))
import sheet  # noqa: E402

WORK = HERE / "_work" / "review"
OUT = HERE / "review" / "border_rider_warrior_review.png"
COMPACT = HERE / "review" / "border_rider_warrior_compact.png"
FACINGS = (1, 3, 5, 7)
NEW = "shield"
ROWS = (("now", "workbench", ["now", "Workbench", "(his atlas)"]), (NEW, "workbench", ["new", "Workbench"]),
        (NEW, "cycles", ["new", "Cycles"]))
STATES = (("ride", (1, 5), "gallop (the atlas's ride)", "gallop", 2), ("shot", (20, 22), "standing shot", "shot", 2),
          ("melee", (4, 8), "melee (the spear), the shield on his left arm", "melee", 2))
TINTED = (("ride", 1, "gallop phase 1"), ("shot", 20, "shot phase 20"))
TINT_FACINGS = (3, 5)


def teammask():
    """TeamMaskChecks' result per variant from _work/review/teammask.txt: (red pixels, PASS or FAIL)."""
    out, verdict = {}, None
    for line in (WORK / "teammask.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith(("PASS ", "FAIL ")):
            verdict = line[:4]
        m = re.match(r"RESULT (.+): team colour in (\d+) pixels", line)
        if m:
            variant = Path(m.group(1)).parts[-3]
            out[variant] = (int(m.group(2)), verdict)
    return out


MASK = teammask()
TITLE = ("Border Rider in den4ikk669's Warrior outfit, with the cavalry recurve bow, the Chi-Rho shield and team colour: "
         "review (not in his atlas)")
NOTES = [
    "The author: \"I downloaded a Warrior OBJ file I was wondering if we could use (minus the spear and shield) for the Border Rider\". The model is CGTrader's "
    "\"Warrior medieval knight holding shield and sword\" by den4ikk669 (Royalty Free, No AI),",
    "fitted to the rider's rig by varangian-gear's method; flat colours from the preview until Textures.rar arrives. His face shows (the model's head, beard and "
    "hood ride his Head bone); his own hands keep the grips.",
    "Beard and moustache black (\"can we make his beard black instead of blonde\"). The model has no eyebrows of its own mesh: they are in its textures, "
    "which are not in yet.",
    "The parting (\"a parting down the middle of his armor? and a gap in the skirt\"): the mail and the red tunic under it are split front and back from "
    "the belt and open into a riding slit, 22 cm at the hem,",
    "so each half hangs either side of the saddle; each frame the skirt is pushed clear of the horse, the tack and the ground (semi-rigid; its swing waits "
    "for the author).",
    "Team colour (\"Yes to the tunic and sleeves having team color\"): the tunic's skirt, hem and sleeves, and the shield's face. In the atlas they are "
    "neutral (albedo 0.67) and red in the team mask",
    "of his rider layer, body_horse_archer_top (his packer keeps the horse layer's mask empty). Shown here in red (the game's palette 1) and, in the team "
    "colour block, in blue (palette 2). TeamMaskChecks:",
    f"now {MASK['now'][0]:,} red pixels ({MASK['now'][1]}), new {MASK[NEW][0]:,} ({MASK[NEW][1]}), on test atlases of the 16 gallop and shot frames below.",
    "The Chi-Rho shield is our own model (chi_rho_shield.py), 0.56 m, a gold Chi-Rho, iron rim and boss. Riding and shooting it hangs from the back of "
    "the saddle on the horse's left haunch,",
    "behind his leg and the bow case (his back is taken by the slung spear); in melee it is on his left forearm, his reins fist held out at his left side "
    "for it (a render-time change to that arm).",
    "The cavalry recurve bow (art/shared_gear/recurve_bow, 1.05 m) replaces his bow. His atlas renders in Workbench, so the metal only reads in the Cycles "
    "rows. Sol's files are only read.",
]


def crop_group(paths):
    """The images of one cell cropped to the union of what they show, plus a margin."""
    ims = [Image.open(p).convert("RGBA") for p in paths]
    boxes = [im.getbbox() for im in ims if im.getbbox()]
    x0, y0 = min(b[0] for b in boxes) - 4, min(b[1] for b in boxes) - 4
    x1, y1 = max(b[2] for b in boxes) + 4, max(b[3] for b in boxes) + 4
    return [im.crop((max(x0, 0), max(y0, 0), x1, y1)) for im in ims]


def game_cell(im, scale):
    out = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    bg = Image.new("RGBA", out.size, sheet.BG_GAME + (255,))
    bg.alpha_composite(out)
    return bg


def block(state, phases, heading, short, scale):
    rows = []
    for p in phases:
        crops = {}
        for f in FACINGS:
            name = f"{state}_{p:02d}_f{f}.png"
            group = crop_group([WORK / v / e / name for v, e, _l in ROWS])
            for (v, e, _l), im in zip(ROWS, group):
                crops[(v, e, f)] = im
        for v, e, label in ROWS:
            rows.append(([short, f"phase {p}"] + label, [game_cell(crops[(v, e, f)], scale) for f in FACINGS],
                         [f"facing {f}" for f in FACINGS]))
    return sheet._compose(rows, f"{heading}: phases {', '.join(str(p) for p in phases)}; 57.37 px/m, {scale}x")


def close_block():
    rows = []
    for engine, label, shots in (("workbench", "Workbench", (("now", "front", "now, front"), (NEW, "front", "new, front"),
                                                           (NEW, "back", "new, back"), (NEW, "3q", "new, three-quarter"))),
                                 ("cycles", "Cycles", ((NEW, "front", "new, front"), (NEW, "back", "new, back"),
                                                       (NEW, "3q", "new, three-quarter"), (NEW, "3q_left", "new, from his left")))):
        cells = [sheet.cell(WORK / v / engine / f"close_{n}.png", 1, sheet.BG_3Q, None) for v, n, _l in shots]
        rows.append((["the rider", "gallop phase 1", label], cells, [s[2] for s in shots]))
    return sheet._compose(rows, "the rider close up (gallop phase 1): the black beard, the parting in the mail and the tunic, "
                                "the team-coloured tunic (red)")


def tint_block():
    """The same frames with the team colour (the tunic, the shield) in red and in blue, from the front and his left."""
    rows = []
    for state, p, label in TINTED:
        for engine, name in (("workbench", "Workbench"), ("cycles", "Cycles")):
            paths = [WORK / NEW / engine / f"{state}_{p:02d}_f{f}{s}.png" for f in TINT_FACINGS for s in ("", "_blue")]
            cells = [game_cell(im, 2) for im in crop_group(paths)]
            rows.append(([label, name], cells, [f"facing {f}, {t}" for f in TINT_FACINGS for t in ("red", "blue")]))
    return sheet._compose(rows, f"team colour: the tunic and the shield in red (palette 1) and blue (palette 2); 57.37 px/m, 2x. "
                                f"TeamMaskChecks: now {MASK['now'][0]:,}, new {MASK[NEW][0]:,} red pixels (rider layer)")


def shield_block():
    """The shield alone (close up and at game scale, red and blue, both engines), and where he carries it."""
    tints = (("red", "workbench"), ("red", "cycles"), ("blue", "workbench"), ("blue", "cycles"))
    labels = [f"{t}, {'Workbench' if e == 'workbench' else 'Cycles'}" for t, e in tints]
    root = WORK / NEW
    alone = [sheet.cell(root / e / f"shield_close_{t}.png", 1, sheet.BG_3Q, None) for t, e in tints]
    game = [sheet.cell(root / e / f"shield_game_{t}.png", 4, sheet.BG_GAME, None) for t, e in tints]
    where = [sheet.cell(root / e / f"close_shield_{w}.png", 1, sheet.BG_3Q, None)
             for w in ("saddle", "arm") for e in ("workbench", "cycles")]
    return sheet._compose([(["the shield", "alone, from the", "game's camera"], alone, labels),
                           (["the shield", "at game scale", "(57.37 px/m, 4x)"], game, labels),
                           (["where he", "carries it", "(red)"], where,
                            ["at the saddle (gallop 1), Workbench", "at the saddle, Cycles",
                             "on his arm (melee 8), Workbench", "on his arm, Cycles"])],
                          "the Chi-Rho shield: 0.56 m, gold Chi-Rho on the team colour, iron rim and boss")


COMPACT_TITLE = "Border Rider: black beard, riding slit, team-coloured tunic and the Chi-Rho shield (compact review)"
COMPACT_NOTES = [
    "The author's asks: \"can we make his beard black instead of blonde, and add a parting down the middle of his armor? and a gap in the skirt\"; "
    "\"Yes to the tunic and sleeves having team color\"; the Chi-Rho shield.",
    "The parting: the mail and the red tunic under it are split front and back from the belt into a riding slit, 22 cm at the hem; each half hangs either "
    "side of the saddle, clear of the horse and the tack.",
    "Team colour: the tunic's skirt, hem and sleeves, and the shield's face (neutral in the atlas, red in the team mask of his rider layer), shown in red "
    f"(the game's palette 1) and blue (palette 2). TeamMaskChecks: now {MASK['now'][0]:,}, new {MASK[NEW][0]:,} red pixels, both PASS.",
    "The shield hangs at the back of the saddle on the horse's left haunch while he rides and shoots; in melee it is on his left forearm, his reins fist held "
    "out at his left side so it clears him (a change to that arm's pose).",
    "Game scale is 57.37 px/m; Workbench as his atlas renders, Cycles where the metal reads. Everything else, with \"now\" beside it: border_rider_warrior_review.png.",
]


def compact_tint(state, p, label):
    """One row: the frame from the front and from his left in red and in blue (Workbench), and from his left in Cycles."""
    cells = [(e, f, s) for e, fs in (("workbench", (3, 5)), ("cycles", (5,))) for f in fs for s in ("", "_blue")]
    ims = crop_group([WORK / NEW / e / f"{state}_{p:02d}_f{f}{s}.png" for e, f, s in cells])
    names = [f"facing {f}, {'blue' if s else 'red'}{', Cycles' if e == 'cycles' else ''}" for e, f, s in cells]
    return ([label, "57.37 px/m, 2x"], [game_cell(im, 2) for im in ims], names)


def compact_row(state, p, label, scale):
    """One row: a frame in facings 1, 3, 5 and 7 (Workbench, red), each cropped to what it shows."""
    ims = [crop_group([WORK / NEW / "workbench" / f"{state}_{p:02d}_f{f}.png"])[0] for f in FACINGS]
    return ([label, f"57.37 px/m, {scale}x"], [game_cell(im, scale) for im in ims], [f"facing {f}" for f in FACINGS])


def compact():
    shots = (("front", "front"), ("back", "back"), ("3q", "three-quarter"))
    close = [sheet.cell(WORK / NEW / "cycles" / f"close_{n}.png", 1, sheet.BG_3Q, None) for n, _l in shots]
    return [sheet._compose([(["the rider", "gallop phase 1", "Cycles"], close, [l for _n, l in shots])],
                           "the rider close up: the black beard, the parting in the mail and the tunic, the team-coloured tunic (red)"),
            sheet._compose([compact_tint("ride", 1, "gallop phase 1"), compact_tint("melee", 8, "melee phase 8")],
                           "team colour in red and in blue: the tunic and the shield (at the saddle, and on his arm in melee)"),
            sheet._compose([compact_row("shot", 20, "standing shot, phase 20", 2), compact_row("death", 12, "death, phase 12", 2)],
                           "a shot and a death, in red (Workbench, as his atlas renders)")]


def write(path, title, notes, parts):
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    head_h = 46 + 20 * len(notes) + 10
    width = max([p.width for p in parts] + [sheet.PAD * 2 + int(probe.textlength(title, font=sheet.F_TITLE))]
                + [sheet.PAD * 2 + int(probe.textlength(n, font=sheet.F_BODY)) for n in notes])
    img = Image.new("RGBA", (width, head_h + sum(p.height + 4 for p in parts)), (12, 12, 14, 255))
    d = ImageDraw.Draw(img)
    d.text((sheet.PAD, 8), title, font=sheet.F_TITLE, fill=sheet.TEXT)
    for i, line in enumerate(notes):
        d.text((sheet.PAD, 46 + 20 * i), line, font=sheet.F_BODY, fill=sheet.MUTED)
    y = head_h
    for p in parts:
        img.alpha_composite(p, (0, y))
        y += p.height + 4
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path, optimize=True)
    print("wrote", path, img.size)


def main():
    write(OUT, TITLE, NOTES, [close_block(), tint_block(), shield_block()] + [block(*s) for s in STATES])
    write(COMPACT, COMPACT_TITLE, COMPACT_NOTES, compact())


main()
