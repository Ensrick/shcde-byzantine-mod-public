"""Pack the review's rider-layer frames into a small test atlas per variant, for TeamMaskChecks (system Python with
Pillow, from the repository root, after render_review.py's layer and mask passes of the ride and the shot):

  py -3 art/border_rider_warrior/test_atlas.py

For "now" and "shield": the gallop's phases 1 and 5 and the shot's 20 and 22 at facings 1, 3, 5 and 7, as his atlas's
rider layer (body_horse_archer_top) renders them, each cropped to what it shows and set on one page; the mask page
made from the team-mask ID pass by his own team_mask_pixels.from_id (art/border_rider, only read: red at 0.76 where
the ID is white, alpha from the frame), and a manifest in the preview format that states teamColour,
teamMaskStrength and teamMaskRedPixels. Into _work/review/<variant>/test_atlas/body_horse_archer_top/; then:

  dotnet run -c Release --project art/border_rider_warrior/teammask -- <both atlas folders>
"""
import json
import sys
from hashlib import sha256
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "border_rider"))
import team_mask_pixels  # noqa: E402

WORK = HERE / "_work" / "review"
FRAMES = [f"{state}_{p:02d}_f{f}" for state, phases in (("ride", (1, 5)), ("shot", (20, 22))) for p in phases
          for f in (1, 3, 5, 7)]
COLOUR = {"now": "pale tunic skirt and cloth sleeves (his team_mask.py); review test atlas",
          "shield": "warrior outfit's tunic (skirt, hem and sleeves) and the Chi-Rho shield's face; review test atlas"}
PAD = 2


def red_pixels(image):
    return sum(image.getchannel("R").histogram()[1:])


def pack(variant):
    crops = []
    for name in FRAMES:
        beauty = Image.open(WORK / variant / "layer" / f"{name}.png").convert("RGBA")
        ident = Image.open(WORK / variant / "mask" / f"{name}.png").convert("RGBA")
        box = beauty.getchannel("A").getbbox()
        crops.append((beauty.crop(box), team_mask_pixels.from_id(beauty.crop(box), ident.crop(box))))
    width = sum(c.width for c, _m in crops) + PAD * (len(crops) + 1)
    height = max(c.height for c, _m in crops) + 2 * PAD
    page, mask = Image.new("RGBA", (width, height)), Image.new("RGBA", (width, height))
    x = PAD
    for colour, m in crops:
        page.paste(colour, (x, PAD))
        mask.paste(m, (x, PAD))
        x += colour.width + PAD
    out = WORK / variant / "test_atlas" / "body_horse_archer_top"
    out.mkdir(parents=True, exist_ok=True)
    page.save(out / "page0.png")
    mask.save(out / "page0_m.png")
    red = red_pixels(Image.open(out / "page0_m.png").convert("RGBA"))
    manifest = {"schema": "byzantine_preview_assets/1", "unit": "BorderRider", "file": "body_horse_archer_top",
                "frames": len(crops), "frameNames": FRAMES,
                "pages": [{"name": "page0.png", "mask": "page0_m.png", "width": width, "height": height,
                           "sha256": sha256((out / "page0.png").read_bytes()).hexdigest().upper(),
                           "maskSha256": sha256((out / "page0_m.png").read_bytes()).hexdigest().upper()}],
                "teamColour": COLOUR[variant], "teamMaskStrength": team_mask_pixels.STRENGTH,
                "teamMaskRedPixels": red, "provisional": True, "installed": False}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(f"{variant}: {len(crops)} frames, page {width} x {height}, team mask red in {red} pixels -> {out}")
    return out


def main():
    for variant in ("now", "shield"):
        pack(variant)


main()
