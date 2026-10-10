"""Fit the author's spear to the native Map Editor shield-tab scale.

The user-approved cutout remains the master. This removes only the original
gold spear from its 60x70 reduction, fills the exposed wood from both sides of
the diagonal, and lays a smaller, softer copy of that same spear over it.

Run: py -3 runtime/units/tools/polish_tab_shield.py
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art_sources/user_byzantine_shield_cutout.png"
OUTPUT = ROOT / "art_sources/user_byzantine_shield_polished.png"
SIZE = (60, 70)


def spear_pixels(image: np.ndarray) -> np.ndarray:
    """Select the warm, bright spear inside its known diagonal corridor."""
    height, width = image.shape[:2]
    y, x = np.mgrid[:height, :width]
    red = image[:, :, 0].astype(np.int16)
    green = image[:, :, 1].astype(np.int16)
    blue = image[:, :, 2].astype(np.int16)
    candidates = ((y >= 3) & (y <= 50) & (abs(x + y - 59) <= 10) &
                  (green > 68) & (red - blue > 43) & (image[:, :, 3] > 96))
    # The shield's top bevel has a few gold pixels in this colour range. Only
    # the single connected spear shape should move when we resize the spear.
    seen = np.zeros_like(candidates)
    components = []
    for sy, sx in zip(*np.nonzero(candidates)):
        if seen[sy, sx]:
            continue
        queue = [(int(sy), int(sx))]
        seen[sy, sx] = True
        component = []
        while queue:
            cy, cx = queue.pop()
            component.append((cy, cx))
            for ny in range(max(0, cy - 1), min(height, cy + 2)):
                for nx in range(max(0, cx - 1), min(width, cx + 2)):
                    if candidates[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        queue.append((ny, nx))
        components.append(component)
    spear = np.zeros_like(candidates)
    for sy, sx in max(components, key=len):
        spear[sy, sx] = True
    return spear


def fill_wood(source: np.ndarray, erase: np.ndarray) -> np.ndarray:
    """Interpolate across the spear, along the shield grain's short axis."""
    result = source.copy()
    height, width = erase.shape
    for y, x in zip(*np.nonzero(erase)):
        samples = []
        # The spear runs bottom-left to top-right, so x/y step together here.
        for direction in (-1, 1):
            for distance in range(1, 22):
                sx, sy = x + direction * distance, y + direction * distance
                if not (0 <= sx < width and 0 <= sy < height):
                    break
                if not erase[sy, sx] and source[sy, sx, 3] > 128:
                    samples.append((distance, source[sy, sx, :3].astype(float)))
                    break
        if len(samples) == 2:
            left_distance, left = samples[0]
            right_distance, right = samples[1]
            rgb = ((right_distance * left + left_distance * right) /
                   (left_distance + right_distance))
        elif samples:
            rgb = samples[0][1]
        else:
            # At the top bevel, one diagonal leaves the shield immediately.
            # Take the closest unmasked wood there instead.
            candidates = np.argwhere((~erase) & (source[:, :, 3] > 128))
            nearest = min(candidates, key=lambda p: (int(p[1]) - x) ** 2 +
                          (int(p[0]) - y) ** 2)
            rgb = source[nearest[0], nearest[1], :3]
        if x >= 47 and y <= 15:
            # The old tip touched the upper-right rim. Blend in its clean left
            # counterpart to keep the carved bevel without a hard patch edge.
            weight = min(1.0, max(0.0, (x - 47) / 8)) * \
                min(1.0, max(0.0, (15 - y) / 10))
            mirror = source[y, width - 1 - x, :3].astype(float)
            rgb = (1 - weight) * rgb + weight * mirror
        result[y, x, :3] = np.rint(rgb).astype(np.uint8)
    return result


def polished_spear(original: Image.Image, gold: np.ndarray) -> Image.Image:
    """Complete softened spear layer, including its antialiased tip."""
    spear_alpha = Image.fromarray(gold.astype("uint8") * 255, "L")
    spear_alpha = spear_alpha.filter(ImageFilter.MaxFilter(3))
    spear_alpha = spear_alpha.filter(ImageFilter.GaussianBlur(.25))
    spear = original.copy()
    spear.putalpha(spear_alpha)
    spear = spear.resize((45, 53), Image.Resampling.BOX)
    spear = spear.resize(SIZE, Image.Resampling.BILINEAR)
    return spear.resize((51, 60), Image.Resampling.BICUBIC)


def polished_shield() -> Image.Image:
    with Image.open(SOURCE) as file:
        original = file.convert("RGBA").resize(SIZE, Image.Resampling.LANCZOS)
    source = np.asarray(original)
    gold = spear_pixels(source)
    if not 250 <= int(gold.sum()) <= 450:
        raise ValueError(f"Unexpected spear selection: {gold.sum()} pixels")

    # Include the bevel and its small dark shadow in the removed footprint.
    erase = np.asarray(Image.fromarray(gold.astype("uint8") * 255, "L")
                       .filter(ImageFilter.MaxFilter(11))) > 0
    background = Image.fromarray(fill_wood(source, erase), "RGBA")

    # The original is more finely rendered than the three stock troop tabs.
    # Reducing detail before placement gives its metal a similar soft raster.
    spear = polished_spear(original, gold)

    # Shrink about the spear's center: the tip gains room from the top/right
    # rim and the shaft end gains room from the lower-left bevel.
    background.alpha_composite(spear, (5, 5))
    background.putalpha(original.getchannel("A"))
    if background.getchannel("A").tobytes() != original.getchannel("A").tobytes():
        raise ValueError("Shield silhouette changed")
    return background


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    polished_shield().save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
