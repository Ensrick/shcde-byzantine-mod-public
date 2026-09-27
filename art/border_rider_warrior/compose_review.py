"""Compose the review sheet review/border_rider_warrior_review.png from render_review.py's frames (system Python with
Pillow, from the repository root):  py -3 art/border_rider_warrior/compose_review.py

Each picked frame at game scale in facings 1, 3, 5 and 7, as three rows: now (Workbench, as his atlas renders), new
(Workbench) and new (Cycles, so the metal reads); each group of cells cropped to what the three show, then enlarged
by nearest neighbour. The close-ups of the rider come first."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horse"))
import sheet  # noqa: E402

WORK = HERE / "_work" / "review"
OUT = HERE / "review" / "border_rider_warrior_review.png"
FACINGS = (1, 3, 5, 7)
ROWS = (("now", "workbench", ["now", "Workbench", "(his atlas)"]), ("new", "workbench", ["new", "Workbench"]),
        ("new", "cycles", ["new", "Cycles"]))
STATES = (("ride", (1, 5), "gallop (the atlas's ride)", "gallop", 2), ("walk", (1, 5), "walk", "walk", 2),
          ("shot", (20, 22), "standing shot", "shot", 2), ("death", (6, 12, 24), "death, the fall", "death", 1))
TITLE = "Border Rider in den4ikk669's Warrior outfit, with the cavalry recurve bow: review (not in his atlas)"
NOTES = [
    "The author: \"I downloaded a Warrior OBJ file I was wondering if we could use (minus the spear and shield) for the Border Rider\". The model is CGTrader's "
    "\"Warrior medieval knight holding shield and sword\" by den4ikk669 (Royalty Free, No AI);",
    "its OBJ has no spear or shield. Fitted to the rider's rig by varangian-gear's method (joints to bone targets, weights from his body, inverse skinning). "
    "Flat colours from the preview until Textures.rar arrives.",
    "His face shows: the model's own head, beard and hood ride his Head bone (his own head is hidden under them). The model's open hands are left out: "
    "his own hands keep the grips.",
    "The mail and the tunic are split front and back below the crotch, each half on its own thigh, and each frame they are pushed clear of the horse, "
    "the tack, his trousers and the ground and smoothed (semi-rigid).",
    "The cavalry recurve bow (art/shared_gear/recurve_bow, 1.05 m) replaces his bow, its string over the recurves. His atlas renders in Workbench, "
    "so the metal only reads in the Cycles rows.",
    "Sol's files are only read: his builders pose every frame; the outfit is a render-time override in art/border_rider_warrior/.",
]


def crop_group(paths):
    """The three images of one cell cropped to the union of what they show, plus a margin."""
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
    shots = (("now", "workbench", "front", "now, Workbench"), ("new", "workbench", "front", "new, Workbench"),
             ("new", "cycles", "front", "new, Cycles"), ("new", "cycles", "3q", "new, Cycles, three-quarter"))
    cells = [sheet.cell(WORK / v / e / f"close_{n}.png", 1, sheet.BG_3Q, None) for v, e, n, _l in shots]
    return sheet._compose([(["the rider", "gallop phase 1", "close-up"], cells, [s[3] for s in shots])],
                          "the rider close up (gallop phase 1)")


def main():
    parts = [close_block()] + [block(*s) for s in STATES]
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    head_h = 46 + 20 * len(NOTES) + 10
    width = max([p.width for p in parts] + [sheet.PAD * 2 + int(probe.textlength(TITLE, font=sheet.F_TITLE))]
                + [sheet.PAD * 2 + int(probe.textlength(n, font=sheet.F_BODY)) for n in NOTES])
    img = Image.new("RGBA", (width, head_h + sum(p.height + 4 for p in parts)), (12, 12, 14, 255))
    d = ImageDraw.Draw(img)
    d.text((sheet.PAD, 8), TITLE, font=sheet.F_TITLE, fill=sheet.TEXT)
    for i, line in enumerate(NOTES):
        d.text((sheet.PAD, 46 + 20 * i), line, font=sheet.F_BODY, fill=sheet.MUTED)
    y = head_h
    for p in parts:
        img.alpha_composite(p, (0, y))
        y += p.height + 4
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, img.size)


main()
