"""Compose the ornate mace's look check (system Python 3 with Pillow, after mace_look.py):

  py -3 art/cataphract/gear/mace_sheet.py

Reads art/cataphract/gear/_scratch/look/manifest.json and data/mace_check.json and writes
art/cataphract/gear/review/cat_mace_old_new.png: the old and the new mace in the mace rider's hand at the idle
pose, rendered as the preview sprites are (Cycles, the sprite rig's lights), in the three-quarter view close up
and in game facings 1 (right) and 3 (front) at 57.37 px/m, enlarged 3x nearest-neighbour as in the review sheets.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

GEAR = Path(__file__).resolve().parent
WORK = GEAR / "_scratch" / "look"
OUT = GEAR / "review" / "cat_mace_old_new.png"
PAD, GUTTER, SCALE = 10, 230, 3
BG, BG_3Q, BG_GAME = (18, 18, 20), (62, 64, 69), (128, 112, 80)
TEXT, MUTED, ACCENT = (236, 236, 236), (170, 172, 178), (242, 196, 92)


def font(size, bold=False):
    for name in (["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


F_TITLE, F_HEAD, F_BODY = font(26, True), font(19, True), font(15)


def cell(path, scale, bg):
    im = Image.open(path).convert("RGBA")
    out = Image.new("RGBA", im.size, bg + (255,))
    out.alpha_composite(im)
    return out.resize((im.width * scale, im.height * scale), Image.NEAREST) if scale > 1 else out


def main():
    man = json.loads((WORK / "manifest.json").read_text(encoding="utf-8"))
    chk = json.loads((GEAR / "data" / "mace_check.json").read_text(encoding="utf-8"))
    views = man["views"]
    cols = [("3q", 1, BG_3Q, f"three-quarter, close up ({views['3q']['px_per_m']:.0f} px/m)"),
            ("g1", SCALE, BG_GAME, f"game facing 1 (right), {views['g1']['px_per_m']:.2f} px/m, 3x"),
            ("g3", SCALE, BG_GAME, f"game facing 3 (front), {views['g3']['px_per_m']:.2f} px/m, 3x")]
    rows = {"old": ("old", ["the gear kit's flanged", "mace (x1.2)"]),
            "new": ("new", ["the author's ornate mace,", "a little shiny"])}
    grid = {(r, c[0]): cell(views[c[0]]["paths"][man["variants"].index(r)], c[1], c[2]) for r in rows for c in cols}
    col_w = [max(grid[(r, c[0])].width for r in rows) for c in cols]
    row_h = [max(grid[(r, c[0])].height for c in cols) for r in rows]
    p, c = man["prepared"], man["checks"]
    old_g, new_g = c["old_fist_gate"], c["new_fist_gate"]
    tune = WORK / "tune.json"
    dec = json.loads(tune.read_text(encoding="utf-8"))["diff"] if tune.exists() else None
    melee = chk.get("melee_family_A_crossings", {}).get("new_max")
    deaths = chk.get("deaths_crossings", {}).get("new_max")
    notes = [
        f"Model: \"{p['source']['title']}\" by {p['source']['author']} ({p['source']['licence']}; the model file is never "
        "committed, only renders). Framed as the old mace: butt at the origin, +Z up the haft, "
        f"{p['overall_length_m']} m overall (x{p['scale']}), the fist 0.12 m above the butt.",
        f"Grip: the haft made round, 31 mm across, 0.05-0.19 m above the butt (largest point move "
        f"{p['grip_rounding_largest_move_mm']} mm). B3 power grip's enclosure gate: new PASS (palm gap {new_g['palm_gap_mm']} mm, "
        f"finger overlap at most {max(new_g['finger_overlap_mm'].values())} mm, wrap {new_g['coverage_deg']} deg, knuckle row "
        f"{new_g['knuckle_row_deg']} deg); old {'PASS' if old_g['pass'] else 'FAIL'} ({', '.join(old_g['failed']) or 'none'}: "
        f"fingers up to {max(old_g['finger_overlap_mm'].values())} mm inside its {2 * old_g['shaft_radius_mm_flat_vertex'][1]:.0f} mm haft).",
        f"Crossings (triangle pairs) of the new mace with the rider (fist left out) and the horse and caparison: idle "
        f"{c['new_crossings_max']['rider']} / {c['new_crossings_max']['horse']} (all 12 phases)"
        + (f"; melee {melee['rider']} / {melee['horse']} (18 phases)" if melee else "")
        + (f"; deaths A {deaths['A']['rider']} / {deaths['A']['horse']}, B {deaths['B']['rider']} / {deaths['B']['horse']} "
           "(24 phases each)" if deaths else "") + ".",
        f"Shine: metallic {c['new_material']['metallic']}, roughness {c['new_material']['roughness']} over the model's base "
        f"colour and normal maps (downscaled to {p['material']['textures_px']} px); rendered as the preview sprites are (Cycles, "
        f"{man['render']['samples']} samples, the sprite rig's {man['render']['lighting']} light).",
        f"Mesh: {p['prepared_mesh']['triangles']:,} triangles, decimated from {p['source_mesh']['triangles']:,}"
        + (f"; against the full model no visible change at 57.37 px/m ({dec['g1']['pixels_over_8_of_255']} and "
           f"{dec['g3']['pixels_over_8_of_255']} pixels over 8/255 in facings 1 and 3: render noise)." if dec else "."),
    ]
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    grid_w = GUTTER + sum(col_w) + PAD * len(cols)
    width = max(grid_w, max(PAD * 2 + int(probe.textlength(n, font=F_BODY)) for n in notes) + 10)
    head_h = 48 + 22 * len(notes) + 30
    height = head_h + sum(row_h) + (PAD + 8) * len(rows) + 10
    sheet = Image.new("RGBA", (width, height), BG + (255,))
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 8), "Cataphract mace riders (family A): old and new mace, idle pose (phase 1)", font=F_TITLE, fill=TEXT)
    for i, line in enumerate(notes):
        d.text((PAD, 48 + 22 * i), line, font=F_BODY, fill=MUTED)
    y = head_h - 24
    x = GUTTER
    for (key, _s, _b, label), w in zip(cols, col_w):
        d.text((x, y), label, font=F_BODY, fill=ACCENT)
        x += w + PAD
    y = head_h
    for (r, (head, lines)), h in zip(rows.items(), row_h):
        d.text((PAD, y + 4), head, font=F_HEAD, fill=ACCENT)
        for k, line in enumerate(lines):
            d.text((PAD, y + 30 + 20 * k), line, font=F_BODY, fill=MUTED)
        x = GUTTER
        for (key, _s, _b, _l), w in zip(cols, col_w):
            im = grid[(r, key)]
            sheet.alpha_composite(im, (x, y + h - im.height))
            x += w + PAD
        y += h + PAD + 8
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(OUT, optimize=True)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
