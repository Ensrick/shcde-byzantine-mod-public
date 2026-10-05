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
    p.add_argument("--artifacts", type=Path, help="Separate output folder to preserve earlier proofs")
    p.add_argument("--black-reference", type=Path, help="Original ready raw renders (p000-fN.png) to match native black exactly")
    args = p.parse_args()
    palette = {c["index"]: c["rgb"] for c in json.loads(args.palette.read_text())["colours"]}
    teams = [("Red", 1), ("Blue", 2), ("Orange", 3), ("Yellow", 4),
             ("Purple", 5), ("Black", 6), ("Cyan", 7), ("Green", 8)]
    artifacts = args.artifacts or args.folder
    artifacts.mkdir(parents=True, exist_ok=True)
    source_files = [args.folder / f"{kind}-f{facing}.png"
                    for kind in ("neutral", "mask") for facing in range(8)]
    source_hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in source_files}
    references = {}
    if args.black_reference:
        receipt = json.loads((args.folder / "receipt.json").read_text())
        for facing in range(8):
            path = args.black_reference / f"p000-f{facing}.png"
            record = json.loads(path.with_suffix(".json").read_text())
            assert record["source_sha256"] == receipt["sourceSha256"]
            assert record["frame"] == receipt["frame"]
            assert record["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
            references[facing] = np.array(Image.open(path).convert("RGBA"))
    width, height = 128, 148
    sheet = Image.new("RGB", (8 * width + 96, len(teams) * height + 50), (45, 53, 49))
    draw = ImageDraw.Draw(sheet); font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
    depth = "Original Black Matched" if references else "Deep Cloth"
    draw.text((12, 8), f"Hospitaller: Native Team RGB / {depth} / White Crosses (Candidate)", font=font, fill="white")
    metrics = []
    for row, (label, colour) in enumerate(teams):
        draw.text((6, 50 + row * height + 50), label, font=font, fill="white")
        for facing in range(8):
            original = np.array(Image.open(args.folder / f"neutral-f{facing}.png").convert("RGBA"))
            mask = np.array(Image.open(args.folder / f"mask-f{facing}.png").convert("RGBA"))[:, :, 0:1].astype(float) / 255
            if references:
                assert np.array_equal(original[:, :, 3], references[facing][:, :, 3])
                original = references[facing]
                # Bound partial cross-edge coverage so the neutral atlas stays in byte range.
                black = np.array(palette[6])
                assert np.all(black == black[0]) and 0 < black[0] < 1
                mask_cap = np.clip((1 - original[:, :, :3].max(axis=2, keepdims=True) / 255) / (1 - black[0]), 0, 1)
                bounded_mask = np.minimum(mask, np.floor(mask_cap * 255) / 255)
                mask_reduced = int((bounded_mask < mask).sum())
                mask = bounded_mask
                # Invert only the native black tint, retaining the original rendered shading.
                neutral_rgb = np.rint(original[:, :, :3] / (1 + mask * (black - 1)))
                assert neutral_rgb.max() <= 255
                if row == 0:
                    calibrated = original.copy(); calibrated[:, :, :3] = neutral_rgb.astype(np.uint8)
                    Image.fromarray(calibrated).save(artifacts / f"calibrated-neutral-f{facing}.png")
                    Image.fromarray(np.rint(mask[:, :, 0] * 255).astype(np.uint8)).save(artifacts / f"calibrated-mask-f{facing}.png")
            else:
                neutral_rgb = original[:, :, :3]
                mask_reduced = 0
            result = original.copy()
            result[:, :, :3] = np.rint(neutral_rgb * (1 + mask * (np.array(palette[colour]) - 1))).astype(np.uint8)
            assert np.array_equal(original[:, :, 3], result[:, :, 3])
            assert np.array_equal(original[:, :, :3][mask[:, :, 0] == 0], result[:, :, :3][mask[:, :, 0] == 0])
            if references and colour == 6:
                assert np.array_equal(original, result), "Native black must match every original pixel"
            path = artifacts / f"team-{colour}-f{facing}.png"
            Image.fromarray(result).save(path)
            bbox = Image.fromarray(original[:, :, 3]).getbbox()
            sprite = Image.fromarray(result).crop(bbox)
            x = 96 + facing * width + (width - sprite.width) // 2
            y = 50 + row * height + (height - sprite.height) // 2
            sheet.paste(sprite, (x, y), sprite)
            draw.text((96 + facing * width + 45, 50 + row * height + height - 18), f"F{facing}", font=font, fill=(190, 199, 193))
            metrics.append({"team": colour, "facing": facing, "maskPixels": int((mask > 0).sum()), "nonClothExact": True,
                            "alphaExact": True, "blackReferenceExact": bool(references) and colour == 6,
                            "crossEdgeMaskReducedPixels": mask_reduced,
                            "pngSha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)
    assert all(hashlib.sha256(path.read_bytes()).hexdigest() == source_hashes[path.name] for path in source_files)
    (artifacts / "verification.json").write_text(json.dumps({"pixelShader": "sourceRGB*(1-maskR+maskR*rendererTeamRGB)",
        "paletteSha256": hashlib.sha256(args.palette.read_bytes()).hexdigest(),
        "nativeRGB": {label: palette[colour] for label, colour in teams},
        "blackCalibration": "originalRGB/(1-maskR+maskR*nativeBlackRGB)" if references else None,
        "blackReferenceHashes": {facing: hashlib.sha256((args.black_reference / f"p000-f{facing}.png").read_bytes()).hexdigest()
                                 for facing in references},
        "sourceHashes": source_hashes, "sourceRendersUnchanged": True, "checks": metrics,
        "coverage": "Eight facings of ready frame only; no other actions or live engine exercised", "installed": False}, indent=2))
    print(f"PROPOSED: {len(metrics)} native-shader colour/facing proofs, {args.output}; noncloth RGB and alpha exact.")


if __name__ == "__main__":
    main()
