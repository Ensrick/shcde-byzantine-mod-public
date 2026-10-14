"""Review equal-footprint rawhide pieces with distinct silhouettes and tears."""

from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
APPROVED_SHA256 = "158784aa8f8fcd16a7fff3615243d57ed05872a212a335ed16da5412262ec791"
STEP_Y = 120


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def visible_crop(path: Path) -> Image.Image:
    image = Image.open(path).convert("RGBA")
    box = image.getchannel("A").point(lambda a: 255 if a >= 12 else 0).getbbox()
    if box is None:
        raise AssertionError(f"No visible art: {path}")
    return image.crop(box)


def sources() -> list[Image.Image]:
    approved_path = HERE / "approved_hide.png"
    if hashlib.sha256(approved_path.read_bytes()).hexdigest() != APPROVED_SHA256:
        raise AssertionError("The locked-in first hide has changed")
    approved = visible_crop(approved_path)
    variants = [visible_crop(HERE / name) for name in
                ("second_hide_source.png", "third_hide_source.png")]
    # The image editor exports the revised pieces at a larger canvas size.
    # Fit only those two proposals to the approved piece's footprint; never
    # touch the approved source. This is geometric normalization, not repainting.
    normalized = [variant.resize(approved.size, Image.Resampling.LANCZOS)
                  for variant in variants]
    for index, image in enumerate(normalized, 2):
        image.save(HERE / f"hide_{index}_equal_footprint.png")
    return [approved, *normalized]


def stack(hides: list[Image.Image]) -> Image.Image:
    width, height = hides[0].size
    out = Image.new("RGBA", (width, height + STEP_Y * (len(hides) - 1)))
    for index, hide in enumerate(hides):
        # Same left/right frame for every physical hide: no fanned offsets.
        out.alpha_composite(hide, (0, STEP_Y * (len(hides) - 1 - index)))
    return out


def board(filename: str, title: str, images: list[Image.Image], labels: list[str]) -> None:
    out = Image.new("RGB", (1500, 595), (24, 28, 27))
    draw = ImageDraw.Draw(out)
    draw.text((26, 17), title, font=font(30), fill=(240, 235, 219))
    draw.text((26, 59), "All pieces use the approved hide's footprint; torn edges and fold contours differ.",
              font=font(17), fill=(189, 199, 188))
    for index, (image, label) in enumerate(zip(images, labels)):
        x = 22 + index * 492
        draw.rounded_rectangle((x, 102, x + 468, 555), radius=8,
                               fill=(38, 43, 40), outline=(91, 102, 94))
        draw.text((x + 16, 116), label, font=font(20), fill=(239, 229, 210))
        scale = 0.38
        render = image.resize((round(image.width * scale),
                               round(image.height * scale)), Image.Resampling.LANCZOS)
        out.paste(render, (x + (468 - render.width) // 2,
                           540 - render.height), render)
    out.save(HERE / filename)


def main() -> None:
    hides = sources()
    board("distinct_single_hides.png", "THREE DISTINCT RAW HIDES", hides,
          ["1 · APPROVED", "2 · NEW EDGE", "3 · NEW EDGE"])
    stacks = [stack(hides[:count]) for count in (1, 2, 3)]
    stacks[1].save(HERE / "two_hides_flush.png")
    stacks[2].save(HERE / "three_hides_flush.png")
    board("one_to_three_distinct_stack.png", "RAWHIDE: DISTINCT FORMS STACKED", stacks,
          ["1 · APPROVED", "2 · FLUSH", "3 · FLUSH"])
    print(f"Approved source untouched; all individual footprints {hides[0].size}")


if __name__ == "__main__":
    main()
