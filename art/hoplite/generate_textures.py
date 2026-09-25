"""Generate original, tileable 512 px diffuse textures for the Byzantine Hoplite.

All pixels are drawn procedurally from a fixed seed. No reference image or game
asset is sampled. Requires Pillow and NumPy; run ``py -3.13
art/hoplite/generate_textures.py`` from the repository root. The output directory
is always next to this script, so invocation from another directory is safe.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


SIZE = 512
OUT = Path(__file__).resolve().parent / "textures"


def smooth_tiled(seed: int, cell: int) -> np.ndarray:
    """Low-frequency noise with wrapping in both axes."""
    rng = np.random.default_rng(seed)
    coarse = rng.standard_normal((SIZE // cell, SIZE // cell))
    field = np.repeat(np.repeat(coarse, cell, axis=0), cell, axis=1)
    for radius in (max(1, cell // 2), max(1, cell // 4), max(1, cell // 8), 1):
        field = (
            4 * field
            + np.roll(field, radius, 0)
            + np.roll(field, -radius, 0)
            + np.roll(field, radius, 1)
            + np.roll(field, -radius, 1)
        ) / 8
    return field / max(float(field.std()), 1e-6)


def fine_tiled(seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    field = rng.standard_normal((SIZE, SIZE))
    field = (
        2 * field
        + np.roll(field, 1, 0)
        + np.roll(field, -1, 0)
        + np.roll(field, 1, 1)
        + np.roll(field, -1, 1)
    ) / 6
    return field / max(float(field.std()), 1e-6)


def rgb(base, luminance, warm=0.0) -> Image.Image:
    lum = np.asarray(luminance, dtype=np.float32)
    colors = np.asarray(base, dtype=np.float32)[None, None, :] + lum[:, :, None]
    if warm:
        colors += np.stack((lum * warm, np.zeros_like(lum), -lum * warm), axis=-1)
    return Image.fromarray(np.uint8(np.clip(colors, 0, 255)), "RGB")


def save(name: str, image: Image.Image) -> None:
    assert image.size == (SIZE, SIZE) and image.mode == "RGB"
    image.save(OUT / name, optimize=True)


def make_mail() -> Image.Image:
    """Dark iron rings, each with a directional highlight and occlusion shadow."""
    base = 2.5 * smooth_tiled(17, 64) + 2.0 * fine_tiled(18)
    base_tile = rgb((41, 45, 47), base)
    image = Image.new("RGB", (SIZE * 3, SIZE * 3))
    for ty in range(3):
        for tx in range(3):
            image.paste(base_tile, (tx * SIZE, ty * SIZE))
    draw = ImageDraw.Draw(image)
    pitch_x, pitch_y = 32, 16
    # Rendering three copies and cropping the middle preserves ring overlap and
    # draw order across each boundary, not just the ring centers.
    for row in range(-2, SIZE * 3 // pitch_y + 2):
        for col in range(-2, SIZE * 3 // pitch_x + 2):
            cx = int((col + 0.5) * pitch_x + (row % 2) * pitch_x / 2)
            cy = int((row + 0.5) * pitch_y)
            left, top, right, bottom = cx - 13, cy - 10, cx + 13, cy + 10
            draw.arc((left + 1, top + 2, right + 1, bottom + 2), 0, 359,
                     fill=(24, 27, 28), width=5)
            draw.arc((left, top, right, bottom), 0, 359,
                     fill=(74, 80, 82), width=4)
            draw.arc((left, top, right, bottom), 175, 340,
                     fill=(104, 109, 109), width=2)
            draw.arc((left, top, right, bottom), 0, 145,
                     fill=(53, 58, 59), width=2)
    return image.crop((SIZE, SIZE, SIZE * 2, SIZE * 2))


def make_quilted_leather() -> Image.Image:
    yy, xx = np.indices((SIZE, SIZE))
    spacing = 64
    u = np.mod(xx + yy, spacing)
    v = np.mod(xx - yy, spacing)
    du = np.minimum(u, spacing - u).astype(float)
    dv = np.minimum(v, spacing - v).astype(float)
    edge = np.minimum(du, dv)
    stitch = np.exp(-((edge - 4.5) / 1.4) ** 2)
    seam = np.exp(-(edge / 2.6) ** 2)
    raised = np.clip(edge / 19, 0, 1)
    surface = (7.0 * raised - 28.0 * seam + 5.0 * stitch
               + 5.0 * smooth_tiled(21, 64) + 2.5 * fine_tiled(22))
    return rgb((112, 75, 47), surface, warm=0.15)


def make_strap_leather() -> Image.Image:
    yy, xx = np.indices((SIZE, SIZE))
    grain = 2.0 * np.cos(2 * np.pi * (xx * 18 / SIZE + 0.22 * np.sin(2 * np.pi * yy / SIZE)))
    surface = grain + 5.0 * smooth_tiled(31, 64) + 2.3 * fine_tiled(32)
    return rgb((62, 38, 24), surface, warm=0.2)


def wood_grain(seed: int, *, plank: bool) -> Image.Image:
    yy, xx = np.indices((SIZE, SIZE))
    # Longitudinal grain follows V/y. Integer frequencies keep both edges tileable.
    waviness = (2.1 * np.sin(2 * np.pi * yy / SIZE)
                + 1.2 * np.sin(4 * np.pi * yy / SIZE))
    grain = (4.8 * np.cos(2 * np.pi * (xx + waviness) * 16 / SIZE)
             + 2.2 * np.sin(2 * np.pi * (xx - waviness) * 37 / SIZE))
    variation = grain + 5.0 * smooth_tiled(seed, 64) + 1.9 * fine_tiled(seed + 1)
    if plank:
        seam_distance = np.minimum(xx % 128, 128 - (xx % 128))
        variation -= 25 * np.exp(-(seam_distance / 2.6) ** 2)
        variation += 4 * np.exp(-((seam_distance - 7) / 3) ** 2)
        return rgb((96, 63, 37), variation, warm=0.2)
    return rgb((110, 75, 42), variation, warm=0.2)


def make_dark_iron() -> Image.Image:
    yy, xx = np.indices((SIZE, SIZE))
    # Restrained hammering and faint directionless wear; metallic response comes
    # from Blender's Principled material rather than the color map.
    hammer = 3.5 * smooth_tiled(61, 16) + 2.1 * fine_tiled(62)
    faint_scratches = 1.2 * np.cos(2 * np.pi * (xx + yy) * 24 / SIZE)
    return rgb((91, 95, 96), hammer + faint_scratches)


def make_shield_paint() -> Image.Image:
    """Motif-free red paint; color variations can be remapped for other teams."""
    weather = 6.0 * smooth_tiled(71, 128) + 3.0 * smooth_tiled(72, 32)
    scuffs = 2.0 * fine_tiled(73)
    factor = np.clip(1.0 + (weather + scuffs) / 110, 0.80, 1.18)
    base = np.asarray((125, 38, 35), dtype=np.float32)[None, None, :]
    image = Image.fromarray(np.uint8(np.clip(base * factor[:, :, None], 0, 255)), "RGB")
    return image


def seam_score(image: Image.Image) -> tuple[float, float]:
    a = np.asarray(image, dtype=np.int16)
    horizontal = float(np.mean(np.abs(a[:, 0] - a[:, -1])))
    vertical = float(np.mean(np.abs(a[0] - a[-1])))
    return horizontal, vertical


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    textures = {
        "chainmail_dark.png": make_mail(),
        "quilted_leather_brown.png": make_quilted_leather(),
        "strap_leather_dark.png": make_strap_leather(),
        "spear_wood.png": wood_grain(41, plank=False),
        "shield_back_wood.png": wood_grain(51, plank=True),
        "iron_dark.png": make_dark_iron(),
        "shield_paint.png": make_shield_paint(),
    }
    for filename, image in textures.items():
        save(filename, image)
        sx, sy = seam_score(image)
        print(f"{filename}: {SIZE}x{SIZE} RGB, edge MAE {sx:.2f}/{sy:.2f}")
        # A chain-link edge crosses a crisp drawn arc. Its ordinary in-tile
        # adjacent-row MAE at the same phase is also ~16.7, so 20 is a fair
        # boundary limit there; the softer maps should remain below 15.
        limit = 20 if filename == "chainmail_dark.png" else 15
        if max(sx, sy) > limit:
            raise RuntimeError(f"Potential tile seam in {filename}: {sx:.2f}/{sy:.2f}")


if __name__ == "__main__":
    main()
