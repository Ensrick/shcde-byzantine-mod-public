"""Recompose the installed native Horse Archer's independent shot facings.

Reads Firefly sprites from resources.assets; saves the sheet only under ignored
_work. Do not commit or redistribute that generated sheet. It is a reference
for deciding whether the Border Rider's 135/180-degree torso turn exceeds the
native carrier's own visual convention.
"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
REPOS = HERE.parents[2]
sys.path.insert(0, str(REPOS / "ranger-sprite-prototype" / ".deps"))
import UnityPy  # noqa: E402


GAME = Path(
    r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition"
    r"\Stronghold Crusader Definitive Edition_Data\resources.assets"
)
SIZE, TITLE = 256, 28
GROUND = (128, 185)
HORSE_BASE = 944 + 13 * 8  # standing shot, phase 14 of 32
RIDER_BASE = 272 + 19 * 8  # drawn bow, phase 20 of 32


def placed(sprite):
    data = sprite.read()
    image = data.image.convert("RGBA")
    width, height = image.size
    assert data.m_PixelsToUnits == 64.0
    pivot_x = data.m_Pivot.x * width
    pivot_y_from_top = height - data.m_Pivot.y * height
    assert abs(pivot_x - round(pivot_x)) < 0.01
    assert abs(pivot_y_from_top - round(pivot_y_from_top)) < 0.01
    return image, (round(GROUND[0] - pivot_x), round(GROUND[1] - pivot_y_from_top))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resources", type=Path, default=GAME)
    parser.add_argument("--output", type=Path,
                        default=HERE / "_work" / "native_shot_split_64.png")
    args = parser.parse_args()
    assert args.resources.is_file(), args.resources
    assert HERE / "_work" in args.output.resolve().parents, "Native pixels must stay in ignored _work"

    wanted = {f"body_horse_archer-{HORSE_BASE + facing}" for facing in range(8)}
    wanted.update(f"body_horse_archer_top-{RIDER_BASE + facing}" for facing in range(8))
    env = UnityPy.load(str(args.resources))
    sprites = {obj.peek_name(): obj for obj in env.objects
               if obj.type.name == "Sprite" and obj.peek_name() in wanted}
    assert sprites.keys() == wanted, wanted - sprites.keys()
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
    sheet = Image.new("RGBA", (SIZE * 8, (SIZE + TITLE) * 8), (28, 28, 30, 255))
    draw = ImageDraw.Draw(sheet)
    for horse_facing in range(8):
        horse, horse_at = placed(sprites[f"body_horse_archer-{HORSE_BASE + horse_facing}"])
        for rider_facing in range(8):
            rider, rider_at = placed(sprites[f"body_horse_archer_top-{RIDER_BASE + rider_facing}"])
            tile = Image.new("RGBA", (SIZE, SIZE), (128, 112, 80, 255))
            tile.alpha_composite(horse, horse_at)
            tile.alpha_composite(rider, rider_at)
            x, y = rider_facing * SIZE, horse_facing * (SIZE + TITLE)
            sheet.alpha_composite(tile, (x, y + TITLE))
            draw.text((x + 6, y + 6), f"horse {horse_facing} / rider {rider_facing}",
                      font=font, fill="white")
            draw.line((x + GROUND[0] - 4, y + TITLE + GROUND[1],
                       x + GROUND[0] + 4, y + TITLE + GROUND[1]),
                      fill=(25, 24, 21, 255))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)
    print(f"Native Horse Archer split-facing reference: {args.output}")


if __name__ == "__main__":
    main()
