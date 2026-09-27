"""Compose the cloak's review sheet (system Python 3 with Pillow and numpy), after the renders, the finish, the test
pack and the team mask check (README.md, "Rebuild the review"):

  py -3 art/cataphract/b3/cloak/cloak_sheet.py

Reads _work/now/ and _work/cloak/ (render_identity_sprites.py's frames, finished by finish_sprites.py and packed by
build_preview_assets.py with --preserve-team-colour --team-mask-strength 0.76), _work/checks/*.json (the cloak's
checks from the same render processes), _work/teammask.txt (TeamMaskChecks on both test atlases) and
_work/closeups/ (cloak_review.py). Writes review/cat_cloak_review.png and data/cloak.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "runtime" / "preview" / "tools"))
from preview_hoplite_team_colour import PALETTE  # noqa: E402  (the game's palette, read from the installed game)

WORK = HERE / "_work"
OUT = HERE / "review" / "cat_cloak_review.png"
DATA = HERE / "data" / "cloak.json"
STRENGTH = 0.76
SCALE = 3
GROUND, BG, TEXT, MUTED, ACCENT = (128, 112, 80), (20, 20, 22), (236, 236, 236), (172, 174, 180), (242, 196, 92)
ROWS = [("idle, family A (mace), phase 1", ["idle_A_p01_f1", "idle_A_p01_f3", "idle_A_p01_f6", "idle_A_p01_f7"]),
        ("walk, family A (mace), phase 0", ["walk_A_p00_f1", "walk_A_p00_f3", "walk_A_p00_f6", "walk_A_p00_f7"]),
        ("gallop, family B (lance), phase 4", ["gallop_B_p04_f1", "gallop_B_p04_f3", "gallop_B_p04_f6",
                                               "gallop_B_p04_f7"]),
        ("melee A (mace): the blow cocked back (4) and struck (8); melee B (lance): the thrust held (8)",
         ["melee_A_p04_f6", "melee_A_p08_f1", "melee_B_p08_f1", "melee_B_p08_f6"]),
        ("death A: thrown (12), down (16), lying (24)", ["deathA_p12_f1", "deathA_p16_f1", "deathA_p24_f1",
                                                         "deathA_p24_f7"])]
TINT_KEY = "walk_A_p00_f6"


def font(size, bold=False):
    for name in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY, F_SMALL = font(28, True), font(20, True), font(16), font(14)


def frame(which, key):
    group = key.rsplit("_p", 1)[0]
    d = WORK / which / "frames" / group
    return (np.asarray(Image.open(d / f"{key}.png").convert("RGBA"), dtype=np.float64),
            np.asarray(Image.open(d / f"{key}_m.png").convert("RGBA"), dtype=np.float64))


def tinted(colour, mask, team):
    """The game's shader: colour x ((1 - m) + m x team), m = the mask's red x the packed strength."""
    red = np.rint(mask[:, :, 0:1] * STRENGTH) / 255.0
    out = colour.copy()
    out[:, :, :3] = np.rint(colour[:, :, :3] * ((1.0 - red) + red * np.array(team)))
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def crop_box(images, pad=4):
    boxes = [im.getchannel("A").getbbox() for im in images]
    boxes = [b for b in boxes if b]
    x0, y0 = min(b[0] for b in boxes) - pad, min(b[1] for b in boxes) - pad
    x1, y1 = max(b[2] for b in boxes) + pad, max(b[3] for b in boxes) + pad
    w, h = images[0].size
    return max(0, x0), max(0, y0), min(w, x1), min(h, y1)


def on_ground(im, scale):
    tile = Image.new("RGBA", im.size, GROUND + (255,))
    tile.alpha_composite(im)
    return tile.resize((im.width * scale, im.height * scale), Image.NEAREST)


def pair(key, team):
    now, cloak = (tinted(*frame(w, key), team) for w in ("now", "cloak"))
    box = crop_box([now, cloak])
    a, b = on_ground(now.crop(box), SCALE), on_ground(cloak.crop(box), SCALE)
    tile = Image.new("RGBA", (a.width + b.width + 6, a.height + 44), BG + (255,))
    d = ImageDraw.Draw(tile)
    facing = key.rsplit("_f", 1)[1]
    d.text((2, 2), f"{key.rsplit('_f', 1)[0].replace('_p', ' phase ')}, facing {facing}", font=F_SMALL, fill=MUTED)
    d.text((2, 22), "now", font=F_SMALL, fill=ACCENT)
    d.text((a.width + 8, 22), "with the cloak", font=F_SMALL, fill=ACCENT)
    tile.alpha_composite(a, (0, 44))
    tile.alpha_composite(b, (a.width + 6, 44))
    return tile


def main():
    checks = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((WORK / "checks").glob("*.json"))}
    manifests = {w: json.loads((WORK / w / "units" / "Cataphract" / "body_knight" / "manifest.json").read_text(
        encoding="utf-8")) for w in ("now", "cloak")}
    teammask = (WORK / "teammask.txt").read_text(encoding="utf-8").splitlines()
    passed = [ln for ln in teammask if ln.startswith("PASS ")]
    red, blue = PALETTE[1], PALETTE[2]
    # the game-scale rows
    blocks = []
    for label, keys in ROWS:
        tiles = [pair(k, red) for k in keys]
        blocks.append((label, tiles))
    # the team colour copies: one frame with the cloak, red and blue, and the mask
    colour, mask = frame("cloak", TINT_KEY)
    base = Image.fromarray(colour.astype(np.uint8), "RGBA")
    box = crop_box([base])
    tint_tiles = []
    for name, im in (("palette 1 (red)", tinted(colour, mask, red)), ("palette 2 (blue)", tinted(colour, mask, blue)),
                     ("as the atlas stores it (neutral)", base),
                     ("team mask (red: team colour)", Image.fromarray(np.dstack([mask[:, :, 0], np.zeros_like(mask[:, :, 0]),
                                                                                 np.zeros_like(mask[:, :, 0]),
                                                                                 mask[:, :, 3]]).astype(np.uint8), "RGBA"))):
        tint_tiles.append((name, on_ground(im.crop(box), 4)))
    # the close-ups
    close = [(f"{v} ({'now' if w == 'now' else 'with the cloak'})", Image.open(WORK / "closeups" / f"close_{v}_{w}.png")
              .convert("RGBA")) for v in ("back", "threequarter") for w in ("now", "cloak")]
    # notes, from the checks the render processes wrote
    cl = checks
    worst = {}
    for g, c in cl.items():
        for k, v in c["crossings_max"].items():
            worst[k] = max(worst.get(k, 0), v)
    phys = {g: c["physics"] for g, c in cl.items()}
    cloth = next(iter(cl.values()))["cloth"]

    def rider_at(g):
        """The worst frame's crossings with the rider's body and arms, and its phase."""
        c = cl[g]
        per = [a + b for a, b in zip(c["crossings_per_frame"]["torso"], c["crossings_per_frame"]["arms"])]
        k = int(np.argmax(per))
        return per[k], c["frames"][k][0]
    quiet = [g.split("_")[0] for g in ("idle_A", "walk_A", "gallop_B") if rider_at(g)[0] == 0]
    ma, mb, da = rider_at("melee_A"), rider_at("melee_B"), rider_at("death_A")
    helm = cl["death_A"]["crossings_per_frame"]["helmet"]
    notes = [
        "The author: \"Can we give the cataphract a team colored cloak?\" A chlamys pinned by a gold brooch at the right "
        "shoulder, so the weapon arm stays free; it hangs from the shoulders down the back and over the cantle onto the "
        f"croup, {(cloth['ROWS'] - 1) * cloth['SEG']:.2f} m long and {cloth['HEM_SPAN']:.1f} m wide at the hem.",
        "All the cloth is team colour, as the plume and the pennon: neutral (0.67) in the colour pass, red in the mask pass, "
        f"packed with --preserve-team-colour --team-mask-strength 0.76. TeamMaskChecks on the two test atlases (20 frames "
        f"each): now {manifests['now']['teamMaskRedPixels']:,} red mask pixels, with the cloak "
        f"{manifests['cloak']['teamMaskRedPixels']:,}; {len(passed)} of 2 PASS (the mask pages agree with the manifests).",
        f"Cloth: semi-rigid, like the barding. {cloth['ROWS']} x {cloth['COLS']} nodes that do not stretch, stiff across and "
        f"a little against bending, damped, with friction where it rests; a {cloth['SHAPE_HZ']['both']:g} Hz spring holds it "
        "near its drape at rest as the rider's chest and the horse's back carry it, so it lags and sways. It rests on the "
        "rider's back and shoulders, the cantle, the barding and the croup, and keeps off the weapon and the plume.",
        f"Loops as the barding's ({cloth['LOOP_CYCLES']} times round, the last kept): the idle settles (the hem moves at "
        f"most {phys['idle_A']['largest_step_mm']:.0f} mm between phases); walk {phys['walk_A']['largest_step_mm']:.0f} mm, "
        f"gallop {phys['gallop_B']['largest_step_mm']:.0f} mm, melee "
        f"{max(phys['melee_A']['largest_step_mm'], phys['melee_B']['largest_step_mm']):.0f} mm. In a death it falls with "
        "him: it streams behind as he is thrown, then lies spread on the ground beyond his head.",
        f"Crossings (triangle pairs, worst frame; every frame of each group on this sheet): horse {worst.get('horse', 0)}, "
        f"barding shell {worst.get('shell', 0)} and skirt {worst.get('skirt', 0)}, plume {worst.get('plume', 0)}, pennon "
        f"{worst.get('pennon', 0)}, weapon {worst.get('weapon', 0)}, saddle {worst.get('tack', 0)}. With the rider: none in "
        f"the {', '.join(quiet)}; in each melee one frame where his shoulder rises into the neckline ({ma[0]} at melee A "
        f"phase {ma[1]}, {mb[0]} at melee B phase {mb[1]}); in death A as he lands (phase {da[1]}) {da[0]} with his back and "
        f"{max(helm)} with the aventail pressing the cloak's top.",
        "Opt-in and not in the game: new files only (art/cataphract/b3/cloak/); cat_common, the builders and the atlas's "
        "unit module are unchanged. Game scale: 57.37 px/m shown 3x, Cycles as the atlas renders it, in the game's "
        "palette 1 by its shader equation. Close-ups: Cycles, the sprite rig's light, 260 px/m."]
    # layout
    pad = 16
    width = max(sum(t.width for t in tiles) + pad * (len(tiles) + 1) for _l, tiles in blocks)
    width = max(width, sum(t.width for _n, t in tint_tiles) + pad * 5, sum(im.width for _n, im in close) + pad * 5)
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines = []
    for n in notes:                                   # wrap each note to the sheet's width
        words, cur = n.split(" "), ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if probe.textlength(trial, font=F_BODY) > width - 2 * pad and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = trial
        lines.append(cur)
        lines.append("")
    head_h = 60 + 22 * len(lines)
    rows_h = sum(max(t.height for t in tiles) + 40 for _l, tiles in blocks)
    tint_h = max(t.height for _n, t in tint_tiles) + 70
    close_h = max(im.height for _n, im in close) + 70
    sheet = Image.new("RGBA", (width, head_h + rows_h + tint_h + close_h + 40), BG + (255,))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 14), "Cataphract: a team-coloured cloak, for the author's review", font=F_TITLE, fill=TEXT)
    y = 60
    for ln in lines:
        d.text((pad, y), ln, font=F_BODY, fill=MUTED)
        y += 22
    y = head_h
    for label, tiles in blocks:
        d.text((pad, y + 6), label, font=F_HEAD, fill=ACCENT)
        x = pad
        for t in tiles:
            sheet.alpha_composite(t, (x, y + 34))
            x += t.width + pad
        y += max(t.height for t in tiles) + 40
    d.text((pad, y + 6), f"Team colour: {TINT_KEY.replace('_p', ' phase ').replace('_f', ', facing ')}, with the cloak, "
                         "4x", font=F_HEAD, fill=ACCENT)
    x = pad
    for name, t in tint_tiles:
        d.text((x, y + 36), name, font=F_SMALL, fill=MUTED)
        sheet.alpha_composite(t, (x, y + 58))
        x += t.width + pad
    y += tint_h
    d.text((pad, y + 6), "Close up: walk, family A, phase 0, from behind (facing 7) and the three-quarter view, "
                         "palette 1", font=F_HEAD, fill=ACCENT)
    x = pad
    for name, im in close:
        d.text((x, y + 36), name, font=F_SMALL, fill=MUTED)
        tile = Image.new("RGBA", im.size, (62, 64, 69, 255))
        tile.alpha_composite(im)
        sheet.alpha_composite(tile, (x, y + 58))
        x += im.width + pad
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(OUT, optimize=True)
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps({
        "groups": {g: {k: c[k] for k in ("frames", "physics", "crossings_max", "lowest_above_ground_m_min")}
                   for g, c in cl.items()},
        "team_mask": {w: {k: manifests[w][k] for k in ("teamColour", "teamMaskStrength", "teamMaskRedPixels")}
                      for w in ("now", "cloak")},
        "team_mask_checks": teammask, "frames": {label: keys for label, keys in ROWS}, "tint_frame": TINT_KEY,
        "palette": {"1": red, "2": blue}}, indent=1), encoding="utf-8")
    print("wrote", OUT, sheet.size, "and", DATA)


if __name__ == "__main__":
    main()
