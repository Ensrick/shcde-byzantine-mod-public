"""Read only: extract four native Horse Archer death poses for art comparison.

This uses the project's existing UnityPy dependency from ranger-sprite-prototype
and writes only ignored Border Rider scratch files.  Run when the game is closed
to avoid competing with play for CPU and disk.  It never changes resources.assets.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPOS = HERE.parents[2]
sys.path.insert(0, str(REPOS / "ranger-sprite-prototype" / ".deps"))
import UnityPy  # noqa: E402

ASSET = (Path(r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition") /
         "Stronghold Crusader Definitive Edition_Data" / "resources.assets")
OUT = HERE / "_work" / "death_polish" / "native_reference"
SLOTS = (560, 744, 745, 747, 752, 936, 937, 939)
NAMES = {f"{layer}-{slot}" for layer in ("body_horse_archer", "body_horse_archer_top") for slot in SLOTS}


def main():
    assert ASSET.is_file(), ASSET
    OUT.mkdir(parents=True, exist_ok=True)
    env = UnityPy.load(str(ASSET))
    seen = set()
    for obj in env.objects:
        if obj.type.name != "Sprite":
            continue
        name = obj.peek_name()
        if name in NAMES:
            obj.read().image.convert("RGBA").save(OUT / f"{name}.png")
            seen.add(name)
    assert seen == NAMES, (seen, NAMES - seen)
    print(f"Extracted {len(seen)} read-only reference sprites to {OUT}")


if __name__ == "__main__":
    main()
