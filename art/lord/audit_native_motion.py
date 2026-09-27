"""Compare the staged Lord against stock at native size, without installing art.

Read-only stock assets. Local sheets containing Firefly pixels go under ignored
art/lord/out/audit/ and must never be committed.

Use the bundled Python 3.12 documented in CARRIER_LORD.md; it can import the
local UnityPy wheel in ranger-sprite-prototype/.deps.
"""

import hashlib
import json
from pathlib import Path
import re
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPOS = HERE.parents[2]
sys.path.insert(0, str(REPOS / "ranger-sprite-prototype" / ".deps"))
import UnityPy  # noqa: E402

ASSETS = Path(
    r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition"
    r"\Stronghold Crusader Definitive Edition_Data\resources.assets"
)
EXPECTED_ASSET_SHA256 = "9567EBDCE10EF16BAF12CF49A9CBDFA064D6B159CDBF3B2D180EA6D04C79730A"
RAW = HERE / "out" / "raw"
OUT = HERE / "out" / "audit"
PIVOT = (128, 176)  # 80 px above the bottom of our 256-square render
DEATH_PHASES = (1, 9, 16, 20, 22, 24, 26, 28)
MELEE_SHEET_PHASES = (22, 27, 29, 35, 38, 41, 43, 47)
MELEE_ORDER = [22] * 6 + list(range(23, 39)) + [38, 39, 40, 41, 43, 47]
assert len(MELEE_ORDER) == 28
FACING = 3


def stock_sprite_image(obj):
    sprite = obj.read()
    image = sprite.image.convert("RGBA")
    pivot = sprite.m_Pivot
    w, h = image.size
    # Unity Sprite.m_Pivot is normalized from lower left, matching frames.tsv.
    px = round(float(pivot.x) * w)
    py = round(float(pivot.y) * h)
    assert 0 <= px <= w and 0 <= py <= h, (px, py, w, h)
    canvas = Image.new("RGBA", (256, 256))
    canvas.alpha_composite(image, (PIVOT[0] - px, PIVOT[1] - (h - py)))
    return canvas, [w, h], [px, py]


def own_sprite(slot):
    return Image.open(RAW / f"body_lord-{slot}.png").convert("RGBA")


def metrics(image):
    alpha = image.getchannel("A")
    result = {}
    for name, threshold in (("any", 1), ("body", 128), ("opaque", 240)):
        binary = alpha.point(lambda v: 255 if v >= threshold else 0)
        bbox = binary.getbbox()
        result[name] = list(bbox) if bbox else None
        result[name + "Width"] = bbox[2] - bbox[0] if bbox else 0
        result[name + "Height"] = bbox[3] - bbox[1] if bbox else 0
    return result


def compare_sheet(label, phases, stock, custom):
    # Two 256px native-size rows per phase; no scaling or recentering.
    gap, label_h = 12, 24
    width = 256 * len(phases) + gap * (len(phases) - 1)
    sheet = Image.new("RGB", (width, (256 + label_h) * 2), (53, 55, 62))
    draw = ImageDraw.Draw(sheet)
    for col, phase in enumerate(phases):
        slot = (1216 if label == "death" else 640) + (phase - 1) * 8 + FACING
        x = col * (256 + gap)
        for row, source in enumerate((stock, custom)):
            y = row * (256 + label_h)
            image = source[slot]
            background = Image.new("RGBA", (256, 256), (53, 55, 62, 255))
            background.alpha_composite(image)
            sheet.paste(background.convert("RGB"), (x, y))
            draw.text((x + 4, y + 258),
                      f"{'stock' if row == 0 else 'draft'} p{phase} / {slot}",
                      fill=(236, 233, 220))
    path = OUT / f"{label}_stock_vs_draft_native.png"
    sheet.save(path)
    return str(path)


def melee_at_cadence(stock, custom):
    """The native swing-B table, including its six held guard entries, at 40 updates/s."""
    frames = []
    for phase in MELEE_ORDER:
        slot = 640 + (phase - 1) * 8 + FACING
        side_by_side = Image.new("RGBA", (512, 256), (53, 55, 62, 255))
        side_by_side.alpha_composite(stock[slot], (0, 0))
        side_by_side.alpha_composite(custom[slot], (256, 0))
        frames.append(side_by_side.convert("RGB"))
    path = OUT / "melee_spin_native_20fps_stock_left_draft_right.gif"
    # Native melee delay 1 means two game updates at 40 Hz per table entry.
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=50,
                   loop=0, disposal=2)
    return str(path)


def main():
    assert ASSETS.exists(), ASSETS
    digest = hashlib.sha256(ASSETS.read_bytes()).hexdigest().upper()
    assert digest == EXPECTED_ASSET_SHA256, digest
    OUT.mkdir(exist_ok=True, parents=True)
    needed = {
        (1216 if action == "death" else 640) + (phase - 1) * 8 + facing
        for action, phases, facings in (
            ("death", range(1, 29), range(8)),
            ("melee", range(22, 48), (FACING,)),
        )
        for phase in phases
        for facing in facings
    }
    env = UnityPy.load(str(ASSETS))
    stock, rectangles, pivots = {}, {}, {}
    matcher = re.compile(r"body_lord-(\d+)$")
    for obj in env.objects:
        if obj.type.name != "Sprite":
            continue
        found = matcher.fullmatch(obj.peek_name())
        if not found:
            continue
        slot = int(found.group(1))
        if slot in needed:
            stock[slot], rectangles[slot], pivots[slot] = stock_sprite_image(obj)
    assert set(stock) == needed, sorted(needed - set(stock))
    custom = {slot: own_sprite(slot) for slot in needed}
    rows = []
    for slot in sorted(needed):
        action = "death" if slot >= 1216 else "melee"
        first = 1216 if action == "death" else 640
        rows.append({"slot": slot, "action": action,
                     "phase": (slot - first) // 8 + 1, "facing": slot % 8,
                     "stockRect": rectangles[slot], "stockPivot": pivots[slot],
                     "stock": metrics(stock[slot]), "draft": metrics(custom[slot])})
    report = {"assetSha256": digest, "canvas": [256, 256], "groundPivot": PIVOT,
              "comparison": rows,
              "sheets": [compare_sheet("death", DEATH_PHASES, stock, custom),
                         compare_sheet("melee", MELEE_SHEET_PHASES, stock, custom)],
              "meleeSpinAtCadence": melee_at_cadence(stock, custom)}
    path = OUT / "native_motion_report.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf8")
    print("LORD_NATIVE_MOTION_AUDIT_OK", len(rows), path)


if __name__ == "__main__":
    main()
