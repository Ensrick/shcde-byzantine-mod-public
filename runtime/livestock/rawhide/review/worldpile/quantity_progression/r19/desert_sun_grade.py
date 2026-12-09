"""Offline Rawhide color grade; preserves r18 size, placement and no-shadow art."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
R18_SCRIPT = HERE.parent / "r18/no_added_shadow_full_quarters.py"
spec = importlib.util.spec_from_file_location("rawhide_r18", R18_SCRIPT)
assert spec and spec.loader
r18 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r18)
r15 = r18.r15
layout = r18.layout
SOURCE_HIDE_R18 = r15.source_hide
COUNTS = (1, 4, 8, 12, 24, 48)

# Existing baked upper-left light is retained. Darken middle tones, deepen
# creases, keep small direct-sun highlights and modestly warm the hide color.
PIVOT = 0.58
CONTRAST = 1.24
EXPOSURE_SHIFT = -0.055
SUN_TOP_LEFT = 1.06
SUN_X_FALLOFF = 0.06
SUN_Y_FALLOFF = 0.10
CHROMA = 1.05


def grade(image: Image.Image) -> Image.Image:
    alpha = image.getchannel("A")
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0
    x = np.linspace(0.0, 1.0, image.width, dtype=np.float32)[None, :, None]
    y = np.linspace(0.0, 1.0, image.height, dtype=np.float32)[:, None, None]
    sun = SUN_TOP_LEFT - SUN_X_FALLOFF * x - SUN_Y_FALLOFF * y
    rgb = np.clip(((rgb - PIVOT) * CONTRAST + PIVOT + EXPOSURE_SHIFT) * sun, 0.0, 1.0)
    luminance = (0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1]
                 + 0.0722 * rgb[:, :, 2])[:, :, None]
    rgb = np.clip(luminance + (rgb - luminance) * CHROMA, 0.0, 1.0)
    result = Image.fromarray(np.uint8(np.rint(rgb * 255.0)), "RGB")
    result.putalpha(alpha)
    if result.getchannel("A").tobytes() != alpha.tobytes():
        raise AssertionError("color grade changed visible hide silhouette")
    return result


def metrics(image: Image.Image) -> dict[str, float]:
    rgba = np.asarray(image, dtype=np.float64)
    weights = rgba[:, :, 3] / 255.0
    luminance = (0.2126 * rgba[:, :, 0] + 0.7152 * rgba[:, :, 1]
                 + 0.0722 * rgba[:, :, 2])
    mass = weights.sum()
    mean = (luminance * weights).sum() / mass
    std = np.sqrt((((luminance - mean) ** 2) * weights).sum() / mass)
    return {"mean_luma": round(float(mean), 3), "luma_std": round(float(std), 3)}


def validate(old: tuple[Image.Image, ...], new: tuple[Image.Image, ...]) -> dict:
    source_metrics = {}
    for name, before, after in zip(r15.NAMES, old, new, strict=True):
        if before.getchannel("A").tobytes() != after.getchannel("A").tobytes():
            raise AssertionError(f"{name}: alpha changed")
        a, b = metrics(before), metrics(after)
        if b["mean_luma"] >= a["mean_luma"] - 4:
            raise AssertionError(f"{name}: insufficient reduction in washed-out brightness")
        if b["luma_std"] <= a["luma_std"] + 2:
            raise AssertionError(f"{name}: insufficient texture contrast")
        source_metrics[name] = {"r18": a, "r19": b}
    baseline = r18.validate(new)
    return {
        "status": "offline r19 art candidate; author review pending",
        "base_r18_source_sha256": hashlib.sha256(R18_SCRIPT.read_bytes()).hexdigest(),
        "hide_source_sha256": baseline["hide_source_sha256"],
        "native_floor_sha256": baseline["native_floor_sha256"],
        "source_size_pixels": baseline["source_size_pixels"],
        "maximum_visible_centroid_offset_pixels": baseline["maximum_visible_centroid_offset_pixels"],
        "checked_quantities": baseline["checked_quantities"],
        "checked_tile_composites": baseline["checked_tile_composites"],
        "synthetic_shadow_pixels": baseline["synthetic_shadow_pixels"],
        "grade_parameters": {"pivot": PIVOT, "contrast": CONTRAST,
                             "exposure_shift": EXPOSURE_SHIFT,
                             "sun_top_left": SUN_TOP_LEFT,
                             "sun_x_falloff": SUN_X_FALLOFF,
                             "sun_y_falloff": SUN_Y_FALLOFF,
                             "chroma": CHROMA},
        "visible_source_luminance": source_metrics,
        "game_integrated": False,
    }


def board(sources: tuple[Image.Image, ...], out: Path) -> None:
    panel = Image.new("RGB", (1340, 1030), (24, 30, 29))
    draw = ImageDraw.Draw(panel)
    pale, muted = (244, 232, 213), (191, 209, 194)
    draw.text((16, 10), "RAWHIDE r19 | deeper texture, stronger desert sunlight",
              font=r18.r17.r16.font(24), fill=pale)
    draw.text((16, 43), "Same 58px centered hides and native floor; no added shadow. Darker midtones and directional contrast. Offline review only.",
              font=r18.r17.r16.font(16), fill=muted)
    for index, count in enumerate(COUNTS):
        col, row = index % 3, index // 3
        x, y = 15 + col * 440, 85 + row * 375
        draw.text((x + 8, y), f"{count} / 48", font=r18.r17.r16.font(18), fill=pale)
        image = r18.r17.crop_scene(r18.r17.quartet(count, sources))
        panel.paste(image, (x + 156, y + 5), image)
        zoom = image.resize((image.width * 3, image.height * 3), Image.Resampling.NEAREST)
        panel.paste(zoom, (x + 18, y + 105), zoom)
    draw.text((20, 817), "UNCHANGED NATIVE GOODS AT GAME SCALE", font=r18.r17.r16.font(18), fill=pale)
    for index, (label, start) in enumerate((("WOOD", 137), ("STONE", 301),
                                           ("IRON", 713), ("PITCH", 201))):
        x = 24 + index * 330
        draw.text((x, 849), label, font=r18.r17.r16.font(16), fill=muted)
        native = layout.native_composite(start)
        panel.paste(native, (x + 75, 870), native)
    panel.save(out / "desert_sun_1_to_48.png")


def comparison(old: tuple[Image.Image, ...], new: tuple[Image.Image, ...], out: Path) -> None:
    panel = Image.new("RGB", (1040, 650), (24, 30, 29))
    draw = ImageDraw.Draw(panel)
    draw.text((18, 10), "RAWHIDE | r18 washed-out grade vs r19 desert-sun grade",
              font=r18.r17.r16.font(23), fill=(244, 232, 213))
    for row, count in enumerate((4, 48)):
        for col, (label, sources) in enumerate((("r18", old), ("r19", new))):
            x, y = 20 + col * 510, 65 + row * 290
            draw.text((x, y), f"{count} hides | {label}", font=r18.r17.r16.font(17), fill=(225, 218, 203))
            image = r18.r17.crop_scene(r18.r17.quartet(count, sources))
            zoom = image.resize((image.width * 3, image.height * 3), Image.Resampling.NEAREST)
            panel.paste(zoom, (x + 60, y + 30), zoom)
    panel.save(out / "tone_before_after.png")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path,
                        default=Path("C:/CodexArtReviews/shcde-byzantine-rawhide-sun-r19"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    old = tuple(SOURCE_HIDE_R18(name) for name in r15.NAMES)
    new = tuple(grade(image) for image in old)
    receipt = validate(old, new)
    board(new, args.out)
    comparison(old, new, args.out)
    (HERE / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(args.out / "desert_sun_1_to_48.png")


if __name__ == "__main__":
    main()
