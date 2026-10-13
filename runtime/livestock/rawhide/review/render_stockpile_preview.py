"""Render a layout-only Rawhide Stockpile mockup from local extracted native art.

No game launch or installed-file write. The native UI crops are intentionally not
checked into this repository; obtain them with art/medium_armor/extract_gui_reference.py.
"""

import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageEnhance, ImageFilter


GOODS = [
    ("UISprites_I001.png", "60", "Planks"),
    ("UISprites_I003.png", "12", "Hops"),
    ("UISprites_I005.png", "40", "Stone"),
    (None, "2", "Rawhide"),
    ("UISprites_I007.png", "25", "Iron"),
    ("UISprites_I009.png", "8", "Pitch"),
    ("UISprites_I011.png", "35", "Wheat"),
    ("UISprites_I021.png", "10", "Ale"),
    ("UISprites_I025.png", "7", "Flour"),
]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--native", type=Path, required=True, help="read-only native GUI crop directory")
    p.add_argument("--out", type=Path, default=Path(__file__).with_name("stockpile_rawhide_v12.png"))
    args = p.parse_args()
    source = Path(__file__).with_name("rawhide_icon_source_v3.png")
    background = Image.open(args.native / "UI-HUD_000.png").convert("RGBA")
    if background.size != (1600, 288):
        raise ValueError("Native HUD crop has changed")
    canvas = Image.new("RGBA", background.size, (86, 89, 70, 255))
    canvas.alpha_composite(background)
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", 43)

    for index, (filename, amount, name) in enumerate(GOODS):
        x = 60 + 102 * index  # 2x XAML coordinates: 30 px start, 51 px pitch
        if filename:
            icon = Image.open(args.native / filename).convert("RGBA")
        else:
            icon = Image.open(source).convert("RGBA")
            icon = ImageEnhance.Contrast(icon).enhance(1.12)
            icon = ImageEnhance.Color(icon).enhance(0.86)
            icon = icon.resize((100, 100), Image.Resampling.LANCZOS)
            icon = icon.filter(ImageFilter.UnsharpMask(radius=1.0, percent=95, threshold=2))
            # Native goods have a large translucent alpha halo (about 2,300
            # partial-alpha pixels at 100px), rather than a uniform dark rim.
            # Keep a fine ambient edge at the top and cast a broader, softer
            # shadow downward, then put the original hide over both layers.
            alpha = icon.getchannel("A").point(lambda value: 0 if value < 32 else value)
            icon.putalpha(alpha)
            silhouette = alpha.filter(ImageFilter.MedianFilter(5)).point(
                lambda value: 255 if value >= 128 else 0)
            cast_alpha = silhouette.filter(ImageFilter.GaussianBlur(4.2))
            cast_alpha = ImageChops.offset(cast_alpha, 0, 6)
            cast_alpha = cast_alpha.point(lambda value: round(value * 0.74))
            cast = Image.new("RGBA", icon.size, (28, 24, 20, 0))
            cast.putalpha(cast_alpha)
            ambient_alpha = silhouette.filter(ImageFilter.GaussianBlur(1.4))
            ambient_alpha = ambient_alpha.point(lambda value: round(value * 0.38))
            ambient = Image.new("RGBA", icon.size, (35, 28, 21, 0))
            ambient.putalpha(ambient_alpha)
            cast.alpha_composite(ambient)
            cast.alpha_composite(icon)
            icon = cast
            icon.save(Path(__file__).with_name("rawhide_icon_native_size_v12.png"))
        if icon.size != (100, 100):
            raise ValueError(f"{name} native crop has changed: {icon.size}")
        canvas.alpha_composite(icon, (x, 84))
        center = x + 50
        box = draw.textbbox((0, 0), amount, font=font)
        draw.text((center - (box[2] - box[0]) / 2, 190), amount, font=font,
                  fill=(29, 20, 11, 255), stroke_width=0)

    # Native Market shortcut remains at XAML x=490, bottom=90, size=50.
    market = Image.open(args.native / "UISprites_J008.png").convert("RGBA")
    market = market.resize((100, 100), Image.Resampling.LANCZOS)
    canvas.alpha_composite(market, (980, 8))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(args.out)
    canvas.resize((800, 144), Image.Resampling.LANCZOS).save(
        args.out.with_name(args.out.stem + "_game_scale.png"))
    print(args.out)


if __name__ == "__main__":
    main()
