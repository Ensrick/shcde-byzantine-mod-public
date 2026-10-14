"""Place a second same-size hide above the unchanged approved single hide.

This is a placement/comparison script. It never repaints or resizes either
high-resolution source. Only the newly generated top hide has different
surface markings.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
APPROVED_SHA256 = "158784aa8f8fcd16a7fff3615243d57ed05872a212a335ed16da5412262ec791"


def visible_crop(image: Image.Image) -> Image.Image:
    alpha = image.getchannel("A")
    box = alpha.point(lambda value: 255 if value >= 12 else 0).getbbox()
    if box is None:
        raise ValueError("Source has no visible hide")
    return image.crop(box)


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def main() -> None:
    approved_path = HERE / "approved_hide_bottom.png"
    digest = hashlib.sha256(approved_path.read_bytes()).hexdigest()
    if digest != APPROVED_SHA256:
        raise AssertionError("The locked-in bottom hide was changed")
    bottom = visible_crop(Image.open(approved_path).convert("RGBA"))
    top = visible_crop(Image.open(HERE / "patterned_hide_top.png").convert("RGBA"))
    if abs(bottom.width - top.width) > 8 or abs(bottom.height - top.height) > 8:
        raise AssertionError(f"Hides differ in physical size: {bottom.size}, {top.size}")

    # Same source dimensions, no scaling: top sits behind/right and above.
    right_offset = 60
    lift = 165
    stack = Image.new("RGBA", (max(bottom.width, right_offset + top.width),
                               lift + bottom.height))
    stack.alpha_composite(bottom, (0, lift))
    stack.alpha_composite(top, (right_offset, 0))
    stack.save(HERE / "two_hide_stack.png")

    # Show the two states without resizing their constituent hides.
    board = Image.new("RGB", (1200, 530), (24, 28, 27))
    draw = ImageDraw.Draw(board)
    draw.text((30, 20), "RAWHIDE: 1 TO 2", font=font(30), fill=(239, 234, 218))
    draw.text((30, 61), "Both hides are the same physical size. The approved one remains unchanged below.",
              font=font(17), fill=(189, 198, 186))
    for x, label, image in ((30, "1  ·  APPROVED", bottom),
                            (615, "2  ·  SECOND HIDE ON TOP", stack)):
        draw.rounded_rectangle((x, 110, x + 555, 493), radius=10,
                               fill=(37, 42, 40), outline=(91, 102, 94))
        draw.text((x + 18, 125), label, font=font(21), fill=(236, 227, 207))
        scale = min(500 / image.width, 305 / image.height)
        resized = image.resize((round(image.width * scale), round(image.height * scale)),
                               Image.Resampling.LANCZOS)
        board.paste(resized, (x + (555 - resized.width) // 2,
                              170 + (305 - resized.height) // 2), resized)
    board.save(HERE / "two_hide_comparison.png")

    game = stack.resize((18, 15), Image.Resampling.LANCZOS)
    game.save(HERE / "two_hide_game_scale.png")
    print(f"Composed two same-size hides; source dimensions {bottom.size}, {top.size}")


if __name__ == "__main__":
    main()
