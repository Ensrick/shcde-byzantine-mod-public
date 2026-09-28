"""Compose the arm clearance review (arm_review.py's renders) into art/varangian/review/arm_clearance_sheet.png
(system Python 3 with Pillow): per loadout and blow, each changed phase before and after at facings 1 and 3, his
upper body close, with the head points in the arm armour per phase (armour_check.py: BEFORE's report, and the
working copy's armour_crossings_partial.json or armour_crossings.json).

  py -3 art/varangian/gear/arm_review_sheet.py
"""

import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
WORK = REPO / "art" / "varangian" / "_work" / "core" / "arm_review"
OUT = REPO / "art" / "varangian" / "review" / "arm_clearance_sheet.png"
CELL, GAME = 240, 96           # the close-up and the game-scale crop, px
TITLE = "Varangian: his arms clear of his face in the armour (before and after, for the author's review)"
BLOWS = {"melee0": "overhead blow (variant 0)", "melee1": "diagonal cut (variant 1)", "celebrate": "cheer"}
BG, TEXT, MUTED, BEFORE_C, AFTER_C = (14, 14, 16), (235, 235, 235), (150, 150, 155), (200, 120, 90), (110, 190, 120)


def font(size):
    for name in ("segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_BODY, F_SMALL = font(26), font(17), font(14)


def counts(report):
    """{(block, phase): head points in the arm armour} from an armour_check report."""
    out = {}
    for block, rec in report.get("blocks", {}).items():
        for phase, _alt, n in rec.get("head_through_arm_armour_by_phase", []):
            out[(block, phase)] = max(out.get((block, phase), 0), n)
    return out


def main():
    spec = json.loads((WORK / "arm_review.json").read_text(encoding="utf-8"))
    before_report = json.loads(subprocess.run(
        ["git", "-C", str(REPO), "show", f"{spec['before']}:art/varangian/gear/armour_crossings.json"],
        capture_output=True, check=True).stdout.decode("utf-8"))
    after_path = HERE / "armour_crossings_partial.json"
    after_report = json.loads((after_path if after_path.is_file() else HERE / "armour_crossings.json")
                              .read_text(encoding="utf-8"))
    n = {"before": counts(before_report), "after": counts(after_report)}
    groups = {}
    for r in spec["renders"]:
        groups.setdefault((r["loadout"], r["state"]), {}).setdefault(r["phase"], {})[(r["facing"], r["version"])] = r
    blocks = []
    for (loadout, state), phases in groups.items():
        cols = sorted(phases)
        facings = sorted({f for p in phases.values() for f, _v in p})
        label_w = 150
        w = label_w + len(cols) * (CELL + GAME + 12)
        h = 58 + len(facings) * 2 * (CELL + 6) + 10
        im = Image.new("RGB", (w, h), BG)
        d = ImageDraw.Draw(im)
        d.text((10, 6), f"{loadout.replace('_', ' ')}: {BLOWS[state]}", font=F_BODY, fill=TEXT)
        for c, phase in enumerate(cols):
            x = label_w + c * (CELL + GAME + 12)
            b, a = n["before"].get((f"{loadout}_{state}", phase), 0), n["after"].get((f"{loadout}_{state}", phase), 0)
            d.text((x, 32), f"phase {phase}: head points in the sleeves {b} -> {a}", font=F_SMALL, fill=MUTED)
            y = 58
            for facing in facings:
                for version, colour in (("before", BEFORE_C), ("after", AFTER_C)):
                    r = phases[phase].get((facing, version))
                    if c == 0:
                        d.text((10, y + CELL // 2 - 10), f"{version}, facing {facing}", font=F_SMALL, fill=colour)
                    if r:
                        close = Image.open(r["close"]).convert("RGBA")
                        close = close.resize((CELL, CELL), Image.LANCZOS)
                        tile = Image.new("RGBA", (CELL, CELL), (58, 62, 70, 255))
                        tile.alpha_composite(close)
                        im.paste(tile.convert("RGB"), (x, y))
                        game = Image.open(r["game"]).convert("RGBA")
                        bbox = game.getbbox() or (0, 0, game.width, game.height)
                        cx, cy = (bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2
                        half = GAME // 2
                        crop = game.crop((cx - half, cy - half, cx + half, cy + half))
                        gtile = Image.new("RGBA", (GAME, GAME), (58, 62, 70, 255))
                        gtile.alpha_composite(crop)
                        im.paste(gtile.convert("RGB"), (x + CELL + 4, y + CELL - GAME))
                    d.rectangle((x - 1, y - 1, x + CELL, y + CELL), outline=colour)
                    y += CELL + 6
        blocks.append(im)
    notes = [f"Before: the data at {spec['before']}; after: the loaded keys with his right elbow out to his side and "
             f"the lift and first downswing solved clear of his head and neck (b3/var_*.py, var_common.HEAD).",
             "Each cell: his upper body close (300 px/m) and, beside it, the game scale (57.37 px/m, 1:1), in Cycles "
             "with the sprite lights and the armour worn as the atlas renders it.",
             "Head points in the sleeves: his head and neck's vertices that come out through the armour's arm pieces "
             "(armour_check.py), per phase; before any fix the worst phases had 400 or more."]
    width = max(b.width for b in blocks)
    head = 50 + 24 * len(notes)
    sheet = Image.new("RGB", (width + 20, head + sum(b.height + 8 for b in blocks)), BG)
    d = ImageDraw.Draw(sheet)
    d.text((10, 10), TITLE, font=F_TITLE, fill=TEXT)
    for i, line in enumerate(notes):
        d.text((10, 50 + 24 * i), line, font=F_BODY, fill=MUTED)
    y = head
    for b in blocks:
        sheet.paste(b, (10, y))
        y += b.height + 8
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT, optimize=True)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
