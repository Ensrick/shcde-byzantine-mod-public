"""Show approved 66 px/m and candidate 72 px/m native images side by side."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BASE = HERE / "review" / "native"
CANDIDATE = HERE / "review" / "scaled72"
manifest = json.loads((CANDIDATE / "manifest.json").read_text(encoding="utf8"))
assert len(manifest["frames"]) == 8
width, height = 4 * 532, 2 * 302
sheet = Image.new("RGB", (width, height), (37, 38, 46))
draw = ImageDraw.Draw(sheet)
font = ImageFont.load_default(size=16)
stats = []
for i, row in enumerate(manifest["frames"]):
    gx, gy = (i % 4) * 532, (i // 4) * 302
    for j, directory in enumerate((BASE, CANDIDATE)):
        frame = Image.open(directory / row["file"]).convert("RGBA")
        assert frame.size == (256, 256)
        bbox = frame.getbbox()
        assert bbox and bbox[0] > 1 and bbox[1] > 1 and bbox[2] < 255 and bbox[3] < 255, (
            row["label"], j, bbox)
        background = Image.new("RGBA", frame.size, (54, 57, 65, 255))
        background.alpha_composite(frame)
        sheet.paste(background.convert("RGB"), (gx + j * 266, gy))
        stats.append({"label": row["label"], "camera": 66 if j == 0 else 72,
                      "bbox": bbox, "tight_size": [bbox[2] - bbox[0], bbox[3] - bbox[1]]})
    draw.text((gx + 3, gy + 264), f"{row['label']}  ·  slot {row['slot']}",
              fill=(244, 229, 192), font=font)
    draw.text((gx + 3, gy + 282), "66 px/m", fill=(190, 202, 225), font=font)
    draw.text((gx + 269, gy + 282), "72 px/m", fill=(230, 193, 142), font=font)
out = HERE / "review" / "camera_66_vs_72.png"
sheet.save(out)
(HERE / "review" / "camera_66_vs_72.json").write_text(
    json.dumps(stats, indent=2), encoding="utf8")
print("LORD_CAMERA_COMPARE_OK", str(out))
