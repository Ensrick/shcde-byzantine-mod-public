"""Assemble actual Cycles stills, without repainting or relighting them."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def font(size):
    for family in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def sheet(rows, output, title, footer, tile=(440, 450)):
    loaded = [[(label, Image.open(path).convert("RGBA")) for label, path in row] for row in rows]
    bounds = [im.getchannel("A").getbbox() for row in loaded for _, im in row]
    assert all(bounds), "A render is blank"
    crop = (max(0, min(b[0] for b in bounds)-12), max(0, min(b[1] for b in bounds)-12),
            min(640, max(b[2] for b in bounds)+12), min(640, max(b[3] for b in bounds)+12))
    width, height = tile
    canvas = Image.new("RGB", (width*len(rows[0])+40, (height+38)*len(rows)+132), (48, 51, 54))
    draw = ImageDraw.Draw(canvas)
    draw.text((22, 18), title, font=font(26), fill=(244, 245, 246))
    for row_index, row in enumerate(loaded):
        assert len(row) == len(rows[0])
        for col_index, (label, image) in enumerate(row):
            x, y = 20+width*col_index, 72+(height+38)*row_index
            render = image.crop(crop)
            render.thumbnail((width-24, height-10), Image.Resampling.LANCZOS)
            canvas.paste(render, (x+(width-render.width)//2, y+(height-render.height)//2), render)
            draw.text((x+12, y+height), label, font=font(18), fill=(225, 228, 230))
    draw.text((22, canvas.height-34), footer, font=font(16), fill=(177, 183, 188))
    canvas.save(output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mounted", type=Path)
    parser.add_argument("foot", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--proof", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    styles = (("Templar / red", "templar_red"), ("Hospitaller / red", "hospitaller_red"),
              ("Jerusalem / blue", "jerusalem_blue"))
    sheet([[(label, args.mounted/(stem+"_"+view+".png")) for label, stem in styles]
           for view in ("quarter", "close")], args.output/"Mounted_Crusader_Lance_Shield_R1.png",
          "Mounted Crusader - Lance, Shield and Cloth-over-Mail Barding",
          "Static fitting review. No riding animation or new cloth simulation is baked in this candidate.")
    views = ("front", "left", "rear", "right", "quarter", "opposite")
    sheet([[(label+" / "+view, args.mounted/(stem+"_"+view+".png")) for view in views]
           for label, stem in styles], args.output/"Mounted_Crusader_Lance_Shield_R1_All_Angles.png",
          "Mounted Crusader - Six Views of Each Appearance",
          "Actual Cycles sprite lighting. All silhouettes shown at one scale.", tile=(320, 350))
    foot_rows = [[(team.title()+" / "+view, args.foot/(team+"_"+view+".png")) for team in ("blue", "red", "black")]
                 for view in ("front", "quarter", "rear")]
    if args.proof:
        foot_rows.insert(2, [(team.title()+" / true side", args.proof/(team+"_side.png")) for team in ("blue", "red", "black")])
    sheet(foot_rows, args.output/"Jerusalem_Quartered_Team_Outfit_R1.png",
          "Jerusalem - Quartered White / Team Colour, Counterchanged Five-Cross Emblem",
          "Native game RGB. Original on-foot ready pose and geometry retained. Material candidate only.", tile=(440, 420))
    if args.proof:
        sheet([[('Frozen white-cloth input / '+view, args.proof/("before_"+view+".png")),
                ('Jerusalem blue / '+view, args.foot/("blue_"+view+".png"))] for view in ("front", "quarter")],
              args.output/"Jerusalem_Quartered_Before_After_R1.png", "Jerusalem - Matched Before / After",
              "Identical source pose, geometry, camera, Cycles lights and exposure; material edits only.")
        sheet([[('Arms / '+view, args.proof/("arms_"+view+".png")) for view in pair]
               for pair in (("front", "left"), ("right", "quarter"))],
              args.output/"Mounted_Crusader_Arms_Diagnostic_R1.png", "Mounted Crusader - Unobstructed Static Arms",
              "Shield, mantle and cape hidden only in these diagnostic renders. Not motion or full contact approval.")
        native = Image.new("RGB", (1210, 1000), (48, 51, 54))
        draw = ImageDraw.Draw(native)
        draw.text((20, 15), "Jerusalem - Actual Native Scale and 4x Nearest-Neighbour", font=font(24), fill="white")
        for row, view in enumerate(("front", "quarter")):
            for col, team in enumerate(("blue", "red", "black")):
                render = Image.open(args.proof/(team+"_native_"+view+".png")).convert("RGBA")
                bounds = render.getchannel("A").getbbox()
                assert bounds, "Blank native proof"
                crop = render.crop(bounds)
                x, y = 20+col*395, 68+row*440
                native.paste(crop, (x+8, y+300-crop.height), crop)
                large = crop.resize((crop.width*4, crop.height*4), Image.Resampling.NEAREST)
                assert large.width <= 310 and large.height <= 400
                native.paste(large, (x+80, y+405-large.height), large)
                draw.text((x, y+413), team.title()+" / "+view, font=font(17), fill="white")
        draw.text((20, 971), "Existing foot carrier density: 20.553074 pixels/scene unit. Not an installed sprite atlas.", font=font(16), fill=(177, 183, 188))
        native.save(args.output/"Jerusalem_Quartered_Native_Size_R1.png")
        deltas = {}
        for view in ("front", "quarter"):
            before = Image.open(args.proof/("before_"+view+".png")).getchannel("A")
            after = Image.open(args.foot/("blue_"+view+".png")).getchannel("A")
            assert before.size == after.size
            deltas[view] = max(abs(a-b) for a, b in zip(before.getdata(), after.getdata()))
        (args.proof/"pixel_checks.json").write_text(json.dumps({"before_after_alpha_max_delta": deltas,
            "native_proofs": 6, "native_scale_resampled": False}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
