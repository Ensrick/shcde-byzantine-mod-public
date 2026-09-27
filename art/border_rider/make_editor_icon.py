"""Build the Border Rider editor portrait from its actual two-layer sprite render.

This uses ride phase 6, facing 1 so the horse flank, shield and upright spear
remain visible. No generated or painted replacement art is involved.
"""

from pathlib import Path

from PIL import Image


HERE = Path(__file__).resolve().parent
FRAMES = HERE / "_work" / "private_frames"
DEST = HERE.parents[1] / "runtime" / "preview" / "out" / "units" / "BorderRider" / "button.png"
REVIEW = HERE / "review" / "editor_button.png"
SLOT = 5 * 8 + 1  # ride, sixth phase, native facing 1
SIZE = (96, 76)
MAX_CONTENT = (92, 72)


def main() -> None:
    horse_path = FRAMES / "horse" / f"body_horse_archer-{SLOT}.png"
    rider_path = FRAMES / "rider" / f"body_horse_archer_top-{SLOT}.png"
    with Image.open(horse_path) as file:
        horse = file.convert("RGBA")
    with Image.open(rider_path) as file:
        rider = file.convert("RGBA")
    assert horse.size == rider.size == (256, 256)
    horse.alpha_composite(rider)
    bbox = horse.getchannel("A").getbbox()
    assert bbox is not None
    source = horse.crop(bbox)
    scale = min(MAX_CONTENT[0] / source.width, MAX_CONTENT[1] / source.height)
    scaled = source.resize((round(source.width * scale), round(source.height * scale)),
                           Image.Resampling.LANCZOS)
    result = Image.new("RGBA", SIZE)
    result.alpha_composite(scaled, ((SIZE[0] - scaled.width) // 2,
                                    (SIZE[1] - scaled.height) // 2))
    REVIEW.parent.mkdir(parents=True, exist_ok=True)
    result.save(REVIEW)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    result.save(DEST)
    print(REVIEW)
    print(DEST)


if __name__ == "__main__":
    main()
