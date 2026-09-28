"""Native-pixel QA sheet for the first, middle and last B4 alert poses."""

from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
CURRENT = ROOT / "runtime/preview/out/hoplite_darker_colour_alert_candidate/frames/alert_private"
STEEL = ROOT / "runtime/preview/out/hoplite_steel42_full/alert_darker/frames/alert_private"
OUT = ROOT / "runtime/preview/out/hoplite_steel42_full/alert_motion_native.png"
PHASES = (1, 15, 30)
FACES = range(8)
CROP = (120, 75, 270, 270)
cw, ch = CROP[2] - CROP[0], CROP[3] - CROP[1]
pad, label = 9, 19
sheet = Image.new("RGB", (8 * (cw + pad) + pad, 6 * (ch + label + pad) + pad), (43, 47, 51))
draw = ImageDraw.Draw(sheet)
for phase_i, phase in enumerate(PHASES):
    for variant_i, (name, root) in enumerate((("Current", CURRENT), ("Steel42", STEEL))):
        row = phase_i * 2 + variant_i
        for face in FACES:
            image = Image.open(root / f"alert_private_p{phase:02d}_f{face}.png").convert("RGBA").crop(CROP)
            x = pad + face * (cw + pad)
            y = pad + row * (ch + label + pad)
            draw.text((x, y), f"{name} p{phase} f{face}", fill=(240, 240, 241))
            bg = Image.new("RGB", (cw, ch), (200, 201, 204))
            bdraw = ImageDraw.Draw(bg)
            for yy in range(0, ch, 12):
                for xx in range(0, cw, 12):
                    if (xx // 12 + yy // 12) % 2:
                        bdraw.rectangle((xx, yy, xx + 11, yy + 11), fill=(228, 229, 231))
            bg.paste(image, mask=image.getchannel("A"))
            sheet.paste(bg, (x, y + label))
OUT.parent.mkdir(parents=True, exist_ok=True)
sheet.save(OUT)
print(OUT)
