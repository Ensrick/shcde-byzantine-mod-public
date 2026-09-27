"""Compare isolated mounted-idle proof with baseline at native 256 px resolution."""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "_work" / "private_frames"
CANDIDATE = HERE / "smoke_frames"
PHASES = (12, 13, 14, 15, 16, 17, 29, 30, 31, 32)
FACINGS = (1, 4)
SIZE = 256


def composite(root: Path, phase: int, facing: int) -> Image.Image:
    slot = 1200 + (phase - 1) * 8 + facing
    with Image.open(root / "horse" / f"body_horse_archer-{slot}.png") as file:
        horse = file.convert("RGBA")
    with Image.open(root / "rider" / f"body_horse_archer_top-{slot}.png") as file:
        rider = file.convert("RGBA")
    horse.alpha_composite(rider)
    matte = Image.new("RGBA", (SIZE, SIZE), (128, 112, 80, 255))
    matte.alpha_composite(horse)
    return matte.convert("RGB")


def distance(left: Image.Image, right: Image.Image) -> float:
    return sum(ImageStat.Stat(ImageChops.difference(left, right)).mean) / 3


def main() -> None:
    sheet = Image.new("RGB", (SIZE * len(PHASES), (SIZE + 24) * 4), (28, 28, 30))
    draw = ImageDraw.Draw(sheet)
    for face_index, facing in enumerate(FACINGS):
        previous = {}
        for phase_index, phase in enumerate(PHASES):
            for mode_index, (name, root) in enumerate((("baseline", BASE), ("candidate", CANDIDATE))):
                image = composite(root, phase, facing)
                x, y = phase_index * SIZE, (face_index * 2 + mode_index) * (SIZE + 24)
                sheet.paste(image, (x, y + 24))
                draw.text((x + 5, y + 5), f"{name} f{facing} p{phase}", fill="white")
                if phase - 1 in PHASES:
                    print(f"{name} f{facing} {phase-1}->{phase}: "
                          f"{distance(previous[name], image):.3f}")
                previous[name] = image
    out = HERE / "idle_retime_smoke_comparison.png"
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
