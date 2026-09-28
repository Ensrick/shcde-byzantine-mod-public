"""Fit the local lamellar render to the native 100px armoury icon canvas.

Only original model pixels appear in committed outputs. The optional four-icon
native comparison is written inside ignored reference_native/.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter
import numpy as np


HERE = Path(__file__).resolve().parent
RAW = HERE / "_work" / "lamellar_raw.png"
REFERENCES = HERE.parent / "reference_native"
SIZE = 100
TARGET_HEIGHT = 77
TOP = 10


def fitted_model() -> Image.Image:
    render = Image.open(RAW).convert("RGBA")
    alpha = render.getchannel("A")
    bounds = alpha.point(lambda v: 255 if v >= 16 else 0).getbbox()
    if not bounds:
        raise RuntimeError("The Blender render has no opaque lamellar pixels")
    left, top, right, bottom = bounds
    # One raw-render pixel of slack retains its antialiasing fringe.
    piece = render.crop((max(0, left - 1), max(0, top - 1),
                         min(render.width, right + 1), min(render.height, bottom + 1)))
    factor = min(TARGET_HEIGHT / piece.height, 84 / piece.width)
    width = round(piece.width * factor)
    height = round(piece.height * factor)
    piece = piece.resize((width, height), Image.Resampling.LANCZOS)
    fitted = Image.new("RGBA", (SIZE, SIZE))
    fitted.alpha_composite(piece, ((SIZE - width) // 2, TOP + (TARGET_HEIGHT - height) // 2))
    return fitted


def highlighted(model: Image.Image) -> Image.Image:
    # Native Leather and Heavy Armour hovers are approximately 15–20% lighter
    # in the opaque garment pixels. Keep the same silhouette and alpha.
    pixels = np.asarray(model, dtype=np.uint8).copy()
    pixels[:, :, :3] = np.clip(pixels[:, :, :3].astype(np.float32) * 1.16 + 2, 0, 255).astype(np.uint8)
    return Image.fromarray(pixels, "RGBA")


def with_shadow(model: Image.Image) -> Image.Image:
    shadow_alpha = model.getchannel("A").filter(ImageFilter.GaussianBlur(2.0))
    shadow_alpha = shadow_alpha.point(lambda value: round(value * 0.62))
    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    shadow.paste(Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 255)), (3, 4), shadow_alpha)
    shadow.alpha_composite(model)
    return shadow


def comparison(names: list[tuple[str, Image.Image]], path: Path) -> None:
    cell = 75
    sheet = Image.new("RGB", (cell * len(names), 80), (61, 57, 52))
    draw = ImageDraw.Draw(sheet)
    for index, (label, sprite) in enumerate(names):
        tiny = sprite.resize((50, 50), Image.Resampling.LANCZOS)
        sheet.paste(tiny, (index * cell + 12, 20), tiny)
        draw.text((index * cell + 3, 4), label, fill=(232, 222, 208))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main() -> None:
    model = fitted_model()
    normal = with_shadow(model)
    hover = with_shadow(highlighted(model))
    for name, im in (("normal", normal), ("hover", hover)):
        path = HERE / f"{name}.png"
        im.save(path)
        print(path, "alpha>128", im.getchannel("A").point(lambda v: 255 if v >= 128 else 0).getbbox())
    normal_50 = normal.resize((50, 50), Image.Resampling.LANCZOS)
    hover_50 = hover.resize((50, 50), Image.Resampling.LANCZOS)
    normal_50.save(HERE / "normal_50.png")
    hover_50.save(HERE / "hover_50.png")
    comparison([("Lamellar", normal), ("Hover", hover)], HERE / "preview_50px.png")
    if (REFERENCES / "leather_normal.png").exists() and (REFERENCES / "heavy_normal.png").exists():
        comparison([("Leather", Image.open(REFERENCES / "leather_normal.png").convert("RGBA")),
                    ("Heavy", Image.open(REFERENCES / "heavy_normal.png").convert("RGBA")),
                    ("Lamellar", normal), ("Hover", hover)],
                   REFERENCES / "candidate_compare_50px.png")


if __name__ == "__main__":
    main()
