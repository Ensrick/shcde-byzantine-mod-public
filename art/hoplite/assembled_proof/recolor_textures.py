"""Make small, repeatable recolors of Quaternius CC0 preview textures.

Use host Python with Pillow and NumPy before build_proof.py. Originals remain
beside these derivatives so the colour adjustment is reversible.
"""

from pathlib import Path

import numpy as np
from PIL import Image


HERE = Path(__file__).resolve().parent / "assets"


def save(name, target, transform):
    a = np.asarray(Image.open(HERE / name).convert("RGB"), dtype=np.float32)
    result = transform(a)
    Image.fromarray(np.clip(result, 0, 255).astype(np.uint8), "RGB").save(
        HERE / target, optimize=True
    )
    print("WROTE", HERE / target)


def ranger_brown(a):
    r, g, b = (a[:, :, index] for index in range(3))
    dominance = np.minimum((g-r)/np.maximum(g, 1), (g-b)/np.maximum(g, 1))
    weight = np.clip((dominance-0.055)/0.16, 0, 1)
    weight *= np.clip((g-10)/20, 0, 1)
    browned = np.stack((r*0.24+g*0.54, g*0.44+r*0.17, b*0.30+g*0.28), axis=-1)
    return a*(1-weight[:, :, None])+browned*weight[:, :, None]


def peasant_boot_brown(a):
    r, g, b = (a[:, :, index] for index in range(3))
    # Warm golden leather on the feet gets a less saturated darker brown;
    # existing dark trousers stay almost unchanged.
    warmth = np.minimum((r-g)/np.maximum(r, 1), (g-b)/np.maximum(g, 1))
    weight = np.clip((warmth-0.06)/0.18, 0, 1)
    weight *= np.clip((r-55)/55, 0, 1)
    browned = np.stack((r*0.73, g*0.55, b*0.57), axis=-1)
    return a*(1-weight[:, :, None])+browned*weight[:, :, None]


if __name__ == "__main__":
    save("T_Ranger_BaseColor.png", "T_Ranger_Byzantine_BaseColor.png", ranger_brown)
    save("T_Peasant_BaseColor.png", "T_Peasant_Byzantine_BaseColor.png", peasant_boot_brown)
