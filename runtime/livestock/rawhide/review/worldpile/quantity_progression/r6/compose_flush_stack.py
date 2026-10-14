"""Review one, two, and three same-size raw hides with flush side edges."""

from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
APPROVED_SHA256 = "158784aa8f8fcd16a7fff3615243d57ed05872a212a335ed16da5412262ec791"
CROP = (180, 155, 1280, 940)  # common frame, no rescaling or repainting
VERTICAL_STEP = 120


def font(size: int) -> ImageFont.ImageFont:
    path = Path("C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def load() -> list[Image.Image]:
    approved_path = HERE / "approved_hide.png"
    if hashlib.sha256(approved_path.read_bytes()).hexdigest() != APPROVED_SHA256:
        raise AssertionError("Locked-in approved hide changed")
    images = [Image.open(HERE / name).convert("RGBA") for name in
              ("approved_hide.png", "second_hide.png", "third_hide.png")]
    for image in images:
        if image.size != (1433, 1098):
            raise AssertionError(f"Physical source dimensions differ: {image.size}")
    return [image.crop(CROP) for image in images]


def stack(sources: list[Image.Image]) -> Image.Image:
    width, height = sources[0].size
    canvas = Image.new("RGBA", (width, height + VERTICAL_STEP * (len(sources) - 1)))
    # All x-coordinates are zero: side edges remain flush. Each next hide sits
    # above the preceding one and exposes a thin front edge of each layer.
    for index, hide in enumerate(sources):
        y = VERTICAL_STEP * (len(sources) - 1 - index)
        canvas.alpha_composite(hide, (0, y))
    return canvas


def main() -> None:
    hides = load()
    states = [stack(hides[:count]) for count in (1, 2, 3)]
    states[1].save(HERE / "two_hides_flush.png")
    states[2].save(HERE / "three_hides_flush.png")

    board = Image.new("RGB", (1500, 590), (24, 28, 27))
    draw = ImageDraw.Draw(board)
    draw.text((28, 17), "RAWHIDE: FLUSH STACK", font=font(30),
              fill=(240, 235, 219))
    draw.text((28, 60), "Same-size hides, aligned side edges; only vertical height increases.",
              font=font(17), fill=(190, 200, 188))
    scale = 0.38  # identical scale in each card
    for i, (label, state) in enumerate(zip(("1 · APPROVED", "2 · FLUSH", "3 · FLUSH"), states)):
        x = 22 + i * 492
        draw.rounded_rectangle((x, 103, x + 468, 551), radius=8,
                               fill=(38, 43, 40), outline=(91, 102, 94))
        draw.text((x + 16, 117), label, font=font(21), fill=(239, 229, 210))
        scaled = state.resize((round(state.width * scale), round(state.height * scale)),
                              Image.Resampling.LANCZOS)
        board.paste(scaled, (x + (468 - scaled.width) // 2,
                             535 - scaled.height), scaled)
    board.save(HERE / "one_to_three_flush_comparison.png")

    native = [state.resize((18, round(state.height * 18 / state.width)),
                           Image.Resampling.LANCZOS) for state in states]
    for count, image in enumerate(native, 1):
        image.save(HERE / f"{count}_hide_native_scale.png")
    print("Aligned three hides at identical width with x=0; approved hide hash verified")


if __name__ == "__main__":
    main()
