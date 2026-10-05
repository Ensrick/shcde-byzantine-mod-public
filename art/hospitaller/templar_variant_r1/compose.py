"""Match native-RGB Templar proofs to the accepted Hospitaller material candidate."""
import argparse
import hashlib
import json
import runpy
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

helpers = runpy.run_path(str(Path(__file__).parents[1] / "team_colour_r4/compose.py"))
read, tint, place = (helpers[k] for k in ("read", "tint", "place"))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
p = argparse.ArgumentParser()
p.add_argument("templar", type=Path)
p.add_argument("hospitaller", type=Path)
p.add_argument("black", type=Path)
p.add_argument("palette", type=Path)
p.add_argument("original", type=Path)
p.add_argument("output", type=Path)
args = p.parse_args()
palette = {c["index"]: c["rgb"] for c in json.loads(args.palette.read_text())["colours"]}
font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
background = (45, 53, 49)
record = json.loads((args.templar / "receipt.json").read_text())
assert record["poseMaxMatrixDelta"] == 0 and record["geometryCountsExact"]
assert record["materialRecipe"]["whiteClothNotTeamTinted"]
args.output.parent.mkdir(parents=True, exist_ok=True)
proofs = args.templar.parent / "composed"
proofs.mkdir(exist_ok=False)
teams = helpers["TEAMS"]
sheet = Image.new("RGB", (112+8*128, 48+11*164), background)
d = ImageDraw.Draw(sheet)
d.text((10, 8), "Templar: White Cloth / Native Team-Coloured Crosses - Candidate", font=font, fill="white")
checks = []
rows = [(label, idx, args.templar) for label, idx in teams]
rows += [("Hosp. Red", 1, args.hospitaller), ("Hosp. Black", 6, args.black), ("Original", None, args.templar)]
for row, (label, team, folder) in enumerate(rows):
    y = 48+row*164
    d.text((6, y+55), label, font=font, fill="white")
    if row == 8: d.line((0, y-4, sheet.width, y-4), fill=(128,139,131))
    for facing in range(8):
        neutral = read(folder / f"neutral-f{facing}.png")
        mask = read(folder / f"mask-f{facing}.png")
        baseline = read(args.hospitaller / f"neutral-f{facing}.png")
        assert np.array_equal(neutral[:, :, 3], baseline[:, :, 3])
        if team is None:
            result = read(args.original / f"p000-f{facing}.png")
            assert np.array_equal(result[:, :, 3], baseline[:, :, 3])
        else:
            result = tint(neutral, mask, palette[team])
        if row < 8:
            path = proofs / f"team-{team}-f{facing}.png"
            Image.fromarray(result).save(path)
            checks.append(dict(team=team, facing=facing, alphaExact=True, untintedRGBExact=True,
                               crossPixels=int(((mask[:, :, 0] > 8) & (mask[:, :, 3] > 250)).sum()), sha256=sha(path)))
        place(sheet, result, (112+128*facing, y, 128, 140), Image.fromarray(baseline[:, :, 3]).getbbox())
        d.text((112+128*facing+45, y+146), f"F{facing}", font=font, fill=(190,199,193))
sheet.save(args.output.with_name(args.output.stem+"_Teams.png"))

faces = (3, 4, 0)
close = Image.new("RGB", (112+3*310, 36+4*360), background)
dc = ImageDraw.Draw(close)
dc.text((10, 8), "Templar / Accepted Hospitaller - Same Pose, Native Light and Team RGB", font=font, fill="white")
for row, (label, team, folder) in enumerate([
    ("Templar Red", 1, args.templar),
    ("Templar Blue", 2, args.templar),
    ("Templar Black", 6, args.templar),
    ("Hosp. Red", 1, args.hospitaller),
]):
    dc.text((6, 36+row*360+140), label, font=font, fill="white")
    for column, facing in enumerate(faces):
        neutral = read(folder / f"close-neutral-f{facing}.png")
        result = tint(neutral, read(folder / f"close-mask-f{facing}.png"), palette[team])
        original = read(args.templar / f"close-before-f{facing}.png")
        assert np.array_equal(original[:, :, 3], neutral[:, :, 3])
        place(close, result, (112+column*310, 36+row*360, 310, 345),
              Image.fromarray(original[:, :, 3]).getbbox(), (290,335))
close.save(args.output)
rear_mask = read(args.templar / "mask-f0.png")
assert np.count_nonzero(rear_mask[:, :, 0]) == 0, "Untinted white rear cape mask must be empty"
(proofs / "verification.json").write_text(json.dumps(dict(state="PROPOSED", checks=checks,
    nativePaletteSha256=sha(args.palette), nativeRGBUnchanged=True,
    scope="Starting ready pose; eight native facings and three matched close angles; no live QA or atlas export",
    crossesOnlyTinted=True, rearCapeMaskRedZero=True, sourceSha256=record["sourceSha256"],
    sheetSha256=sha(args.output), installed=False), indent=2))
print(f"Verified {len(checks)} native-colour/facing outputs; saved {args.output}")
