"""Compose the review sheet of the cloak and the shield (system Python 3 with Pillow and numpy), after the renders, the
checks, the finish, the test pack and the team mask check (README.md, "Rebuild the review"):

  py -3 art/cataphract/b3/cloak/cloak_sheet.py

Reads _work/now/ and _work/cloak/ (render_identity_sprites.py's frames, finished by finish_sprites.py and packed by
build_preview_assets.py with --preserve-team-colour --team-mask-strength 0.76), _work/checks/*.json (the checks of
the sheet's groups from the same render processes), _work/checks_all/*.json (every group of both families,
cloak_review.py), _work/teammask.txt (TeamMaskChecks on both test atlases) and _work/closeups/ (cloak_review.py).
Writes review/cat_cloak_review.png and data/cloak.json.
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
        ("walk, family A (mace), phase 0", ["walk_A_p00_f1", "walk_A_p00_f3", "walk_A_p00_f5", "walk_A_p00_f6",
                                            "walk_A_p00_f7"]),
        ("gallop, family B (lance), phase 4", ["gallop_B_p04_f1", "gallop_B_p04_f3", "gallop_B_p04_f5",
                                               "gallop_B_p04_f6", "gallop_B_p04_f7"]),
        ("melee A (mace): the blow cocked back (4) and struck (8); melee B (lance): the thrust held (8)",
         ["melee_A_p04_f6", "melee_A_p08_f1", "melee_B_p08_f1", "melee_B_p08_f6"]),
        ("death A: the shield let go (11), thrown (12), down (16), lying (24)",
         ["deathA_p11_f5", "deathA_p12_f1", "deathA_p16_f1", "deathA_p24_f1", "deathA_p24_f7"])]
TINT_KEYS = ["walk_A_p00_f6", "walk_A_p00_f5"]
CLOSE = [("back", "now", "from behind, now"), ("back", "cloak", "from behind, with the cloak and the shield"),
         ("threequarter", "now", "three-quarter, now"), ("threequarter", "cloak", "three-quarter, with them"),
         ("shield", "now", "his left side, now"), ("shield", "cloak", "the shield, palette 1 (red)"),
         ("shield", "cloak_p2", "the shield, palette 2 (blue)")]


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
    d.text((a.width + 8, 22), "with the cloak and shield", font=F_SMALL, fill=ACCENT)
    tile.alpha_composite(a, (0, 44))
    tile.alpha_composite(b, (a.width + 6, 44))
    return tile


def load_checks(folder):
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((WORK / folder).glob("*.json"))}


def main():
    cl = load_checks("checks")                       # the sheet's groups, checked as rendered
    every = dict(load_checks("checks_all"), **cl)     # every group of both families (the rendered ones as rendered)
    manifests = {w: json.loads((WORK / w / "units" / "Cataphract" / "body_knight" / "manifest.json").read_text(
        encoding="utf-8")) for w in ("now", "cloak")}
    teammask = (WORK / "teammask.txt").read_text(encoding="utf-8").splitlines()
    passed = [ln for ln in teammask if ln.startswith("PASS ")]
    red, blue = PALETTE[1], PALETTE[2]
    n_frames = sum(len(keys) for _l, keys in ROWS)
    # the game-scale rows
    blocks = [(label, [pair(k, red) for k in keys]) for label, keys in ROWS]
    # the team colour copies: frames with the cloak and the shield, red and blue, neutral and the mask
    tint_rows = []
    for key in TINT_KEYS:
        colour, mask = frame("cloak", key)
        base = Image.fromarray(colour.astype(np.uint8), "RGBA")
        box = crop_box([base])
        tiles = []
        for name, im in (("palette 1 (red)", tinted(colour, mask, red)), ("palette 2 (blue)", tinted(colour, mask, blue)),
                         ("as the atlas stores it (neutral)", base),
                         ("team mask (red: team colour)", Image.fromarray(np.dstack(
                             [mask[:, :, 0], np.zeros_like(mask[:, :, 0]), np.zeros_like(mask[:, :, 0]),
                              mask[:, :, 3]]).astype(np.uint8), "RGBA"))):
            tiles.append((name, on_ground(im.crop(box), 4)))
        tint_rows.append((key, tiles))
    # the close-ups
    close = [(label, Image.open(WORK / "closeups" / f"close_{v}_{w}.png").convert("RGBA")) for v, w, label in CLOSE]
    # notes, from the checks
    worst, sworst = {}, {}
    for c in cl.values():
        for k, v in c["crossings_max"].items():
            worst[k] = max(worst.get(k, 0), v)
    for c in every.values():
        for k, v in c["shield"]["crossings_max"].items():
            sworst[k] = max(sworst.get(k, 0), v)
    cloak_shield = max(c["crossings_max"].get("shield", 0) for c in every.values())
    phys = {g: c["physics"] for g, c in cl.items()}
    cloth = next(iter(cl.values()))["cloth"]
    carry = next(iter(cl.values()))["shield"]["carry"]
    gallops = [c["shield"]["lower_third_clear_m_min"] for g, c in every.items() if g.startswith("gallop")]
    skirt, horse = min(c["skirt"] for c in gallops), min(c["horse"] for c in gallops)
    arm = {g: c["shield"]["rein_arm"] for g, c in every.items() if c["shield"]["rein_arm"]["frames_holding"]}
    bent = max(arm, key=lambda g: arm[g]["wrist_deg_max"])
    ride = max(a["wrist_deg_max"] for g, a in arm.items() if g.split("_")[0] in ("walk", "gallop", "idle"))
    drops = {g[-1]: every[g]["shield"]["drop"] for g in ("death_A", "death_B") if g in every}
    groups_all = sorted(every)

    def rider_at(g):
        """The worst frame's crossings with the rider's body and arms, and its phase."""
        c = cl[g]
        per = [a + b for a, b in zip(c["crossings_per_frame"]["torso"], c["crossings_per_frame"]["arms"])]
        k = int(np.argmax(per))
        return per[k], c["frames"][k][0]
    quiet = [g.split("_")[0] for g in ("idle_A", "walk_A", "gallop_B") if rider_at(g)[0] == 0]
    ma, mb, da = rider_at("melee_A"), rider_at("melee_B"), rider_at("death_A")
    helm = cl["death_A"]["crossings_per_frame"]["helmet"]
    shield_parts = [k for k in ("horse", "shell", "skirt", "tack", "reins", "weapon", "pennon", "plume", "helmet",
                                "torso", "arms", "legs", "cloak", "arrow", "blood") if k in sworst]
    names = {"shell": "barding shell", "skirt": "barding skirt", "tack": "saddle", "torso": "his body",
             "arms": "his arms", "legs": "his legs", "blood": "the blood"}
    land = cl["death_A"]["frames"][int(np.argmax(helm))][0]
    if da[0] and da[1] == land:
        death = (f"in death A as he lands (phase {land}), {da[0]} with his body and {max(helm)} with the aventail "
                 "pressing the cloak's top")
    else:
        death = ((f"in death A {da[0]} with his body (phase {da[1]}); " if da[0] else "in death A none with his body; ")
                 + f"as he lands (phase {land}) {max(helm)} with the aventail pressing the cloak's top")
    notes = [
        "The author: \"Can we give the cataphract a team colored cloak?\" A chlamys pinned by a gold brooch at the right "
        "shoulder, so the weapon arm stays free; it hangs from the shoulders down the back and over the cantle onto the "
        f"croup, {(cloth['ROWS'] - 1) * cloth['SEG']:.2f} m long and {cloth['HEM_SPAN']:.1f} m wide at the hem.",
        "And: \"it also had a long shield which I wanted for the Cataphract\": the long teardrop shield of sheffrator's "
        f"set (whose helmet he wears), {carry['length']:.2f} m long, the longest that fits in 5 cm steps: at "
        f"{carry['length'] + 0.05:.2f} m its point touches the barding's skirt at the horse's shoulder in the gallop; at "
        f"{carry['length']:.2f} m its lower third clears the skirt by {skirt * 1000:.0f} mm and the horse by "
        f"{horse * 100:.0f} cm in the gallop. It rides his left arm in every state: the rein fist moved out to his left, so the "
        "forearm runs outside his thigh, the arm pad on the forearm, the face turned out and a little forward, the point "
        "hanging out over the barding; the reins run to the moved fist. The lance stays couched under his right arm.",
        "Team colour, as the plume, the pennon and the cloak: all the cloak's cloth and the shield's painted face, neutral "
        "(0.67) in the colour pass and red in the mask pass, packed with --preserve-team-colour --team-mask-strength 0.76. "
        "The shield's boss, rim clips and rivets are steel at the metal standard (metallic 0.9, roughness 0.3), its back "
        "and straps leather; its colours are made from its ambient-occlusion map (it has no colour map), its normal map "
        f"kept. TeamMaskChecks on the two test atlases ({n_frames} frames each): now "
        f"{manifests['now']['teamMaskRedPixels']:,} red mask pixels, with the cloak and the shield "
        f"{manifests['cloak']['teamMaskRedPixels']:,}; {len(passed)} of 2 PASS (the mask pages agree with the manifests).",
        f"Cloth: semi-rigid, like the barding. {cloth['ROWS']} x {cloth['COLS']} nodes that do not stretch, stiff across and "
        f"a little against bending, damped, with friction where it rests; a {cloth['SHAPE_HZ']['both']:g} Hz spring holds it "
        "near its drape at rest as the rider's chest and the horse's back carry it, so it lags and sways. It rests on the "
        "rider's back and shoulders, the cantle, the barding and the croup, and keeps off the weapon and the plume. The "
        f"shield is one of its colliders ({cloth['PLATE_CLEAR'] * 100:.0f} cm round the board): its left edge drapes "
        f"behind or over the shield, {cloak_shield} crossings between them in any frame of any group.",
        f"Loops as the barding's ({cloth['LOOP_CYCLES']} times round, the last kept): the idle settles (the hem moves at "
        f"most {phys['idle_A']['largest_step_mm']:.0f} mm between phases); walk {phys['walk_A']['largest_step_mm']:.0f} mm, "
        f"gallop {phys['gallop_B']['largest_step_mm']:.0f} mm, melee "
        f"{max(phys['melee_A']['largest_step_mm'], phys['melee_B']['largest_step_mm']):.0f} mm. In a death the cloak falls "
        "with him: it streams behind as he is thrown, then lies spread on the ground beyond his head. The shield drops "
        f"from his arm as he lets go of the reins (death A after phase {drops['A']['let_go_after_phase']}, B after "
        f"{drops['B']['let_go_after_phase']}), flung out to his left ({drops['A']['throw_m_per_s']:.1f} and "
        f"{drops['B']['throw_m_per_s']:.1f} m/s: the least throw that keeps it clear), and lies face up on the ground, "
        "clear of the horse as it goes down.",
        f"Crossings (triangle pairs, worst frame). The shield, every frame of every group of both families "
        f"({len(groups_all)} groups: idle, walk, gallop, melee, celebrate, both deaths): "
        f"{', '.join(f'{names.get(k, k)} {sworst[k]}' for k in shield_parts)}. The cloak, every frame of each group "
        f"on this sheet: horse {worst.get('horse', 0)}, barding shell {worst.get('shell', 0)} and skirt "
        f"{worst.get('skirt', 0)}, plume {worst.get('plume', 0)}, pennon {worst.get('pennon', 0)}, weapon "
        f"{worst.get('weapon', 0)}, saddle {worst.get('tack', 0)}, shield {worst.get('shield', 0)}. With the rider: "
        f"none in the {', '.join(quiet)}; in each melee one frame where his shoulder rises into the neckline ({ma[0]} at "
        f"melee A phase {ma[1]}, {mb[0]} at melee B phase {mb[1]}); {death}.",
        f"The rein arm with the shield: the wrist bends at most {arm[bent]['wrist_deg_max']:.0f} deg "
        f"({bent.replace('_', ' ')}), at most {ride:.0f} deg in the ride and the idle.",
        "Opt-in and not in the game: new files only (art/cataphract/b3/cloak/); cat_common, the builders and the atlas's "
        "unit module are unchanged. Game scale: 57.37 px/m shown 3x, Cycles as the atlas renders it, in the game's "
        "palette 1 by its shader equation. Close-ups: Cycles, the sprite rig's light, 260 px/m."]
    # layout
    pad = 16
    width = max(sum(t.width for t in tiles) + pad * (len(tiles) + 1) for _l, tiles in blocks)
    width = max(width, max(sum(t.width for _n, t in tiles) + pad * 5 for _k, tiles in tint_rows),
                sum(im.width for _n, im in close) + pad * (len(close) + 1))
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
    tint_h = sum(max(t.height for _n, t in tiles) + 70 for _k, tiles in tint_rows)
    close_h = max(im.height for _n, im in close) + 70
    sheet = Image.new("RGBA", (width, head_h + rows_h + tint_h + close_h + 40), BG + (255,))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 14), "Cataphract: a team-coloured cloak and the long teardrop shield, for the author's review",
           font=F_TITLE, fill=TEXT)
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
    for key, tiles in tint_rows:
        d.text((pad, y + 6), f"Team colour: {key.replace('_p', ' phase ').replace('_f', ', facing ')}, with the cloak "
                             "and the shield, 4x", font=F_HEAD, fill=ACCENT)
        x = pad
        for name, t in tiles:
            d.text((x, y + 36), name, font=F_SMALL, fill=MUTED)
            sheet.alpha_composite(t, (x, y + 58))
            x += t.width + pad
        y += max(t.height for _n, t in tiles) + 70
    d.text((pad, y + 6), "Close up: walk, family A, phase 0: from behind (facing 7), the three-quarter view and his left "
                         "side (facing 5), palette 1 unless named", font=F_HEAD, fill=ACCENT)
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
        "shield": {"carry": carry, "every_group": {
            g: {k: c["shield"][k] for k in ("crossings_max", "lowest_above_ground_m_min", "lower_third_clear_m_min",
                                            "rein_arm", "drop") if k in c["shield"]} for g, c in every.items()},
            "cloak_crossings_max": {g: c["crossings_max"].get("shield", 0) for g, c in every.items()}},
        "team_mask": {w: {k: manifests[w][k] for k in ("teamColour", "teamMaskStrength", "teamMaskRedPixels")}
                      for w in ("now", "cloak")},
        "team_mask_checks": teammask, "frames": {label: keys for label, keys in ROWS}, "tint_frames": TINT_KEYS,
        "palette": {"1": red, "2": blue}}, indent=1), encoding="utf-8")
    print("wrote", OUT, sheet.size, "and", DATA)


if __name__ == "__main__":
    main()
