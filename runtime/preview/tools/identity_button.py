"""The Map Editor button picture of an identity atlas whose unit make_button_icons.py has a portrait for (the
Vanguard, the Sentinel, the Fire Siphoner), made the same way (its slot, window, height and size, imported read only)
from runtime/preview/out/identity_units/<Unit>/<file>/ in place of out/units/ (system Python + Pillow). Writes
<Unit>/button.png beside the atlas; an earlier one is first moved to out/old/identity_units/<Unit>/button.bak.v<n>.png.
The Varangian, the Cataphract and the Icon Bearer make theirs with their own module (unit_<unit>.py buttons).

  py -3.13 runtime/preview/tools/identity_button.py Vanguard Sentinel FireSiphoner
"""
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out"
sys.path.insert(0, str(HERE))
import make_button_icons as mb  # noqa: E402


def button(unit):
    file_name, slot = mb.PORTRAITS[unit]
    root = OUT / "identity_units" / unit
    frame, (px, py) = mb.frame_image(root / file_name, slot)
    left, top = round(px - mb.WINDOW[0] / 2), round(py - mb.ABOVE_FEET)
    canvas = Image.new("RGBA", mb.WINDOW, (0, 0, 0, 0))
    # the window may reach past the frame's edges on any side: place the overlap only
    canvas.alpha_composite(frame, dest=(max(-left, 0), max(-top, 0)), source=(max(left, 0), max(top, 0)))
    icon = canvas.resize(mb.SIZE, Image.Resampling.LANCZOS)
    out = root / "button.png"
    if out.exists():
        old = OUT / "old" / "identity_units" / unit
        old.mkdir(parents=True, exist_ok=True)
        n = 1
        while (old / f"button.bak.v{n}.png").exists():
            n += 1
        out.rename(old / f"button.bak.v{n}.png")
    icon.save(out)
    print(f"{unit}: button.png from {file_name} slot {slot} ({frame.width}x{frame.height} frame)")


if __name__ == "__main__":
    for name in sys.argv[1:] or [u for u in mb.PORTRAITS if (OUT / "identity_units" / u).is_dir()]:
        button(name)
