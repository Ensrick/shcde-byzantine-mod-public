"""Compare original and isolated Border Rider death frames at native 1:1 scale."""

from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parents[1]
BASE = HERE / "_work" / "private_frames"
CANDIDATE = HERE / "_work" / "death_polish" / "private_frames"
OUT = HERE / "_work" / "death_polish" / "review"
PIVOT = (256, 313)
SIZE = (240, 240)
PHASES = (9, 10, 11, 24)
BLOCKS = {"death": 560, "death_arrow": 752}
NAMES = {"horse": "body_horse_archer", "rider": "body_horse_archer_top"}


def pair(root, block, phase, facing):
    slot = BLOCKS[block] + 8 * (phase - 1) + facing
    layers = []
    for layer in ("horse", "rider"):
        path = root / layer / f"{NAMES[layer]}-{slot}.png"
        with Image.open(path) as file:
            layers.append(file.convert("RGBA"))
    frame = Image.alpha_composite(*layers)
    box = (PIVOT[0] - SIZE[0] // 2, PIVOT[1] - SIZE[1] + 25,
           PIVOT[0] + SIZE[0] // 2, PIVOT[1] + 25)
    return frame.crop(box)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    w, h = SIZE
    label = 22
    page = Image.new("RGB", (8 * w, len(BLOCKS) * len(PHASES) * 2 * (h + label)), (38, 38, 38))
    draw = ImageDraw.Draw(page)
    row = 0
    for block in BLOCKS:
        for phase in PHASES:
            for name, root in (("old", BASE), ("candidate", CANDIDATE)):
                y = row * (h + label)
                for facing in range(8):
                    tile = pair(root, block, phase, facing)
                    bg = Image.new("RGBA", tile.size, (125, 109, 82, 255))
                    bg.alpha_composite(tile)
                    page.paste(bg.convert("RGB"), (facing * w, y + label))
                    draw.text((facing * w + 5, y + 3), f"{block} p{phase} f{facing} {name}", fill="white")
                row += 1
    target = OUT / "death_native_comparison.png"
    page.save(target)
    print(target)


if __name__ == "__main__":
    main()
