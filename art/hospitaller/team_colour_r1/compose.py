"""Emulate the inspected native Unlit/TeamColour pixel shader on the Cycles proof."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("palette", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    palette = {c["index"]: c["rgb"] for c in json.loads(args.palette.read_text())["colours"]}
    teams = [("Blood Red", 1), ("Blue", 2), ("Yellow", 4), ("Green", 8)]
    width, height = 128, 148
    sheet = Image.new("RGB", (8 * width + 96, 4 * height + 50), (45, 53, 49))
    draw = ImageDraw.Draw(sheet); font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
    draw.text((12, 8), "Hospitaller: Deep Team Cloth / White Crosses (Candidate)", font=font, fill="white")
    metrics = []
    for row, (label, colour) in enumerate(teams):
        draw.text((6, 50 + row * height + 50), label, font=font, fill="white")
        for facing in range(8):
            original = np.array(Image.open(args.folder / f"neutral-f{facing}.png").convert("RGBA"))
            mask = np.array(Image.open(args.folder / f"mask-f{facing}.png").convert("RGBA"))[:, :, 0:1].astype(float) / 255
            result = original.copy()
            result[:, :, :3] = np.rint(original[:, :, :3] * (1 + mask * (np.array(palette[colour]) - 1))).astype(np.uint8)
            assert np.array_equal(original[:, :, 3], result[:, :, 3])
            assert np.array_equal(original[:, :, :3][mask[:, :, 0] == 0], result[:, :, :3][mask[:, :, 0] == 0])
            path = args.folder / f"team-{colour}-f{facing}.png"
            Image.fromarray(result).save(path)
            bbox = Image.fromarray(original[:, :, 3]).getbbox()
            sprite = Image.fromarray(result).crop(bbox)
            # Enlarged nearest-neighbour inspection, not a change to native sprite dimensions.
            sprite = sprite.resize((sprite.width * 1, sprite.height * 1), Image.Resampling.NEAREST)
            x = 96 + facing * width + (width - sprite.width) // 2
            y = 50 + row * height + (height - sprite.height) // 2
            sheet.paste(sprite, (x, y), sprite)
            draw.text((96 + facing * width + 45, 50 + row * height + height - 18), f"F{facing}", font=font, fill=(190, 199, 193))
            metrics.append({"team": colour, "facing": facing, "maskPixels": int((mask > 0).sum()), "nonClothExact": True,
                            "alphaExact": True, "pngSha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)
    (args.folder / "verification.json").write_text(json.dumps({"pixelShader": "sourceRGB*(1-maskR+maskR*rendererTeamRGB)",
        "paletteSha256": hashlib.sha256(args.palette.read_bytes()).hexdigest(), "checks": metrics,
        "coverage": "Eight facings of ready frame only; no other actions or live engine exercised", "installed": False}, indent=2))
    print(f"PROPOSED: 32 native-shader colour/facing proofs, {args.output}; noncloth RGB and alpha exact.")


if __name__ == "__main__":
    main()
